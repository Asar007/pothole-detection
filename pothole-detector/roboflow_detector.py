"""
Pothole Detection using Roboflow Serverless Inference API.
Model: pothole-fine-tuning-ghl9u (ZED cameras fine-tuned)
Uses direct HTTP calls - lightweight, no heavy dependencies.
"""

import os
import base64
import requests
from typing import List
from dataclasses import dataclass
import cv2
import numpy as np

# Roboflow API configuration
ROBOFLOW_API_KEY = os.environ.get('ROBOFLOW_API_KEY', 'NtAPJXSXg9Yl5mji9HAs')
ROBOFLOW_MODEL_ID = os.environ.get('ROBOFLOW_MODEL_ID', 'pothole-fine-tuning-ghl9u/2')
ROBOFLOW_API_URL = "https://serverless.roboflow.com"


@dataclass
class Detection:
    """Single detection result."""
    bbox: List[float]  # [x1, y1, x2, y2] in pixels
    confidence: float
    class_id: int
    class_name: str


class RoboflowDetector:
    """
    Pothole detector using Roboflow Serverless Inference API.
    Uses direct HTTP calls - no heavy SDK dependencies.
    """

    CLASS_NAMES = {0: 'manhole', 1: 'pothole'}

    def __init__(self, api_key: str = None, model_id: str = None):
        """
        Initialize Roboflow detector.
        """
        self.api_key = api_key or ROBOFLOW_API_KEY
        self.model_id = model_id or ROBOFLOW_MODEL_ID

        if not self.api_key:
            raise ValueError("ROBOFLOW_API_KEY environment variable not set")

        self.api_url = f"{ROBOFLOW_API_URL}/{self.model_id}"
        print(f"Roboflow detector initialized: {self.model_id}")

    def detect(self, image: np.ndarray) -> List[Detection]:
        """
        Detect potholes in an image using Roboflow Serverless API.
        """
        height, width = image.shape[:2]

        try:
            # Encode image to base64
            _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 85])
            img_base64 = base64.b64encode(buffer).decode('utf-8')

            # Call Roboflow API
            response = requests.post(
                self.api_url,
                params={
                    "api_key": self.api_key,
                },
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data=img_base64,
                timeout=30
            )

            if response.status_code != 200:
                print(f"Roboflow API error: {response.status_code} - {response.text[:200]}")
                return []

            result = response.json()

            # Convert predictions to Detection objects
            detections = []
            predictions = result.get('predictions', [])

            for pred in predictions:
                cx = pred['x']
                cy = pred['y']
                w = pred['width']
                h = pred['height']

                x1 = max(0, min(cx - w / 2, width))
                y1 = max(0, min(cy - h / 2, height))
                x2 = max(0, min(cx + w / 2, width))
                y2 = max(0, min(cy + h / 2, height))

                class_name = pred.get('class', 'pothole')
                class_id = 1 if class_name == 'pothole' else 0

                detections.append(Detection(
                    bbox=[float(x1), float(y1), float(x2), float(y2)],
                    confidence=float(pred.get('confidence', 0.5)),
                    class_id=class_id,
                    class_name=class_name
                ))

            print(f"Roboflow detected {len(detections)} objects")
            return detections

        except requests.exceptions.Timeout:
            print("Roboflow API timeout")
            return []
        except Exception as e:
            print(f"Roboflow detection error: {e}")
            return []


_roboflow_detector = None

def get_roboflow_detector() -> RoboflowDetector:
    """Get or create Roboflow detector singleton."""
    global _roboflow_detector
    if _roboflow_detector is None:
        _roboflow_detector = RoboflowDetector()
    return _roboflow_detector
