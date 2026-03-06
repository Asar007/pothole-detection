"""
Complaint Generator Lambda Handler
Generates PDF complaint documents and uploads to S3.
"""

import os
import json
import tempfile
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional

import boto3

from geocoding import (
    get_geocoder,
    get_authority_for_location,
    format_address_for_complaint
)

# PDF generation using ReportLab (pure Python, no native deps)
PDF_AVAILABLE = False
try:
    from pdf_generator import ComplaintPDFGenerator, create_complaint_data
    PDF_AVAILABLE = True
    print("PDF generation available with ReportLab")
except ImportError as e:
    print(f"PDF generation not available: {e}")

# Initialize AWS clients
s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')

# Configuration
DYNAMODB_TABLE = os.environ.get('DYNAMODB_TABLE', 'pothole-detection')

# Severity level descriptions
SEVERITY_INFO = {
    'stage_1_minor': {
        'title_en': 'Minor Pothole',
        'title_hi': '\u0928\u094d\u092f\u0942\u0928\u0924\u092e \u0917\u0921\u094d\u0922\u093e',
        'description_en': 'Small pothole with minimal risk to vehicles. Recommended for routine maintenance.',
        'description_hi': '\u0928\u094d\u092f\u0942\u0928\u0924\u092e \u0916\u0924\u0930\u0947 \u0935\u093e\u0932\u093e \u091b\u094b\u091f\u093e \u0917\u0921\u094d\u0922\u093e\u0964 \u0928\u093f\u092f\u092e\u093f\u0924 \u0930\u0916\u0930\u0916\u093e\u0935 \u0915\u0947 \u0932\u093f\u090f \u0905\u0928\u0941\u0936\u0902\u0938\u093f\u0924\u0964',
        'priority': 'Low',
        'priority_hi': '\u0915\u092e'
    },
    'stage_2_moderate': {
        'title_en': 'Moderate Pothole',
        'title_hi': '\u092e\u0927\u094d\u092f\u092e \u0917\u0921\u094d\u0922\u093e',
        'description_en': 'Medium-sized pothole requiring attention. May cause damage to vehicles if not repaired soon.',
        'description_hi': '\u0927\u094d\u092f\u093e\u0928 \u0926\u0947\u0928\u0947 \u092f\u094b\u0917\u094d\u092f \u092e\u0927\u094d\u092f\u092e \u0906\u0915\u093e\u0930 \u0915\u093e \u0917\u0921\u094d\u0922\u093e\u0964 \u091c\u0932\u094d\u0926 \u092e\u0930\u092e\u094d\u092e\u0924 \u0928 \u0915\u0930\u0928\u0947 \u092a\u0930 \u0935\u093e\u0939\u0928\u094b\u0902 \u0915\u094b \u0928\u0941\u0915\u0938\u093e\u0928 \u0939\u094b \u0938\u0915\u0924\u093e \u0939\u0948\u0964',
        'priority': 'Medium',
        'priority_hi': '\u092e\u0927\u094d\u092f\u092e'
    },
    'stage_3_severe': {
        'title_en': 'Severe Pothole',
        'title_hi': '\u0917\u0902\u092d\u0940\u0930 \u0917\u0921\u094d\u0922\u093e',
        'description_en': 'Large pothole posing significant danger to traffic. Immediate repair required to prevent accidents.',
        'description_hi': '\u092f\u093e\u0924\u093e\u092f\u093e\u0924 \u0915\u0947 \u0932\u093f\u090f \u092e\u0939\u0924\u094d\u0935\u092a\u0942\u0930\u094d\u0923 \u0916\u0924\u0930\u093e \u092a\u0948\u0926\u093e \u0915\u0930\u0928\u0947 \u0935\u093e\u0932\u093e \u092c\u0921\u093c\u093e \u0917\u0921\u094d\u0922\u093e\u0964 \u0926\u0941\u0930\u094d\u0918\u091f\u0928\u093e\u0913\u0902 \u0915\u094b \u0930\u094b\u0915\u0928\u0947 \u0915\u0947 \u0932\u093f\u090f \u0924\u0941\u0930\u0902\u0924 \u092e\u0930\u092e\u094d\u092e\u0924 \u0906\u0935\u0936\u094d\u092f\u0915\u0964',
        'priority': 'High',
        'priority_hi': '\u0909\u091a\u094d\u091a'
    }
}

# Default complainant (for automated submissions)
DEFAULT_COMPLAINANT = {
    'name': 'Citizen Reporter',
    'phone': '+91-0000000000',
    'email': 'automated@potholedetection.in',
    'address': 'Auto-generated complaint'
}


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for complaint generation.

    Input event:
    {
        "upload_id": "string",
        "user_id": "string",
        "s3_bucket": "string",
        "gps_location": {"latitude": float, "longitude": float},
        "detections": [detection_dicts],
        "max_severity": "string",
        "annotated_frames": ["s3_key"],
        "complainant": {...}  # Optional
    }

    Output:
    {
        "complaint_id": "string",
        "reference_number": "string",
        "pdf_s3_key": "string",
        "authority_type": "string",
        "authority_email": "string"
    }
    """
    print(f"Complaint Generator invoked with event: {json.dumps(event)}")

    upload_id = event['upload_id']
    user_id = event['user_id']
    s3_bucket = event['s3_bucket']
    gps_location = event.get('gps_location') or event.get('frame_extraction', {}).get('gps_location')
    detections = event.get('detections') or event.get('detection', {}).get('detections', [])
    max_severity = event.get('max_severity') or event.get('detection', {}).get('max_severity', 'stage_2_moderate')
    annotated_frames = event.get('annotated_frames') or event.get('detection', {}).get('annotated_frame_keys', [])
    complainant_data = event.get('complainant', DEFAULT_COMPLAINANT)

    # Generate unique IDs
    complaint_id = str(uuid.uuid4())
    reference_number = generate_reference_number()

    # Reverse geocode location if GPS is available
    geocoding_result = None
    if gps_location and gps_location.get('latitude') and gps_location.get('longitude'):
        print(f"Geocoding location: {gps_location['latitude']}, {gps_location['longitude']}")
        try:
            geocoder = get_geocoder()
            geocoding_result = geocoder.reverse_geocode(
                gps_location['latitude'],
                gps_location['longitude']
            )
        except Exception as e:
            print(f"Geocoding failed: {e}")
    else:
        print("No GPS location available - using defaults")

    if geocoding_result:
        location_info = format_address_for_complaint(
            geocoding_result,
            gps_location['latitude'],
            gps_location['longitude']
        )
        authority_type, authority_name, authority_email = get_authority_for_location(geocoding_result)
    else:
        # Fallback location info
        if gps_location and gps_location.get('latitude'):
            coords = f"{gps_location['latitude']:.6f}, {gps_location['longitude']:.6f}"
            maps_link = f"https://www.google.com/maps?q={gps_location['latitude']},{gps_location['longitude']}"
        else:
            coords = "Location not available"
            maps_link = ""
        location_info = {
            'full_address': f"GPS: {coords}" if gps_location else "Location pending",
            'road_name': 'Unknown Road',
            'area': 'Unknown Area',
            'city': 'Unknown City',
            'district': 'Unknown District',
            'state': 'Unknown State',
            'pincode': '',
            'coordinates': coords,
            'google_maps_link': maps_link
        }
        authority_type = 'PWD'
        authority_name = 'Public Works Department'
        authority_email = 'cpgrams@nic.in'

    print(f"Authority: {authority_type} - {authority_email}")

    # Get severity info
    severity_info = SEVERITY_INFO.get(max_severity, SEVERITY_INFO['stage_2_moderate'])
    severity_info['severity_level'] = max_severity

    # Calculate detection stats
    detection_stats = {
        'count': len(detections),
        'avg_confidence': sum(d.get('confidence', 0) for d in detections) / len(detections) if detections else 0
    }

    # Download evidence images
    evidence_images = []
    with tempfile.TemporaryDirectory() as temp_dir:
        for i, frame_key in enumerate(annotated_frames[:3]):  # Max 3 images
            try:
                local_path = os.path.join(temp_dir, f"evidence_{i}.jpg")
                s3_client.download_file(s3_bucket, frame_key, local_path)
                with open(local_path, 'rb') as f:
                    evidence_images.append(f.read())
            except Exception as e:
                print(f"Failed to download evidence image {frame_key}: {e}")

        # Generate PDF if available
        pdf_s3_key = None
        if PDF_AVAILABLE:
            try:
                # Create complaint data
                complaint_data = create_complaint_data(
                    reference_number=reference_number,
                    complainant=complainant_data,
                    location=location_info,
                    severity_info=severity_info,
                    authority_info={
                        'type': authority_type,
                        'name': authority_name,
                        'email': authority_email
                    },
                    detection_stats=detection_stats
                )

                # Generate PDF
                print("Generating PDF...")
                pdf_generator = ComplaintPDFGenerator()
                pdf_bytes = pdf_generator.generate(complaint_data, evidence_images)

                # Upload PDF to S3
                pdf_s3_key = f"outputs/complaints/{complaint_id}.pdf"
                print(f"Uploading PDF to s3://{s3_bucket}/{pdf_s3_key}")
                s3_client.put_object(
                    Bucket=s3_bucket,
                    Key=pdf_s3_key,
                    Body=pdf_bytes,
                    ContentType='application/pdf',
                    Metadata={
                        'complaint_id': complaint_id,
                        'reference_number': reference_number,
                        'upload_id': upload_id
                    }
                )
            except Exception as e:
                print(f"PDF generation failed: {e}")
                pdf_s3_key = None
        else:
            print("Skipping PDF generation - weasyprint not available")

    # Save complaint to DynamoDB
    save_complaint_to_dynamodb(
        complaint_id=complaint_id,
        upload_id=upload_id,
        user_id=user_id,
        reference_number=reference_number,
        pdf_s3_key=pdf_s3_key,
        authority_type=authority_type,
        authority_email=authority_email,
        location=location_info,
        severity_level=max_severity,
        detection_count=len(detections)
    )

    # Update upload record with results
    update_upload_status(
        upload_id=upload_id,
        status='COMPLETED',
        complaint_id=complaint_id,
        detection_count=len(detections),
        max_severity=max_severity,
        gps_location=gps_location,
        detections=detections,
        annotated_frame_keys=annotated_frames
    )

    return {
        'complaint_id': complaint_id,
        'reference_number': reference_number,
        'pdf_s3_key': pdf_s3_key,
        'authority_type': authority_type,
        'authority_email': authority_email
    }


def generate_reference_number() -> str:
    """Generate Indian-style complaint reference number."""
    timestamp = datetime.utcnow().strftime("%Y%m%d")
    unique = uuid.uuid4().hex[:6].upper()
    return f"PH-{timestamp}-{unique}"


def save_complaint_to_dynamodb(
    complaint_id: str,
    upload_id: str,
    user_id: str,
    reference_number: str,
    pdf_s3_key: str,
    authority_type: str,
    authority_email: str,
    location: Dict[str, str],
    severity_level: str,
    detection_count: int
) -> None:
    """Save complaint record to DynamoDB."""
    table = dynamodb.Table(DYNAMODB_TABLE)

    now = datetime.utcnow().isoformat()

    item = {
        'PK': f"COMPLAINT#{complaint_id}",
        'SK': f"COMPLAINT#{complaint_id}",
        'complaint_id': complaint_id,
        'upload_id': upload_id,
        'user_id': user_id,
        'reference_number': reference_number,
        'status': 'pending',
        'created_at': now,
        'updated_at': now,
        'pdf_s3_key': pdf_s3_key,
        'authority_type': authority_type,
        'authority_email': authority_email,
        'location': location,
        'severity_level': severity_level,
        'detection_count': detection_count,
        'GSI1PK': f"USER#{user_id}",
        'GSI1SK': now,
        'GSI2PK': 'STATUS#pending',
        'GSI2SK': now
    }

    table.put_item(Item=item)
    print(f"Saved complaint {complaint_id} to DynamoDB")


def convert_floats_to_decimal(obj):
    """Convert floats to Decimals for DynamoDB compatibility."""
    from decimal import Decimal
    if isinstance(obj, float):
        return Decimal(str(obj))
    elif isinstance(obj, dict):
        return {k: convert_floats_to_decimal(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_floats_to_decimal(i) for i in obj]
    return obj


def update_upload_status(
    upload_id: str,
    status: str,
    complaint_id: str = None,
    detection_count: int = 0,
    max_severity: str = None,
    gps_location: Dict = None,
    detections: List = None,
    annotated_frame_keys: List = None
) -> None:
    """Update upload record with processing results."""
    table = dynamodb.Table(DYNAMODB_TABLE)
    now = datetime.utcnow().isoformat()

    # Convert floats to Decimals for DynamoDB
    if detections:
        detections = convert_floats_to_decimal(detections)
    if gps_location:
        gps_location = convert_floats_to_decimal(gps_location)

    update_expr = "SET #status = :status, updated_at = :now"
    expr_names = {"#status": "status"}
    expr_values = {
        ":status": status,
        ":now": now
    }

    if complaint_id:
        update_expr += ", complaint_id = :complaint_id"
        expr_values[":complaint_id"] = complaint_id

    if detection_count:
        update_expr += ", detection_count = :detection_count"
        expr_values[":detection_count"] = detection_count

    if max_severity:
        update_expr += ", max_severity = :max_severity"
        expr_values[":max_severity"] = max_severity

    if gps_location:
        update_expr += ", gps_location = :gps_location"
        expr_values[":gps_location"] = gps_location

    if detections:
        update_expr += ", detections = :detections"
        expr_values[":detections"] = detections

    if annotated_frame_keys:
        update_expr += ", annotated_frame_keys = :annotated_frame_keys"
        expr_values[":annotated_frame_keys"] = annotated_frame_keys

    try:
        table.update_item(
            Key={
                'PK': f"UPLOAD#{upload_id}",
                'SK': f"UPLOAD#{upload_id}"
            },
            UpdateExpression=update_expr,
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_values
        )
        print(f"Updated upload {upload_id} status to {status}")
    except Exception as e:
        print(f"Failed to update upload status: {e}")
        # Don't fail the Lambda, just log the error
