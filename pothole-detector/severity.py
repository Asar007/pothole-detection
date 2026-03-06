"""
Pothole severity classification based on detection attributes.

Severity Levels:
- Stage 1 (Minor): Score < 0.35 - Small potholes, edge of road
- Stage 2 (Moderate): Score 0.35-0.65 - Medium potholes, moderate risk
- Stage 3 (Severe): Score > 0.65 - Large potholes, center of road, high confidence

Scoring Formula: 40% size + 35% position + 25% confidence
"""

from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum


class SeverityLevel(Enum):
    """Pothole severity classification."""
    STAGE_1_MINOR = "stage_1_minor"
    STAGE_2_MODERATE = "stage_2_moderate"
    STAGE_3_SEVERE = "stage_3_severe"


@dataclass
class SeverityResult:
    """Severity classification result for a single detection."""
    detection_id: str
    frame_number: int
    confidence: float
    bbox: List[float]
    size_score: float
    position_score: float
    severity_score: float
    severity_level: SeverityLevel

    def to_dict(self) -> Dict[str, Any]:
        return {
            'detection_id': self.detection_id,
            'frame_number': self.frame_number,
            'confidence': self.confidence,
            'bbox': self.bbox,
            'size_score': self.size_score,
            'position_score': self.position_score,
            'severity_score': self.severity_score,
            'severity_level': self.severity_level.value
        }


class SeverityClassifier:
    """
    Classify pothole severity based on detection attributes.

    Uses a weighted scoring system:
    - Size (40%): Larger potholes are more severe
    - Position (35%): Center of road is more dangerous
    - Confidence (25%): Higher confidence = more reliable detection
    """

    # Severity thresholds
    STAGE_1_THRESHOLD = 0.35
    STAGE_2_THRESHOLD = 0.65

    # Scoring weights
    SIZE_WEIGHT = 0.40
    POSITION_WEIGHT = 0.35
    CONFIDENCE_WEIGHT = 0.25

    # Minimum pothole size thresholds (relative to image)
    MIN_SIZE_RATIO = 0.005  # 0.5% of image
    MAX_SIZE_RATIO = 0.15   # 15% of image (very large)

    def __init__(
        self,
        image_width: int = 1920,
        image_height: int = 1080
    ):
        """
        Initialize classifier with image dimensions.

        Args:
            image_width: Width of input images
            image_height: Height of input images
        """
        self.image_width = image_width
        self.image_height = image_height
        self.image_area = image_width * image_height

    def calculate_size_score(self, bbox: List[float]) -> float:
        """
        Calculate size score based on bounding box area.

        Larger potholes get higher scores, normalized to 0-1.

        Args:
            bbox: [x1, y1, x2, y2] bounding box

        Returns:
            Size score between 0 and 1
        """
        x1, y1, x2, y2 = bbox
        box_width = x2 - x1
        box_height = y2 - y1
        box_area = box_width * box_height

        # Calculate relative size
        size_ratio = box_area / self.image_area

        # Normalize to 0-1 range
        if size_ratio <= self.MIN_SIZE_RATIO:
            return 0.0
        elif size_ratio >= self.MAX_SIZE_RATIO:
            return 1.0
        else:
            # Linear interpolation
            return (size_ratio - self.MIN_SIZE_RATIO) / (self.MAX_SIZE_RATIO - self.MIN_SIZE_RATIO)

    def calculate_position_score(self, bbox: List[float]) -> float:
        """
        Calculate position score based on location in frame.

        Potholes in the center of the road (bottom-center of frame)
        are more dangerous and get higher scores.

        Args:
            bbox: [x1, y1, x2, y2] bounding box

        Returns:
            Position score between 0 and 1
        """
        x1, y1, x2, y2 = bbox

        # Calculate center of bounding box
        center_x = (x1 + x2) / 2
        center_y = (y1 + y2) / 2

        # Normalize to 0-1
        norm_x = center_x / self.image_width
        norm_y = center_y / self.image_height

        # Calculate distance from road center (assumed at x=0.5, y=0.7 for dashcam)
        road_center_x = 0.5
        road_center_y = 0.7  # Lower in frame = closer to camera = road surface

        # Distance from road center (0 = center, 1 = edge)
        dx = abs(norm_x - road_center_x) * 2  # Scale to 0-1
        dy = abs(norm_y - road_center_y) * 2

        # Combine: closer to center = higher score
        # Weight vertical position more (potholes at bottom are closer)
        distance_score = 1.0 - (dx * 0.4 + dy * 0.6)

        # Also boost score for potholes in driving lane (center 60% of width)
        if 0.2 <= norm_x <= 0.8:
            distance_score = min(1.0, distance_score * 1.2)

        return max(0.0, min(1.0, distance_score))

    def calculate_severity_score(
        self,
        size_score: float,
        position_score: float,
        confidence: float
    ) -> float:
        """
        Calculate combined severity score.

        Args:
            size_score: Size score (0-1)
            position_score: Position score (0-1)
            confidence: Detection confidence (0-1)

        Returns:
            Combined severity score (0-1)
        """
        return (
            self.SIZE_WEIGHT * size_score +
            self.POSITION_WEIGHT * position_score +
            self.CONFIDENCE_WEIGHT * confidence
        )

    def get_severity_level(self, severity_score: float) -> SeverityLevel:
        """
        Determine severity level from score.

        Args:
            severity_score: Combined severity score (0-1)

        Returns:
            SeverityLevel enum value
        """
        if severity_score < self.STAGE_1_THRESHOLD:
            return SeverityLevel.STAGE_1_MINOR
        elif severity_score < self.STAGE_2_THRESHOLD:
            return SeverityLevel.STAGE_2_MODERATE
        else:
            return SeverityLevel.STAGE_3_SEVERE

    def classify(
        self,
        detection_id: str,
        frame_number: int,
        bbox: List[float],
        confidence: float
    ) -> SeverityResult:
        """
        Classify a single detection.

        Args:
            detection_id: Unique detection ID
            frame_number: Frame number in video
            bbox: [x1, y1, x2, y2] bounding box
            confidence: Detection confidence

        Returns:
            SeverityResult with all scores and classification
        """
        size_score = self.calculate_size_score(bbox)
        position_score = self.calculate_position_score(bbox)
        severity_score = self.calculate_severity_score(
            size_score, position_score, confidence
        )
        severity_level = self.get_severity_level(severity_score)

        return SeverityResult(
            detection_id=detection_id,
            frame_number=frame_number,
            confidence=confidence,
            bbox=bbox,
            size_score=round(size_score, 4),
            position_score=round(position_score, 4),
            severity_score=round(severity_score, 4),
            severity_level=severity_level
        )

    def classify_all(
        self,
        detections: List[Dict[str, Any]],
        frame_sizes: Dict[int, Tuple[int, int]]
    ) -> List[SeverityResult]:
        """
        Classify multiple detections.

        Args:
            detections: List of detection dicts with bbox, confidence, frame_number
            frame_sizes: Map of frame_number to (width, height)

        Returns:
            List of SeverityResult objects
        """
        results = []

        for i, det in enumerate(detections):
            frame_num = det.get('frame_number', 0)

            # Update image dimensions if available
            if frame_num in frame_sizes:
                self.image_width, self.image_height = frame_sizes[frame_num]
                self.image_area = self.image_width * self.image_height

            result = self.classify(
                detection_id=det.get('detection_id', f'det_{i}'),
                frame_number=frame_num,
                bbox=det['bbox'],
                confidence=det['confidence']
            )
            results.append(result)

        return results


def get_max_severity(results: List[SeverityResult]) -> SeverityLevel:
    """
    Get the maximum severity level from a list of results.

    Args:
        results: List of SeverityResult objects

    Returns:
        Maximum SeverityLevel
    """
    if not results:
        return SeverityLevel.STAGE_1_MINOR

    severity_order = {
        SeverityLevel.STAGE_1_MINOR: 1,
        SeverityLevel.STAGE_2_MODERATE: 2,
        SeverityLevel.STAGE_3_SEVERE: 3
    }

    max_result = max(results, key=lambda r: severity_order[r.severity_level])
    return max_result.severity_level


def severity_level_to_description(level: SeverityLevel) -> Dict[str, str]:
    """
    Get human-readable description for severity level.

    Args:
        level: SeverityLevel enum

    Returns:
        Dict with title and description in English and Hindi
    """
    descriptions = {
        SeverityLevel.STAGE_1_MINOR: {
            'title_en': 'Minor Pothole',
            'title_hi': '\u0928\u094d\u092f\u0942\u0928\u0924\u092e \u0917\u0921\u094d\u0922\u093e',
            'description_en': 'Small pothole with minimal risk to vehicles.',
            'description_hi': '\u0928\u094d\u092f\u0942\u0928\u0924\u092e \u0916\u0924\u0930\u0947 \u0935\u093e\u0932\u093e \u091b\u094b\u091f\u093e \u0917\u0921\u094d\u0922\u093e\u0964',
            'priority': 'Low',
            'priority_hi': '\u0915\u092e'
        },
        SeverityLevel.STAGE_2_MODERATE: {
            'title_en': 'Moderate Pothole',
            'title_hi': '\u092e\u0927\u094d\u092f\u092e \u0917\u0921\u094d\u0922\u093e',
            'description_en': 'Medium-sized pothole requiring attention.',
            'description_hi': '\u0927\u094d\u092f\u093e\u0928 \u0926\u0947\u0928\u0947 \u092f\u094b\u0917\u094d\u092f \u092e\u0927\u094d\u092f\u092e \u0906\u0915\u093e\u0930 \u0915\u093e \u0917\u0921\u094d\u0922\u093e\u0964',
            'priority': 'Medium',
            'priority_hi': '\u092e\u0927\u094d\u092f\u092e'
        },
        SeverityLevel.STAGE_3_SEVERE: {
            'title_en': 'Severe Pothole',
            'title_hi': '\u0917\u0902\u092d\u0940\u0930 \u0917\u0921\u094d\u0922\u093e',
            'description_en': 'Large pothole posing significant danger to traffic.',
            'description_hi': '\u092f\u093e\u0924\u093e\u092f\u093e\u0924 \u0915\u0947 \u0932\u093f\u090f \u092e\u0939\u0924\u094d\u0935\u092a\u0942\u0930\u094d\u0923 \u0916\u0924\u0930\u093e \u092a\u0948\u0926\u093e \u0915\u0930\u0928\u0947 \u0935\u093e\u0932\u093e \u092c\u0921\u093c\u093e \u0917\u0921\u094d\u0922\u093e\u0964',
            'priority': 'High',
            'priority_hi': '\u0909\u091a\u094d\u091a'
        }
    }

    return descriptions.get(level, descriptions[SeverityLevel.STAGE_1_MINOR])
