"""
Webhook Dispatcher Lambda Handler
Sends complaints to authorities via email and handles retries from SQS.
"""

import os
import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional

import boto3

from email_submitter import EmailSubmitter, EmailResult

# Initialize AWS clients
s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
sqs_client = boto3.client('sqs')

# Configuration
DYNAMODB_TABLE = os.environ.get('DYNAMODB_TABLE', 'pothole-detection')
WEBHOOK_QUEUE_URL = os.environ.get('WEBHOOK_QUEUE_URL', '')
MAX_RETRY_COUNT = 3


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for webhook dispatch.

    Handles two types of invocations:
    1. Direct invocation from Step Functions
    2. SQS trigger for retries

    Input event (direct):
    {
        "complaint_id": "string",
        "reference_number": "string",
        "pdf_s3_key": "string",
        "authority_type": "string",
        "authority_email": "string",
        "s3_bucket": "string"
    }

    Input event (SQS):
    {
        "Records": [{"body": "...json..."}]
    }

    Output:
    {
        "webhook_id": "string",
        "status": "sent" | "failed" | "queued",
        "message": "string"
    }
    """
    print(f"Webhook Dispatcher invoked")

    # Handle SQS event (retry)
    if 'Records' in event:
        return handle_sqs_event(event)

    # Handle direct invocation (from Step Functions)
    return handle_direct_invocation(event)


def handle_direct_invocation(event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle direct invocation from Step Functions."""
    print(f"Direct invocation: {json.dumps(event)}")

    complaint_id = event['complaint_id']
    reference_number = event['reference_number']
    pdf_s3_key = event['pdf_s3_key']
    authority_type = event['authority_type']
    authority_email = event['authority_email']
    s3_bucket = event['s3_bucket']

    # Generate webhook ID
    webhook_id = str(uuid.uuid4())

    # Download PDF from S3
    print(f"Downloading PDF from s3://{s3_bucket}/{pdf_s3_key}")
    response = s3_client.get_object(Bucket=s3_bucket, Key=pdf_s3_key)
    pdf_bytes = response['Body'].read()

    # Get complaint details for email
    complaint_details = get_complaint_details(complaint_id)
    location_summary = complaint_details.get('location_summary', 'Location on file')
    severity = complaint_details.get('severity_level', 'stage_2_moderate')

    # Send email
    print(f"Sending email to {authority_email}")
    submitter = EmailSubmitter()
    result = submitter.send_complaint(
        to_email=authority_email,
        reference_number=reference_number,
        pdf_attachment=pdf_bytes,
        location_summary=location_summary,
        severity=severity
    )

    # Record webhook delivery attempt
    save_webhook_record(
        webhook_id=webhook_id,
        complaint_id=complaint_id,
        delivery_type='email',
        target=authority_email,
        status='sent' if result.success else 'failed',
        error=result.error
    )

    # Update complaint status
    if result.success:
        update_complaint_status(complaint_id, 'dispatched')
        print(f"Email sent successfully. Webhook ID: {webhook_id}")
        return {
            'webhook_id': webhook_id,
            'status': 'sent',
            'message': f"Complaint {reference_number} sent to {authority_email}"
        }
    else:
        print(f"Email failed: {result.error}")
        # Will be caught by Step Functions and queued for retry
        raise Exception(f"Email delivery failed: {result.error}")


def handle_sqs_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Handle SQS event for retry processing."""
    results = []

    for record in event['Records']:
        body = json.loads(record['body'])
        print(f"Processing SQS message: {json.dumps(body)}")

        complaint_id = body['complaint_id']
        reference_number = body['reference_number']
        pdf_s3_key = body['pdf_s3_key']
        authority_email = body['authority_email']
        s3_bucket = body['s3_bucket']
        retry_count = body.get('retry_count', 1)

        webhook_id = str(uuid.uuid4())

        try:
            # Download PDF
            response = s3_client.get_object(Bucket=s3_bucket, Key=pdf_s3_key)
            pdf_bytes = response['Body'].read()

            # Get complaint details
            complaint_details = get_complaint_details(complaint_id)
            location_summary = complaint_details.get('location_summary', 'Location on file')
            severity = complaint_details.get('severity_level', 'stage_2_moderate')

            # Send email
            submitter = EmailSubmitter()
            result = submitter.send_complaint(
                to_email=authority_email,
                reference_number=reference_number,
                pdf_attachment=pdf_bytes,
                location_summary=location_summary,
                severity=severity
            )

            if result.success:
                save_webhook_record(
                    webhook_id=webhook_id,
                    complaint_id=complaint_id,
                    delivery_type='email',
                    target=authority_email,
                    status='sent',
                    attempt_count=retry_count
                )
                update_complaint_status(complaint_id, 'dispatched')
                results.append({
                    'webhook_id': webhook_id,
                    'status': 'sent',
                    'message': f"Retry successful for {reference_number}"
                })
            else:
                # Check if we should retry again
                if retry_count < MAX_RETRY_COUNT:
                    # Requeue with incremented retry count
                    requeue_message = {
                        **body,
                        'retry_count': retry_count + 1
                    }
                    sqs_client.send_message(
                        QueueUrl=WEBHOOK_QUEUE_URL,
                        MessageBody=json.dumps(requeue_message),
                        DelaySeconds=min(300, 60 * retry_count)  # Exponential backoff
                    )
                    status = 'queued'
                else:
                    status = 'failed'
                    update_complaint_status(complaint_id, 'delivery_failed')

                save_webhook_record(
                    webhook_id=webhook_id,
                    complaint_id=complaint_id,
                    delivery_type='email',
                    target=authority_email,
                    status=status,
                    attempt_count=retry_count,
                    error=result.error
                )
                results.append({
                    'webhook_id': webhook_id,
                    'status': status,
                    'message': result.error
                })

        except Exception as e:
            print(f"Error processing retry: {e}")
            save_webhook_record(
                webhook_id=webhook_id,
                complaint_id=complaint_id,
                delivery_type='email',
                target=authority_email,
                status='failed',
                attempt_count=retry_count,
                error=str(e)
            )
            results.append({
                'webhook_id': webhook_id,
                'status': 'failed',
                'message': str(e)
            })

    return {'results': results}


def get_complaint_details(complaint_id: str) -> Dict[str, Any]:
    """Get complaint details from DynamoDB."""
    table = dynamodb.Table(DYNAMODB_TABLE)

    response = table.get_item(
        Key={
            'PK': f"COMPLAINT#{complaint_id}",
            'SK': f"COMPLAINT#{complaint_id}"
        }
    )

    item = response.get('Item', {})

    # Build location summary
    location = item.get('location', {})
    location_parts = [
        location.get('road_name', ''),
        location.get('area', ''),
        location.get('city', '')
    ]
    location_summary = ', '.join(p for p in location_parts if p)

    return {
        'location_summary': location_summary or 'Location on file',
        'severity_level': item.get('severity_level', 'stage_2_moderate'),
        'reference_number': item.get('reference_number', ''),
        'authority_type': item.get('authority_type', 'PWD')
    }


def save_webhook_record(
    webhook_id: str,
    complaint_id: str,
    delivery_type: str,
    target: str,
    status: str,
    attempt_count: int = 1,
    error: Optional[str] = None
) -> None:
    """Save webhook delivery record to DynamoDB."""
    table = dynamodb.Table(DYNAMODB_TABLE)

    now = datetime.utcnow().isoformat()

    item = {
        'PK': f"WEBHOOK#{webhook_id}",
        'SK': f"WEBHOOK#{webhook_id}",
        'webhook_id': webhook_id,
        'complaint_id': complaint_id,
        'delivery_type': delivery_type,
        'target': target,
        'status': status,
        'attempt_count': attempt_count,
        'created_at': now,
        'updated_at': now,
        'GSI1PK': f"COMPLAINT#{complaint_id}",
        'GSI1SK': now,
        'GSI2PK': f"STATUS#{status}",
        'GSI2SK': now
    }

    if error:
        item['last_error'] = error

    table.put_item(Item=item)
    print(f"Saved webhook record: {webhook_id} - {status}")


def update_complaint_status(complaint_id: str, status: str) -> None:
    """Update complaint status in DynamoDB."""
    table = dynamodb.Table(DYNAMODB_TABLE)

    now = datetime.utcnow().isoformat()

    table.update_item(
        Key={
            'PK': f"COMPLAINT#{complaint_id}",
            'SK': f"COMPLAINT#{complaint_id}"
        },
        UpdateExpression='SET #status = :status, updated_at = :updated, GSI2PK = :gsi2pk',
        ExpressionAttributeNames={'#status': 'status'},
        ExpressionAttributeValues={
            ':status': status,
            ':updated': now,
            ':gsi2pk': f"STATUS#{status}"
        }
    )
    print(f"Updated complaint {complaint_id} status to {status}")
