"""
API Lambda Handler for Pothole Detection Frontend
Handles presigned URLs, upload status, and complaint downloads
"""

import json
import os
import uuid
import time
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError


# Environment variables
ENVIRONMENT = os.environ.get("ENVIRONMENT", "dev")
DYNAMODB_TABLE = os.environ.get("DYNAMODB_TABLE", f"pothole-detection-{ENVIRONMENT}")
S3_BUCKET = os.environ.get("S3_BUCKET", f"pothole-detection-{ENVIRONMENT}")
ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "*").split(",")
COMPLAINT_GENERATOR_FUNCTION = os.environ.get(
    "COMPLAINT_GENERATOR_FUNCTION",
    f"pothole-complaint-generator-{ENVIRONMENT}"
)

# AWS clients
s3_client = boto3.client("s3")
# S3 client with Transfer Acceleration for faster uploads
s3_accelerated = boto3.client(
    "s3",
    config=boto3.session.Config(s3={"use_accelerate_endpoint": True})
)
dynamodb = boto3.resource("dynamodb")
lambda_client = boto3.client("lambda")
sfn_client = boto3.client("stepfunctions")
table = dynamodb.Table(DYNAMODB_TABLE)

# Step Functions state machine ARN
STEP_FUNCTION_ARN = os.environ.get(
    "STEP_FUNCTION_ARN",
    "arn:aws:states:ap-south-1:258049577439:stateMachine:pothole-pipeline-dev"
)


class DecimalEncoder(json.JSONEncoder):
    """Handle Decimal types from DynamoDB"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def build_response(status_code: int, body: Any, headers: dict = None) -> dict:
    """Build API Gateway response with CORS headers"""
    default_headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Amz-Date,X-Api-Key,X-Amz-Security-Token",
        "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
    }
    if headers:
        default_headers.update(headers)

    return {
        "statusCode": status_code,
        "headers": default_headers,
        "body": json.dumps(body, cls=DecimalEncoder) if body else "",
    }


def get_user_id_from_event(event: dict) -> str:
    """Extract user ID from Cognito JWT claims"""
    try:
        claims = event.get("requestContext", {}).get("authorizer", {}).get("claims", {})
        user_id = claims.get("sub") or claims.get("cognito:username")
        if user_id:
            return user_id
    except Exception:
        pass

    # Fallback for demo/testing - use query param or default
    query_params = event.get("queryStringParameters") or {}
    return query_params.get("user_id", "demo-user")


def handler(event: dict, context) -> dict:
    """Main Lambda handler - routes requests to appropriate function"""

    # Handle preflight OPTIONS requests
    http_method = event.get("httpMethod", "GET")
    if http_method == "OPTIONS":
        return build_response(200, None)

    path = event.get("path", "")
    resource = event.get("resource", "")

    try:
        # Route based on path and method
        if resource == "/uploads/presign" and http_method == "POST":
            return handle_presign_upload(event)

        elif resource == "/uploads" and http_method == "GET":
            return handle_list_uploads(event)

        elif resource == "/uploads/{id}" and http_method == "GET":
            return handle_get_upload(event)

        elif resource == "/uploads/{id}/gps" and http_method == "POST":
            return handle_submit_gps(event)

        elif resource == "/complaints/{id}/pdf" and http_method == "GET":
            return handle_get_pdf(event)

        elif resource == "/uploads/{id}/complete" and http_method == "POST":
            return handle_complete_multipart(event)

        else:
            return build_response(404, {"error": "Not found", "path": path, "method": http_method})

    except ClientError as e:
        print(f"AWS Error: {e}")
        return build_response(500, {"error": "AWS service error", "message": str(e)})

    except Exception as e:
        print(f"Error: {e}")
        return build_response(500, {"error": "Internal server error", "message": str(e)})


def handle_presign_upload(event: dict) -> dict:
    """Generate presigned URL for S3 upload"""
    user_id = get_user_id_from_event(event)

    try:
        body = json.loads(event.get("body", "{}"))
    except json.JSONDecodeError:
        return build_response(400, {"error": "Invalid JSON body"})

    filename = body.get("filename")
    content_type = body.get("content_type", "video/mp4")
    file_size = body.get("file_size", 0)

    if not filename:
        return build_response(400, {"error": "filename is required"})

    # Validate file extension
    allowed_extensions = [".mp4", ".mov", ".avi", ".mkv"]
    ext = os.path.splitext(filename)[1].lower()
    if ext not in allowed_extensions:
        return build_response(400, {
            "error": f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
        })

    # Validate file size (max 500MB for dashcam videos)
    max_size = 500 * 1024 * 1024
    if file_size > max_size:
        return build_response(400, {"error": "File size exceeds 500MB limit"})

    # Generate upload ID and S3 key
    upload_id = str(uuid.uuid4())
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{timestamp}_{filename.replace(' ', '_')}"
    s3_key = f"uploads/raw/{user_id}/{upload_id}/{safe_filename}"

    # Use multipart upload for files > 10MB, otherwise simple PUT
    use_multipart = file_size > 10 * 1024 * 1024  # 10MB threshold

    now = datetime.utcnow().isoformat()

    if use_multipart:
        # Create multipart upload
        multipart = s3_accelerated.create_multipart_upload(
            Bucket=S3_BUCKET,
            Key=s3_key,
            ContentType=content_type,
        )
        upload_id_s3 = multipart["UploadId"]

        # Calculate parts (10MB chunks)
        chunk_size = 10 * 1024 * 1024
        num_parts = (file_size + chunk_size - 1) // chunk_size

        # Generate presigned URLs for each part
        part_urls = []
        for part_num in range(1, num_parts + 1):
            url = s3_accelerated.generate_presigned_url(
                "upload_part",
                Params={
                    "Bucket": S3_BUCKET,
                    "Key": s3_key,
                    "UploadId": upload_id_s3,
                    "PartNumber": part_num,
                },
                ExpiresIn=3600,  # 1 hour for large uploads
            )
            part_urls.append({"part_number": part_num, "url": url})

        # Create upload record
        item = {
            "PK": f"UPLOAD#{upload_id}",
            "SK": f"UPLOAD#{upload_id}",
            "GSI1PK": f"USER#{user_id}",
            "GSI1SK": now,
            "upload_id": upload_id,
            "user_id": user_id,
            "filename": filename,
            "s3_key": s3_key,
            "s3_bucket": S3_BUCKET,
            "content_type": content_type,
            "file_size": file_size,
            "status": "PENDING_UPLOAD",
            "multipart_upload_id": upload_id_s3,
            "created_at": now,
            "updated_at": now,
        }
        table.put_item(Item=item)

        return build_response(200, {
            "upload_id": upload_id,
            "multipart": True,
            "s3_upload_id": upload_id_s3,
            "part_urls": part_urls,
            "chunk_size": chunk_size,
            "s3_key": s3_key,
            "expires_in": 3600,
        })
    else:
        # Simple PUT for small files - use accelerated endpoint
        presigned_url = s3_accelerated.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": S3_BUCKET,
                "Key": s3_key,
                "ContentType": content_type,
            },
            ExpiresIn=900,
        )

        # Create upload record
        item = {
            "PK": f"UPLOAD#{upload_id}",
            "SK": f"UPLOAD#{upload_id}",
            "GSI1PK": f"USER#{user_id}",
            "GSI1SK": now,
            "upload_id": upload_id,
            "user_id": user_id,
            "filename": filename,
            "s3_key": s3_key,
            "s3_bucket": S3_BUCKET,
            "content_type": content_type,
            "file_size": file_size,
            "status": "PENDING_UPLOAD",
            "created_at": now,
            "updated_at": now,
        }
        table.put_item(Item=item)

        return build_response(200, {
            "upload_id": upload_id,
            "multipart": False,
            "presigned_url": presigned_url,
            "s3_key": s3_key,
            "expires_in": 900,
        })


def handle_list_uploads(event: dict) -> dict:
    """List all uploads for a user"""
    user_id = get_user_id_from_event(event)

    query_params = event.get("queryStringParameters") or {}
    limit = min(int(query_params.get("limit", 20)), 100)
    status_filter = query_params.get("status")

    # Query using GSI1 (user index)
    query_kwargs = {
        "IndexName": "GSI1",
        "KeyConditionExpression": Key("GSI1PK").eq(f"USER#{user_id}"),
        "ScanIndexForward": False,  # Most recent first
        "Limit": limit,
    }

    if status_filter:
        query_kwargs["FilterExpression"] = Attr("status").eq(status_filter)

    response = table.query(**query_kwargs)

    uploads = []
    for item in response.get("Items", []):
        # Only include upload records (not detections)
        if item.get("PK", "").startswith("UPLOAD#"):
            uploads.append({
                "upload_id": item.get("upload_id"),
                "filename": item.get("filename"),
                "status": item.get("status"),
                "created_at": item.get("created_at"),
                "updated_at": item.get("updated_at"),
                "frame_count": item.get("frame_count", 0),
                "detection_count": item.get("detection_count", 0),
                "max_severity": item.get("max_severity"),
                "complaint_id": item.get("complaint_id"),
                "gps_location": item.get("gps_location"),
                "error_message": item.get("error_message"),
            })

    return build_response(200, {
        "uploads": uploads,
        "count": len(uploads),
    })


def handle_get_upload(event: dict) -> dict:
    """Get details of a specific upload"""
    user_id = get_user_id_from_event(event)
    path_params = event.get("pathParameters") or {}
    upload_id = path_params.get("id")

    if not upload_id:
        return build_response(400, {"error": "upload_id is required"})

    # Get upload record
    response = table.get_item(Key={
        "PK": f"UPLOAD#{upload_id}",
        "SK": f"UPLOAD#{upload_id}",
    })

    item = response.get("Item")
    if not item:
        return build_response(404, {"error": "Upload not found"})

    # Verify user owns this upload
    if item.get("user_id") != user_id and user_id != "demo-user":
        return build_response(403, {"error": "Access denied"})

    # Get annotated frames (generate presigned URLs)
    annotated_frames = []
    annotated_keys = item.get("annotated_frame_keys", [])
    for frame_key in annotated_keys[:5]:  # Limit to 5 frames
        try:
            url = s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": S3_BUCKET, "Key": frame_key},
                ExpiresIn=3600,
            )
            annotated_frames.append({
                "s3_key": frame_key,
                "url": url,
            })
        except Exception:
            pass

    # Get complaint if exists
    complaint = None
    complaint_id = item.get("complaint_id")
    if complaint_id:
        complaint_response = table.get_item(Key={
            "PK": f"COMPLAINT#{complaint_id}",
            "SK": f"COMPLAINT#{complaint_id}",
        })
        complaint_item = complaint_response.get("Item")
        if complaint_item:
            complaint = {
                "complaint_id": complaint_item.get("complaint_id"),
                "reference_number": complaint_item.get("reference_number"),
                "status": complaint_item.get("status"),
                "authority_type": complaint_item.get("authority_type"),
                "authority_email": complaint_item.get("authority_email"),
                "created_at": complaint_item.get("created_at"),
            }

    result = {
        "upload_id": item.get("upload_id"),
        "filename": item.get("filename"),
        "status": item.get("status"),
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
        "frame_count": item.get("frame_count", 0),
        "detection_count": item.get("detection_count", 0),
        "max_severity": item.get("max_severity"),
        "gps_location": item.get("gps_location"),
        "detections": item.get("detections", []),
        "annotated_frames": annotated_frames,
        "complaint": complaint,
        "error_message": item.get("error_message"),
    }

    return build_response(200, result)


def handle_submit_gps(event: dict) -> dict:
    """Submit manual GPS coordinates for an upload"""
    user_id = get_user_id_from_event(event)
    path_params = event.get("pathParameters") or {}
    upload_id = path_params.get("id")

    if not upload_id:
        return build_response(400, {"error": "upload_id is required"})

    try:
        body = json.loads(event.get("body", "{}"))
    except json.JSONDecodeError:
        return build_response(400, {"error": "Invalid JSON body"})

    latitude = body.get("latitude")
    longitude = body.get("longitude")

    if latitude is None or longitude is None:
        return build_response(400, {"error": "latitude and longitude are required"})

    # Validate coordinates
    try:
        lat = float(latitude)
        lng = float(longitude)
        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            raise ValueError("Coordinates out of range")
    except (TypeError, ValueError):
        return build_response(400, {"error": "Invalid coordinates"})

    # Get upload record
    response = table.get_item(Key={
        "PK": f"UPLOAD#{upload_id}",
        "SK": f"UPLOAD#{upload_id}",
    })

    item = response.get("Item")
    if not item:
        return build_response(404, {"error": "Upload not found"})

    # Verify user owns this upload
    if item.get("user_id") != user_id and user_id != "demo-user":
        return build_response(403, {"error": "Access denied"})

    # Check status is pending GPS
    if item.get("status") != "PENDING_GPS":
        return build_response(400, {
            "error": f"Upload status is {item.get('status')}, not PENDING_GPS"
        })

    # Update GPS location
    now = datetime.utcnow().isoformat()
    gps_location = {
        "latitude": Decimal(str(lat)),
        "longitude": Decimal(str(lng)),
        "source": "manual",
    }

    table.update_item(
        Key={
            "PK": f"UPLOAD#{upload_id}",
            "SK": f"UPLOAD#{upload_id}",
        },
        UpdateExpression="SET gps_location = :gps, #status = :status, updated_at = :now",
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":gps": gps_location,
            ":status": "GENERATING_COMPLAINT",
            ":now": now,
        },
    )

    # Invoke complaint generator Lambda asynchronously
    try:
        # Build payload for complaint generator
        complaint_payload = {
            "upload_id": upload_id,
            "user_id": item.get("user_id"),
            "s3_bucket": item.get("s3_bucket", S3_BUCKET),
            "gps_location": {"latitude": lat, "longitude": lng, "source": "manual"},
            "detections": item.get("detections", []),
            "max_severity": item.get("max_severity", "stage_2_moderate"),
            "annotated_frames": item.get("annotated_frame_keys", []),
        }

        print(f"Invoking complaint generator for upload {upload_id}")
        lambda_client.invoke(
            FunctionName=COMPLAINT_GENERATOR_FUNCTION,
            InvocationType="Event",  # Async invocation
            Payload=json.dumps(complaint_payload, cls=DecimalEncoder),
        )
        print(f"Complaint generator invoked successfully")
    except Exception as e:
        print(f"Failed to invoke complaint generator: {e}")
        # Update status to failed
        table.update_item(
            Key={
                "PK": f"UPLOAD#{upload_id}",
                "SK": f"UPLOAD#{upload_id}",
            },
            UpdateExpression="SET #status = :status, error_message = :error, updated_at = :now",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":status": "FAILED",
                ":error": f"Failed to trigger complaint generation: {str(e)}",
                ":now": now,
            },
        )
        return build_response(500, {
            "error": "Failed to trigger complaint generation",
            "message": str(e),
        })

    return build_response(200, {
        "message": "GPS coordinates submitted successfully, generating complaint",
        "upload_id": upload_id,
        "gps_location": {"latitude": lat, "longitude": lng},
    })


def handle_get_pdf(event: dict) -> dict:
    """Get presigned URL for complaint PDF download"""
    user_id = get_user_id_from_event(event)
    path_params = event.get("pathParameters") or {}
    complaint_id = path_params.get("id")

    if not complaint_id:
        return build_response(400, {"error": "complaint_id is required"})

    # Get complaint record
    response = table.get_item(Key={
        "PK": f"COMPLAINT#{complaint_id}",
        "SK": f"COMPLAINT#{complaint_id}",
    })

    item = response.get("Item")
    if not item:
        return build_response(404, {"error": "Complaint not found"})

    # Verify user owns this complaint
    if item.get("user_id") != user_id and user_id != "demo-user":
        return build_response(403, {"error": "Access denied"})

    pdf_s3_key = item.get("pdf_s3_key")
    if not pdf_s3_key:
        return build_response(404, {"error": "PDF not yet generated"})

    # Generate presigned URL (valid for 1 hour)
    presigned_url = s3_client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": S3_BUCKET,
            "Key": pdf_s3_key,
            "ResponseContentDisposition": f'attachment; filename="{item.get("reference_number", "complaint")}.pdf"',
        },
        ExpiresIn=3600,
    )

    return build_response(200, {
        "complaint_id": complaint_id,
        "reference_number": item.get("reference_number"),
        "download_url": presigned_url,
        "expires_in": 3600,
    })


def handle_complete_multipart(event: dict) -> dict:
    """Complete multipart upload after all parts are uploaded"""
    user_id = get_user_id_from_event(event)
    path_params = event.get("pathParameters") or {}
    upload_id = path_params.get("id")

    if not upload_id:
        return build_response(400, {"error": "upload_id is required"})

    try:
        body = json.loads(event.get("body", "{}"))
    except json.JSONDecodeError:
        return build_response(400, {"error": "Invalid JSON body"})

    parts = body.get("parts", [])
    if not parts:
        return build_response(400, {"error": "parts array is required"})

    # Get upload record
    response = table.get_item(Key={
        "PK": f"UPLOAD#{upload_id}",
        "SK": f"UPLOAD#{upload_id}",
    })

    item = response.get("Item")
    if not item:
        return build_response(404, {"error": "Upload not found"})

    # Verify user owns this upload
    if item.get("user_id") != user_id and user_id != "demo-user":
        return build_response(403, {"error": "Access denied"})

    s3_upload_id = item.get("multipart_upload_id")
    s3_key = item.get("s3_key")

    if not s3_upload_id:
        return build_response(400, {"error": "Not a multipart upload"})

    try:
        # Complete multipart upload
        # S3 ETags must be wrapped in quotes - ensure proper formatting
        formatted_parts = []
        for p in sorted(parts, key=lambda x: x["part_number"]):
            etag = p["etag"]
            # Add quotes if not present (frontend may strip them)
            if not etag.startswith('"'):
                etag = f'"{etag}"'
            formatted_parts.append({
                "PartNumber": p["part_number"],
                "ETag": etag
            })

        s3_client.complete_multipart_upload(
            Bucket=S3_BUCKET,
            Key=s3_key,
            UploadId=s3_upload_id,
            MultipartUpload={"Parts": formatted_parts}
        )

        # Update status to processing
        now = datetime.utcnow().isoformat()
        table.update_item(
            Key={
                "PK": f"UPLOAD#{upload_id}",
                "SK": f"UPLOAD#{upload_id}",
            },
            UpdateExpression="SET #status = :status, updated_at = :now",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":status": "PROCESSING",
                ":now": now,
            },
        )

        # Trigger Step Functions pipeline
        try:
            sfn_input = {
                "s3_bucket": S3_BUCKET,
                "s3_key": s3_key,
            }
            execution_name = f"upload-{upload_id}-{int(time.time())}"
            sfn_response = sfn_client.start_execution(
                stateMachineArn=STEP_FUNCTION_ARN,
                name=execution_name,
                input=json.dumps(sfn_input),
            )
            print(f"Started Step Functions execution: {sfn_response['executionArn']}")
        except Exception as sfn_error:
            print(f"Failed to start Step Functions: {sfn_error}")
            # Update status to failed
            table.update_item(
                Key={
                    "PK": f"UPLOAD#{upload_id}",
                    "SK": f"UPLOAD#{upload_id}",
                },
                UpdateExpression="SET #status = :status, error_message = :error, updated_at = :now",
                ExpressionAttributeNames={"#status": "status"},
                ExpressionAttributeValues={
                    ":status": "FAILED",
                    ":error": f"Failed to start processing: {str(sfn_error)}",
                    ":now": now,
                },
            )
            return build_response(500, {
                "error": "Failed to start processing pipeline",
                "message": str(sfn_error),
            })

        return build_response(200, {
            "message": "Upload completed successfully, processing started",
            "upload_id": upload_id,
            "s3_key": s3_key,
        })

    except Exception as e:
        print(f"Error completing multipart upload: {e}")
        return build_response(500, {
            "error": "Failed to complete upload",
            "message": str(e),
        })
