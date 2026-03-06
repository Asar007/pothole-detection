"""
Data models for Pothole Detection System.
Uses dataclasses for clean serialization to/from DynamoDB.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Optional, List
import json
import uuid


class SeverityLevel(Enum):
    """Pothole severity classification."""
    STAGE_1_MINOR = "stage_1_minor"
    STAGE_2_MODERATE = "stage_2_moderate"
    STAGE_3_SEVERE = "stage_3_severe"


class UploadStatus(Enum):
    """Video upload processing status."""
    PENDING = "pending"
    EXTRACTING_FRAMES = "extracting_frames"
    DETECTING_POTHOLES = "detecting_potholes"
    GENERATING_COMPLAINT = "generating_complaint"
    DISPATCHING = "dispatching"
    COMPLETED = "completed"
    FAILED = "failed"


class ComplaintStatus(Enum):
    """Complaint submission status."""
    DRAFT = "draft"
    PENDING = "pending"
    DISPATCHED = "dispatched"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    REJECTED = "rejected"


class WebhookStatus(Enum):
    """Webhook delivery status."""
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class GPSLocation:
    """GPS coordinates with optional address."""
    latitude: float
    longitude: float
    altitude: Optional[float] = None
    accuracy: Optional[float] = None
    address: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    road_name: Optional[str] = None

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}

    @classmethod
    def from_dict(cls, data: dict) -> 'GPSLocation':
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})

    def format_coordinates(self) -> str:
        """Format coordinates for display."""
        return f"{self.latitude:.6f}, {self.longitude:.6f}"


@dataclass
class PotholeDetection:
    """Single pothole detection result."""
    detection_id: str
    frame_number: int
    confidence: float
    bbox: List[float]  # [x1, y1, x2, y2] normalized
    size_score: float  # 0-1, relative to frame
    position_score: float  # 0-1, center = higher risk
    severity_score: float  # Combined score
    severity_level: SeverityLevel
    frame_path: Optional[str] = None

    def to_dict(self) -> dict:
        data = asdict(self)
        data['severity_level'] = self.severity_level.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> 'PotholeDetection':
        data = data.copy()
        data['severity_level'] = SeverityLevel(data['severity_level'])
        return cls(**data)


@dataclass
class VideoUpload:
    """Video upload record for DynamoDB."""
    upload_id: str
    user_id: str
    filename: str
    s3_key: str
    status: UploadStatus = UploadStatus.PENDING
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    gps_location: Optional[GPSLocation] = None
    frame_count: int = 0
    detection_count: int = 0
    max_severity: Optional[SeverityLevel] = None
    complaint_id: Optional[str] = None
    error_message: Optional[str] = None

    @property
    def pk(self) -> str:
        return f"UPLOAD#{self.upload_id}"

    @property
    def sk(self) -> str:
        return f"UPLOAD#{self.upload_id}"

    def to_dynamodb_item(self) -> dict:
        item = {
            'PK': self.pk,
            'SK': self.sk,
            'upload_id': self.upload_id,
            'user_id': self.user_id,
            'filename': self.filename,
            's3_key': self.s3_key,
            'status': self.status.value,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'frame_count': self.frame_count,
            'detection_count': self.detection_count,
            'GSI1PK': f"USER#{self.user_id}",
            'GSI1SK': self.created_at,
            'GSI2PK': f"STATUS#{self.status.value}",
            'GSI2SK': self.created_at,
        }
        if self.gps_location:
            item['gps_location'] = self.gps_location.to_dict()
        if self.max_severity:
            item['max_severity'] = self.max_severity.value
        if self.complaint_id:
            item['complaint_id'] = self.complaint_id
        if self.error_message:
            item['error_message'] = self.error_message
        return item

    @classmethod
    def from_dynamodb_item(cls, item: dict) -> 'VideoUpload':
        gps_data = item.get('gps_location')
        max_sev = item.get('max_severity')
        return cls(
            upload_id=item['upload_id'],
            user_id=item['user_id'],
            filename=item['filename'],
            s3_key=item['s3_key'],
            status=UploadStatus(item['status']),
            created_at=item['created_at'],
            updated_at=item['updated_at'],
            gps_location=GPSLocation.from_dict(gps_data) if gps_data else None,
            frame_count=item.get('frame_count', 0),
            detection_count=item.get('detection_count', 0),
            max_severity=SeverityLevel(max_sev) if max_sev else None,
            complaint_id=item.get('complaint_id'),
            error_message=item.get('error_message'),
        )


@dataclass
class Complainant:
    """Person filing the complaint."""
    name: str
    phone: str
    email: Optional[str] = None
    address: Optional[str] = None

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}

    @classmethod
    def from_dict(cls, data: dict) -> 'Complainant':
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class Complaint:
    """Complaint record for DynamoDB."""
    complaint_id: str
    upload_id: str
    user_id: str
    reference_number: str
    status: ComplaintStatus = ComplaintStatus.DRAFT
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    complainant: Optional[Complainant] = None
    location: Optional[GPSLocation] = None
    severity_level: Optional[SeverityLevel] = None
    detections: List[PotholeDetection] = field(default_factory=list)
    pdf_s3_key: Optional[str] = None
    authority_type: Optional[str] = None  # 'PWD' or 'Municipal'
    authority_email: Optional[str] = None
    description: Optional[str] = None

    @property
    def pk(self) -> str:
        return f"COMPLAINT#{self.complaint_id}"

    @property
    def sk(self) -> str:
        return f"COMPLAINT#{self.complaint_id}"

    @staticmethod
    def generate_reference() -> str:
        """Generate Indian-style complaint reference number."""
        timestamp = datetime.utcnow().strftime("%Y%m%d")
        unique = uuid.uuid4().hex[:6].upper()
        return f"PH-{timestamp}-{unique}"

    def to_dynamodb_item(self) -> dict:
        item = {
            'PK': self.pk,
            'SK': self.sk,
            'complaint_id': self.complaint_id,
            'upload_id': self.upload_id,
            'user_id': self.user_id,
            'reference_number': self.reference_number,
            'status': self.status.value,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'GSI1PK': f"USER#{self.user_id}",
            'GSI1SK': self.created_at,
            'GSI2PK': f"STATUS#{self.status.value}",
            'GSI2SK': self.created_at,
        }
        if self.complainant:
            item['complainant'] = self.complainant.to_dict()
        if self.location:
            item['location'] = self.location.to_dict()
        if self.severity_level:
            item['severity_level'] = self.severity_level.value
        if self.detections:
            item['detections'] = [d.to_dict() for d in self.detections]
        if self.pdf_s3_key:
            item['pdf_s3_key'] = self.pdf_s3_key
        if self.authority_type:
            item['authority_type'] = self.authority_type
        if self.authority_email:
            item['authority_email'] = self.authority_email
        if self.description:
            item['description'] = self.description
        return item

    @classmethod
    def from_dynamodb_item(cls, item: dict) -> 'Complaint':
        complainant_data = item.get('complainant')
        location_data = item.get('location')
        severity = item.get('severity_level')
        detections_data = item.get('detections', [])

        return cls(
            complaint_id=item['complaint_id'],
            upload_id=item['upload_id'],
            user_id=item['user_id'],
            reference_number=item['reference_number'],
            status=ComplaintStatus(item['status']),
            created_at=item['created_at'],
            updated_at=item['updated_at'],
            complainant=Complainant.from_dict(complainant_data) if complainant_data else None,
            location=GPSLocation.from_dict(location_data) if location_data else None,
            severity_level=SeverityLevel(severity) if severity else None,
            detections=[PotholeDetection.from_dict(d) for d in detections_data],
            pdf_s3_key=item.get('pdf_s3_key'),
            authority_type=item.get('authority_type'),
            authority_email=item.get('authority_email'),
            description=item.get('description'),
        )


@dataclass
class WebhookDelivery:
    """Webhook delivery attempt record."""
    webhook_id: str
    complaint_id: str
    delivery_type: str  # 'email', 'api', 'portal'
    target: str  # email address or endpoint
    status: WebhookStatus = WebhookStatus.PENDING
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    attempt_count: int = 0
    last_error: Optional[str] = None
    response_data: Optional[str] = None

    @property
    def pk(self) -> str:
        return f"WEBHOOK#{self.webhook_id}"

    @property
    def sk(self) -> str:
        return f"WEBHOOK#{self.webhook_id}"

    def to_dynamodb_item(self) -> dict:
        item = {
            'PK': self.pk,
            'SK': self.sk,
            'webhook_id': self.webhook_id,
            'complaint_id': self.complaint_id,
            'delivery_type': self.delivery_type,
            'target': self.target,
            'status': self.status.value,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'attempt_count': self.attempt_count,
            'GSI1PK': f"COMPLAINT#{self.complaint_id}",
            'GSI1SK': self.created_at,
            'GSI2PK': f"STATUS#{self.status.value}",
            'GSI2SK': self.created_at,
        }
        if self.last_error:
            item['last_error'] = self.last_error
        if self.response_data:
            item['response_data'] = self.response_data
        return item

    @classmethod
    def from_dynamodb_item(cls, item: dict) -> 'WebhookDelivery':
        return cls(
            webhook_id=item['webhook_id'],
            complaint_id=item['complaint_id'],
            delivery_type=item['delivery_type'],
            target=item['target'],
            status=WebhookStatus(item['status']),
            created_at=item['created_at'],
            updated_at=item['updated_at'],
            attempt_count=item.get('attempt_count', 0),
            last_error=item.get('last_error'),
            response_data=item.get('response_data'),
        )


# Step Functions payload models
@dataclass
class PipelineInput:
    """Input to the Step Functions pipeline."""
    upload_id: str
    user_id: str
    s3_bucket: str
    s3_key: str
    filename: str
    complainant: Optional[dict] = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'PipelineInput':
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class FrameExtractionResult:
    """Output from frame extractor Lambda."""
    upload_id: str
    frame_count: int
    frame_s3_keys: List[str]
    gps_location: Optional[dict] = None
    gps_source: Optional[str] = None  # 'exif', 'ffprobe', 'novatek', 'manual'

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DetectionResult:
    """Output from pothole detector Lambda."""
    upload_id: str
    detection_count: int
    detections: List[dict]
    max_severity: str
    annotated_frame_keys: List[str]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ComplaintResult:
    """Output from complaint generator Lambda."""
    complaint_id: str
    reference_number: str
    pdf_s3_key: str
    authority_type: str
    authority_email: str

    def to_dict(self) -> dict:
        return asdict(self)
