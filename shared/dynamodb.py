"""
DynamoDB operations for Pothole Detection System.
Uses single-table design with GSIs for efficient queries.
"""

import os
import boto3
from datetime import datetime
from typing import Optional, List, Dict, Any
from botocore.exceptions import ClientError

from .models import (
    VideoUpload, Complaint, WebhookDelivery,
    UploadStatus, ComplaintStatus, WebhookStatus
)


class DynamoDBClient:
    """DynamoDB client for pothole detection system."""

    def __init__(self, table_name: Optional[str] = None):
        self.table_name = table_name or os.environ.get('DYNAMODB_TABLE', 'pothole-detection')
        self.dynamodb = boto3.resource('dynamodb')
        self.table = self.dynamodb.Table(self.table_name)

    # Upload operations
    def create_upload(self, upload: VideoUpload) -> VideoUpload:
        """Create a new video upload record."""
        self.table.put_item(Item=upload.to_dynamodb_item())
        return upload

    def get_upload(self, upload_id: str) -> Optional[VideoUpload]:
        """Get upload by ID."""
        response = self.table.get_item(
            Key={
                'PK': f"UPLOAD#{upload_id}",
                'SK': f"UPLOAD#{upload_id}"
            }
        )
        item = response.get('Item')
        return VideoUpload.from_dynamodb_item(item) if item else None

    def update_upload_status(
        self,
        upload_id: str,
        status: UploadStatus,
        error_message: Optional[str] = None,
        **additional_attrs
    ) -> None:
        """Update upload status and optional attributes."""
        update_expr = "SET #status = :status, updated_at = :updated_at, GSI2PK = :gsi2pk"
        expr_names = {'#status': 'status'}
        expr_values = {
            ':status': status.value,
            ':updated_at': datetime.utcnow().isoformat(),
            ':gsi2pk': f"STATUS#{status.value}"
        }

        if error_message:
            update_expr += ", error_message = :error_msg"
            expr_values[':error_msg'] = error_message

        for key, value in additional_attrs.items():
            update_expr += f", {key} = :{key}"
            expr_values[f':{key}'] = value

        self.table.update_item(
            Key={
                'PK': f"UPLOAD#{upload_id}",
                'SK': f"UPLOAD#{upload_id}"
            },
            UpdateExpression=update_expr,
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_values
        )

    def get_uploads_by_user(
        self,
        user_id: str,
        limit: int = 50,
        last_key: Optional[dict] = None
    ) -> tuple[List[VideoUpload], Optional[dict]]:
        """Get uploads for a user using GSI1."""
        kwargs = {
            'IndexName': 'GSI1',
            'KeyConditionExpression': 'GSI1PK = :pk',
            'ExpressionAttributeValues': {':pk': f"USER#{user_id}"},
            'ScanIndexForward': False,  # Newest first
            'Limit': limit
        }
        if last_key:
            kwargs['ExclusiveStartKey'] = last_key

        response = self.table.query(**kwargs)
        uploads = [
            VideoUpload.from_dynamodb_item(item)
            for item in response.get('Items', [])
            if item['PK'].startswith('UPLOAD#')
        ]
        return uploads, response.get('LastEvaluatedKey')

    def get_uploads_by_status(
        self,
        status: UploadStatus,
        limit: int = 50
    ) -> List[VideoUpload]:
        """Get uploads by status using GSI2."""
        response = self.table.query(
            IndexName='GSI2',
            KeyConditionExpression='GSI2PK = :pk',
            ExpressionAttributeValues={':pk': f"STATUS#{status.value}"},
            Limit=limit
        )
        return [
            VideoUpload.from_dynamodb_item(item)
            for item in response.get('Items', [])
            if item['PK'].startswith('UPLOAD#')
        ]

    # Complaint operations
    def create_complaint(self, complaint: Complaint) -> Complaint:
        """Create a new complaint record."""
        self.table.put_item(Item=complaint.to_dynamodb_item())
        return complaint

    def get_complaint(self, complaint_id: str) -> Optional[Complaint]:
        """Get complaint by ID."""
        response = self.table.get_item(
            Key={
                'PK': f"COMPLAINT#{complaint_id}",
                'SK': f"COMPLAINT#{complaint_id}"
            }
        )
        item = response.get('Item')
        return Complaint.from_dynamodb_item(item) if item else None

    def get_complaint_by_reference(self, reference_number: str) -> Optional[Complaint]:
        """Get complaint by reference number (scan operation - use sparingly)."""
        response = self.table.scan(
            FilterExpression='reference_number = :ref',
            ExpressionAttributeValues={':ref': reference_number}
        )
        items = response.get('Items', [])
        return Complaint.from_dynamodb_item(items[0]) if items else None

    def update_complaint_status(
        self,
        complaint_id: str,
        status: ComplaintStatus,
        **additional_attrs
    ) -> None:
        """Update complaint status."""
        update_expr = "SET #status = :status, updated_at = :updated_at, GSI2PK = :gsi2pk"
        expr_names = {'#status': 'status'}
        expr_values = {
            ':status': status.value,
            ':updated_at': datetime.utcnow().isoformat(),
            ':gsi2pk': f"STATUS#{status.value}"
        }

        for key, value in additional_attrs.items():
            update_expr += f", {key} = :{key}"
            expr_values[f':{key}'] = value

        self.table.update_item(
            Key={
                'PK': f"COMPLAINT#{complaint_id}",
                'SK': f"COMPLAINT#{complaint_id}"
            },
            UpdateExpression=update_expr,
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_values
        )

    def get_complaints_by_user(
        self,
        user_id: str,
        limit: int = 50,
        last_key: Optional[dict] = None
    ) -> tuple[List[Complaint], Optional[dict]]:
        """Get complaints for a user using GSI1."""
        kwargs = {
            'IndexName': 'GSI1',
            'KeyConditionExpression': 'GSI1PK = :pk',
            'ExpressionAttributeValues': {':pk': f"USER#{user_id}"},
            'ScanIndexForward': False,
            'Limit': limit
        }
        if last_key:
            kwargs['ExclusiveStartKey'] = last_key

        response = self.table.query(**kwargs)
        complaints = [
            Complaint.from_dynamodb_item(item)
            for item in response.get('Items', [])
            if item['PK'].startswith('COMPLAINT#')
        ]
        return complaints, response.get('LastEvaluatedKey')

    def get_complaints_by_status(
        self,
        status: ComplaintStatus,
        limit: int = 50
    ) -> List[Complaint]:
        """Get complaints by status using GSI2."""
        response = self.table.query(
            IndexName='GSI2',
            KeyConditionExpression='GSI2PK = :pk',
            ExpressionAttributeValues={':pk': f"STATUS#{status.value}"},
            Limit=limit
        )
        return [
            Complaint.from_dynamodb_item(item)
            for item in response.get('Items', [])
            if item['PK'].startswith('COMPLAINT#')
        ]

    # Webhook operations
    def create_webhook(self, webhook: WebhookDelivery) -> WebhookDelivery:
        """Create a new webhook delivery record."""
        self.table.put_item(Item=webhook.to_dynamodb_item())
        return webhook

    def get_webhook(self, webhook_id: str) -> Optional[WebhookDelivery]:
        """Get webhook by ID."""
        response = self.table.get_item(
            Key={
                'PK': f"WEBHOOK#{webhook_id}",
                'SK': f"WEBHOOK#{webhook_id}"
            }
        )
        item = response.get('Item')
        return WebhookDelivery.from_dynamodb_item(item) if item else None

    def update_webhook_status(
        self,
        webhook_id: str,
        status: WebhookStatus,
        attempt_count: Optional[int] = None,
        last_error: Optional[str] = None,
        response_data: Optional[str] = None
    ) -> None:
        """Update webhook delivery status."""
        update_expr = "SET #status = :status, updated_at = :updated_at, GSI2PK = :gsi2pk"
        expr_names = {'#status': 'status'}
        expr_values = {
            ':status': status.value,
            ':updated_at': datetime.utcnow().isoformat(),
            ':gsi2pk': f"STATUS#{status.value}"
        }

        if attempt_count is not None:
            update_expr += ", attempt_count = :attempts"
            expr_values[':attempts'] = attempt_count

        if last_error:
            update_expr += ", last_error = :error"
            expr_values[':error'] = last_error

        if response_data:
            update_expr += ", response_data = :response"
            expr_values[':response'] = response_data

        self.table.update_item(
            Key={
                'PK': f"WEBHOOK#{webhook_id}",
                'SK': f"WEBHOOK#{webhook_id}"
            },
            UpdateExpression=update_expr,
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_values
        )

    def get_webhooks_for_complaint(self, complaint_id: str) -> List[WebhookDelivery]:
        """Get all webhook deliveries for a complaint using GSI1."""
        response = self.table.query(
            IndexName='GSI1',
            KeyConditionExpression='GSI1PK = :pk',
            ExpressionAttributeValues={':pk': f"COMPLAINT#{complaint_id}"}
        )
        return [
            WebhookDelivery.from_dynamodb_item(item)
            for item in response.get('Items', [])
            if item['PK'].startswith('WEBHOOK#')
        ]

    def get_pending_webhooks(self, limit: int = 100) -> List[WebhookDelivery]:
        """Get pending webhooks for retry processing."""
        response = self.table.query(
            IndexName='GSI2',
            KeyConditionExpression='GSI2PK = :pk',
            ExpressionAttributeValues={':pk': f"STATUS#{WebhookStatus.PENDING.value}"},
            Limit=limit
        )
        return [
            WebhookDelivery.from_dynamodb_item(item)
            for item in response.get('Items', [])
            if item['PK'].startswith('WEBHOOK#')
        ]


# Singleton for Lambda reuse
_db_client: Optional[DynamoDBClient] = None


def get_db_client() -> DynamoDBClient:
    """Get or create DynamoDB client singleton."""
    global _db_client
    if _db_client is None:
        _db_client = DynamoDBClient()
    return _db_client
