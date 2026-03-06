"""
Status Updater Lambda - Updates DynamoDB upload status
Called by Step Functions for all terminal states
"""

import os
import json
from datetime import datetime
from decimal import Decimal
import boto3

dynamodb = boto3.resource('dynamodb')
DYNAMODB_TABLE = os.environ.get('DYNAMODB_TABLE', 'pothole-detection-dev')


def lambda_handler(event, context):
    """
    Update upload status in DynamoDB.

    Input:
    {
        "upload_id": "string",
        "status": "COMPLETED|FAILED|PENDING_GPS",
        "detection_count": int (optional),
        "max_severity": "string" (optional),
        "detections": [...] (optional),
        "annotated_frame_keys": [...] (optional),
        "gps_location": {...} (optional),
        "complaint_id": "string" (optional),
        "error_message": "string" (optional)
    }
    """
    print(f"Status Updater invoked: {json.dumps(event)}")

    upload_id = event['upload_id']
    status = event['status']

    table = dynamodb.Table(DYNAMODB_TABLE)
    now = datetime.utcnow().isoformat()

    update_expr = "SET #status = :status, updated_at = :now"
    expr_names = {"#status": "status"}
    expr_values = {
        ":status": status,
        ":now": now
    }

    # Add optional fields
    if event.get('detection_count') is not None:
        update_expr += ", detection_count = :detection_count"
        expr_values[":detection_count"] = event['detection_count']

    if event.get('max_severity'):
        update_expr += ", max_severity = :max_severity"
        expr_values[":max_severity"] = event['max_severity']

    if event.get('detections'):
        update_expr += ", detections = :detections"
        expr_values[":detections"] = convert_floats_to_decimal(event['detections'])

    if event.get('annotated_frame_keys'):
        update_expr += ", annotated_frame_keys = :annotated_frame_keys"
        expr_values[":annotated_frame_keys"] = event['annotated_frame_keys']

    if event.get('gps_location'):
        update_expr += ", gps_location = :gps_location"
        expr_values[":gps_location"] = convert_floats_to_decimal(event['gps_location'])

    if event.get('complaint_id'):
        update_expr += ", complaint_id = :complaint_id"
        expr_values[":complaint_id"] = event['complaint_id']

    if event.get('error_message'):
        update_expr += ", error_message = :error_message"
        expr_values[":error_message"] = event['error_message']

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
        print(f"Updated upload {upload_id} to status: {status}")

        return {
            'upload_id': upload_id,
            'status': status,
            'updated': True
        }
    except Exception as e:
        print(f"Failed to update status: {e}")
        return {
            'upload_id': upload_id,
            'status': status,
            'updated': False,
            'error': str(e)
        }


def convert_floats_to_decimal(obj):
    """Convert floats to Decimals for DynamoDB."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    elif isinstance(obj, dict):
        return {k: convert_floats_to_decimal(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_floats_to_decimal(i) for i in obj]
    return obj
