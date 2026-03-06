"""
Tests for severity classification module.
"""

import pytest
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'pothole-detector'))

from severity import SeverityClassifier, SeverityLevel, get_max_severity, SeverityResult


class TestSeverityClassifier:
    """Tests for SeverityClassifier."""

    def setup_method(self):
        """Set up test fixtures."""
        self.classifier = SeverityClassifier(image_width=1920, image_height=1080)

    def test_size_score_small_pothole(self):
        """Small pothole should have low size score."""
        # Small bbox: ~0.5% of image
        bbox = [900, 500, 950, 550]  # 50x50 = 2500 pixels
        score = self.classifier.calculate_size_score(bbox)
        assert 0 <= score <= 0.3, f"Small pothole score {score} should be <= 0.3"

    def test_size_score_large_pothole(self):
        """Large pothole should have high size score."""
        # Large bbox: ~10% of image
        bbox = [500, 300, 900, 700]  # 400x400 = 160000 pixels
        score = self.classifier.calculate_size_score(bbox)
        assert score >= 0.5, f"Large pothole score {score} should be >= 0.5"

    def test_position_score_center_road(self):
        """Pothole in center of road should have high position score."""
        # Center-bottom of frame (typical road position)
        bbox = [860, 700, 1060, 800]  # Center at (960, 750)
        score = self.classifier.calculate_position_score(bbox)
        assert score >= 0.6, f"Center pothole score {score} should be >= 0.6"

    def test_position_score_edge(self):
        """Pothole at edge should have lower position score."""
        # Far left edge of frame
        bbox = [50, 700, 150, 800]  # Center at (100, 750)
        score = self.classifier.calculate_position_score(bbox)
        assert score <= 0.5, f"Edge pothole score {score} should be <= 0.5"

    def test_severity_classification_minor(self):
        """Test minor severity classification."""
        # Small pothole at edge with low confidence
        result = self.classifier.classify(
            detection_id="test_1",
            frame_number=0,
            bbox=[50, 500, 100, 550],  # Small, edge
            confidence=0.3
        )
        assert result.severity_level == SeverityLevel.STAGE_1_MINOR

    def test_severity_classification_severe(self):
        """Test severe severity classification."""
        # Large pothole in center with high confidence
        result = self.classifier.classify(
            detection_id="test_2",
            frame_number=0,
            bbox=[700, 600, 1200, 900],  # Large, center
            confidence=0.9
        )
        assert result.severity_level == SeverityLevel.STAGE_3_SEVERE

    def test_get_max_severity(self):
        """Test getting max severity from list."""
        results = [
            SeverityResult("1", 0, 0.5, [0, 0, 10, 10], 0.1, 0.1, 0.2, SeverityLevel.STAGE_1_MINOR),
            SeverityResult("2", 1, 0.8, [0, 0, 100, 100], 0.5, 0.5, 0.7, SeverityLevel.STAGE_3_SEVERE),
            SeverityResult("3", 2, 0.6, [0, 0, 50, 50], 0.3, 0.3, 0.5, SeverityLevel.STAGE_2_MODERATE),
        ]
        max_sev = get_max_severity(results)
        assert max_sev == SeverityLevel.STAGE_3_SEVERE

    def test_get_max_severity_empty_list(self):
        """Test max severity with empty list returns minor."""
        max_sev = get_max_severity([])
        assert max_sev == SeverityLevel.STAGE_1_MINOR

    def test_severity_score_weights(self):
        """Test that severity score uses correct weights."""
        # 40% size + 35% position + 25% confidence
        size_score = 1.0
        position_score = 1.0
        confidence = 1.0

        expected = (0.40 * 1.0) + (0.35 * 1.0) + (0.25 * 1.0)
        actual = self.classifier.calculate_severity_score(size_score, position_score, confidence)

        assert abs(actual - expected) < 0.001, f"Score {actual} should equal {expected}"


class TestSeverityThresholds:
    """Test severity level thresholds."""

    def setup_method(self):
        self.classifier = SeverityClassifier()

    def test_minor_threshold(self):
        """Score < 0.35 should be minor."""
        level = self.classifier.get_severity_level(0.34)
        assert level == SeverityLevel.STAGE_1_MINOR

    def test_moderate_threshold(self):
        """Score 0.35-0.65 should be moderate."""
        level = self.classifier.get_severity_level(0.35)
        assert level == SeverityLevel.STAGE_2_MODERATE

        level = self.classifier.get_severity_level(0.64)
        assert level == SeverityLevel.STAGE_2_MODERATE

    def test_severe_threshold(self):
        """Score > 0.65 should be severe."""
        level = self.classifier.get_severity_level(0.65)
        assert level == SeverityLevel.STAGE_3_SEVERE

        level = self.classifier.get_severity_level(1.0)
        assert level == SeverityLevel.STAGE_3_SEVERE


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
