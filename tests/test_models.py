"""
Tests for data models module.
"""

import pytest
import sys
import os
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'shared'))

from models import (
    GPSLocation, PotholeDetection, VideoUpload, Complaint,
    SeverityLevel, UploadStatus, ComplaintStatus, Complainant
)


class TestGPSLocation:
    """Tests for GPSLocation model."""

    def test_create_gps_location(self):
        """Test creating a GPS location."""
        gps = GPSLocation(
            latitude=12.9716,
            longitude=77.5946,
            altitude=920.0,
            city="Bangalore",
            state="Karnataka"
        )
        assert gps.latitude == 12.9716
        assert gps.longitude == 77.5946
        assert gps.altitude == 920.0

    def test_to_dict_excludes_none(self):
        """Test that to_dict excludes None values."""
        gps = GPSLocation(latitude=12.9716, longitude=77.5946)
        d = gps.to_dict()
        assert 'altitude' not in d
        assert 'city' not in d
        assert d['latitude'] == 12.9716

    def test_from_dict(self):
        """Test creating from dict."""
        data = {'latitude': 12.9716, 'longitude': 77.5946, 'city': 'Bangalore'}
        gps = GPSLocation.from_dict(data)
        assert gps.latitude == 12.9716
        assert gps.city == 'Bangalore'

    def test_format_coordinates(self):
        """Test coordinate formatting."""
        gps = GPSLocation(latitude=12.9716, longitude=77.5946)
        formatted = gps.format_coordinates()
        assert formatted == "12.971600, 77.594600"


class TestPotholeDetection:
    """Tests for PotholeDetection model."""

    def test_create_detection(self):
        """Test creating a detection."""
        det = PotholeDetection(
            detection_id="det_001",
            frame_number=5,
            confidence=0.85,
            bbox=[100.0, 200.0, 300.0, 400.0],
            size_score=0.5,
            position_score=0.7,
            severity_score=0.65,
            severity_level=SeverityLevel.STAGE_2_MODERATE
        )
        assert det.detection_id == "det_001"
        assert det.confidence == 0.85
        assert det.severity_level == SeverityLevel.STAGE_2_MODERATE

    def test_to_dict(self):
        """Test serializing to dict."""
        det = PotholeDetection(
            detection_id="det_001",
            frame_number=5,
            confidence=0.85,
            bbox=[100.0, 200.0, 300.0, 400.0],
            size_score=0.5,
            position_score=0.7,
            severity_score=0.65,
            severity_level=SeverityLevel.STAGE_3_SEVERE
        )
        d = det.to_dict()
        assert d['severity_level'] == 'stage_3_severe'
        assert d['confidence'] == 0.85

    def test_from_dict(self):
        """Test deserializing from dict."""
        data = {
            'detection_id': 'det_001',
            'frame_number': 5,
            'confidence': 0.85,
            'bbox': [100.0, 200.0, 300.0, 400.0],
            'size_score': 0.5,
            'position_score': 0.7,
            'severity_score': 0.65,
            'severity_level': 'stage_2_moderate'
        }
        det = PotholeDetection.from_dict(data)
        assert det.severity_level == SeverityLevel.STAGE_2_MODERATE


class TestVideoUpload:
    """Tests for VideoUpload model."""

    def test_create_upload(self):
        """Test creating an upload record."""
        upload = VideoUpload(
            upload_id="upload_001",
            user_id="user_123",
            filename="dashcam_001.mp4",
            s3_key="uploads/raw/user_123/dashcam_001.mp4"
        )
        assert upload.status == UploadStatus.PENDING
        assert upload.frame_count == 0

    def test_pk_sk(self):
        """Test primary key generation."""
        upload = VideoUpload(
            upload_id="upload_001",
            user_id="user_123",
            filename="test.mp4",
            s3_key="uploads/raw/user_123/test.mp4"
        )
        assert upload.pk == "UPLOAD#upload_001"
        assert upload.sk == "UPLOAD#upload_001"

    def test_to_dynamodb_item(self):
        """Test converting to DynamoDB item."""
        upload = VideoUpload(
            upload_id="upload_001",
            user_id="user_123",
            filename="test.mp4",
            s3_key="uploads/raw/user_123/test.mp4"
        )
        item = upload.to_dynamodb_item()
        assert item['PK'] == "UPLOAD#upload_001"
        assert item['GSI1PK'] == "USER#user_123"
        assert item['GSI2PK'] == "STATUS#pending"

    def test_from_dynamodb_item(self):
        """Test creating from DynamoDB item."""
        item = {
            'PK': 'UPLOAD#upload_001',
            'SK': 'UPLOAD#upload_001',
            'upload_id': 'upload_001',
            'user_id': 'user_123',
            'filename': 'test.mp4',
            's3_key': 'uploads/raw/user_123/test.mp4',
            'status': 'pending',
            'created_at': '2024-01-15T10:00:00',
            'updated_at': '2024-01-15T10:00:00',
            'frame_count': 10,
            'detection_count': 3
        }
        upload = VideoUpload.from_dynamodb_item(item)
        assert upload.upload_id == 'upload_001'
        assert upload.status == UploadStatus.PENDING
        assert upload.frame_count == 10


class TestComplaint:
    """Tests for Complaint model."""

    def test_generate_reference(self):
        """Test reference number generation."""
        ref = Complaint.generate_reference()
        assert ref.startswith('PH-')
        parts = ref.split('-')
        assert len(parts) == 3
        assert len(parts[1]) == 8  # Date: YYYYMMDD
        assert len(parts[2]) == 6  # Unique ID

    def test_create_complaint(self):
        """Test creating a complaint."""
        complaint = Complaint(
            complaint_id="comp_001",
            upload_id="upload_001",
            user_id="user_123",
            reference_number="PH-20240115-ABC123"
        )
        assert complaint.status == ComplaintStatus.DRAFT
        assert complaint.pk == "COMPLAINT#comp_001"


class TestComplainant:
    """Tests for Complainant model."""

    def test_create_complainant(self):
        """Test creating complainant info."""
        person = Complainant(
            name="John Doe",
            phone="+91-9876543210",
            email="john@example.com"
        )
        assert person.name == "John Doe"
        assert person.phone == "+91-9876543210"

    def test_to_dict(self):
        """Test serializing to dict."""
        person = Complainant(name="John Doe", phone="+91-9876543210")
        d = person.to_dict()
        assert 'email' not in d  # None values excluded
        assert d['name'] == "John Doe"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
