"""
Pothole Detection using Google Gemini Vision API
More accurate than local models, no training required.
"""

import os
import json
import base64
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass

import google.generativeai as genai

# Configure Gemini
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')


@dataclass
class Detection:
    """Single detection result."""
    bbox: List[float]  # [x1, y1, x2, y2] in pixels
    confidence: float
    class_id: int
    class_name: str


class GeminiPotholeDetector:
    """
    Pothole detector using Google Gemini Vision API.
    More accurate than local YOLO models for pothole detection.
    """

    CLASS_NAMES = {0: 'pothole'}

    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY environment variable not set")

        genai.configure(api_key=GEMINI_API_KEY)
        # Use gemini-2.5-flash-lite for fast and accurate pothole detection
        self.model = genai.GenerativeModel('gemini-2.5-flash-lite')

        self.detection_prompt = """You are an expert pothole detection system trained for Indian roads.
Analyze this dashcam image carefully and identify ONLY genuine potholes.

DEFINITION OF A POTHOLE (must have ALL of these):
1. A distinct HOLE, PIT, or CAVITY in the road surface
2. Visible DEPTH - the surface has broken through to reveal underlying material
3. Clear BOUNDARIES - distinct edges where the road surface has broken away
4. Size: At least 10cm diameter and 3cm deep to be hazardous

EXAMPLES OF REAL POTHOLES:
- Circular or irregular holes with visible depth and dark interior
- Broken asphalt revealing gravel, sand, or dirt underneath
- Water-filled depressions during monsoon (indicating depth)
- Crumbling edges where material continues to break away

DO NOT REPORT THESE AS POTHOLES:
- Surface cracks, alligator cracking, or crazing (no depth)
- Patches or repaired sections (different texture but no hole)
- Speed breakers, rumble strips, or road markings
- Manhole covers, drainage grates, or utility access
- Shadows, wet spots, or oil stains
- Dirt roads or unpaved surfaces
- Normal road texture or tar joints

For each GENUINE POTHOLE found:
1. bbox_percent: [x1, y1, x2, y2] as percentages (0-100) from top-left corner
2. confidence: 0.0-1.0 (only report if > 0.65)
3. severity: "minor" (<15cm), "moderate" (15-30cm), or "severe" (>30cm or very deep)

RESPOND WITH ONLY THIS JSON FORMAT:
{
  "potholes": [
    {
      "bbox_percent": [10, 60, 25, 75],
      "confidence": 0.85,
      "severity": "moderate",
      "description": "Circular pothole with exposed gravel base"
    }
  ],
  "total_count": 1,
  "road_condition": "poor"
}

If no potholes: {"potholes": [], "total_count": 0, "road_condition": "fair"}

IMPORTANT: Be precise. False positives waste government resources. Only report what you are CERTAIN is a pothole."""

    def detect(self, image, image_width: int = None, image_height: int = None) -> List[Detection]:
        """
        Detect potholes in an image using Gemini Vision.

        Args:
            image: Can be image bytes, file path, or numpy array
            image_width: Image width in pixels (optional if passing numpy array)
            image_height: Image height in pixels (optional if passing numpy array)

        Returns:
            List of Detection objects
        """
        import cv2
        import numpy as np

        # Handle different input types
        if isinstance(image, np.ndarray):
            # OpenCV image (BGR numpy array)
            image_height, image_width = image.shape[:2]
            _, buffer = cv2.imencode('.jpg', image)
            image_bytes = buffer.tobytes()
        elif isinstance(image, bytes):
            image_bytes = image
        elif isinstance(image, str):
            # File path
            with open(image, 'rb') as f:
                image_bytes = f.read()
            img = cv2.imread(image)
            image_height, image_width = img.shape[:2]
        else:
            raise ValueError(f"Unsupported image type: {type(image)}")

        try:
            # Create image part for Gemini
            image_part = {
                "mime_type": "image/jpeg",
                "data": base64.b64encode(image_bytes).decode('utf-8')
            }

            # Call Gemini API
            response = self.model.generate_content(
                [self.detection_prompt, image_part],
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,  # Low temperature for consistent output
                    max_output_tokens=1024,
                )
            )

            # Parse response
            response_text = response.text.strip()
            print(f"Gemini response: {response_text[:200]}...")

            # Extract JSON from response
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0]
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0]

            result = json.loads(response_text.strip())

            # Convert to Detection objects
            detections = []
            for pothole in result.get('potholes', []):
                bbox_pct = pothole.get('bbox_percent', [0, 0, 0, 0])

                # Convert percentage to pixel coordinates
                x1 = bbox_pct[0] * image_width / 100
                y1 = bbox_pct[1] * image_height / 100
                x2 = bbox_pct[2] * image_width / 100
                y2 = bbox_pct[3] * image_height / 100

                # Ensure valid bbox
                x1, x2 = min(x1, x2), max(x1, x2)
                y1, y2 = min(y1, y2), max(y1, y2)

                detections.append(Detection(
                    bbox=[float(x1), float(y1), float(x2), float(y2)],
                    confidence=float(pothole.get('confidence', 0.8)),
                    class_id=0,
                    class_name='pothole'
                ))

            print(f"Gemini detected {len(detections)} potholes")
            return detections

        except json.JSONDecodeError as e:
            print(f"Failed to parse Gemini response as JSON: {e}")
            print(f"Response was: {response_text}")
            return []
        except Exception as e:
            print(f"Gemini detection error: {e}")
            return []


# Singleton instance
_gemini_detector = None


def get_gemini_detector() -> GeminiPotholeDetector:
    """Get or create Gemini detector singleton."""
    global _gemini_detector
    if _gemini_detector is None:
        _gemini_detector = GeminiPotholeDetector()
    return _gemini_detector
