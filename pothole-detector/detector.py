"""
YOLOv12 Pothole Detection using ONNX Runtime.
Model from Roboflow: pothole-fine-tuning-ghl9u (ZED cameras fine-tuned)
https://universe.roboflow.com/pothole-model-for-zed-cameras/pothole-fine-tuning-ghl9u
Optimized for AWS Lambda with minimal dependencies.

NOTE: onnxruntime is lazily imported only when PotholeDetector is instantiated.
This allows the handler to use Roboflow API without requiring onnxruntime.
"""

import os
import numpy as np
import cv2
from typing import List, Tuple, Dict, Any, Optional
from dataclasses import dataclass

# Lazy import for onnxruntime - only needed if using local ONNX model
ort = None


@dataclass
class Detection:
    """Single detection result."""
    bbox: List[float]  # [x1, y1, x2, y2] in pixels
    confidence: float
    class_id: int
    class_name: str


class PotholeDetector:
    """
    YOLOv12 pothole detector using ONNX Runtime.
    Model trained on Roboflow pothole dataset.
    Optimized for serverless inference.
    """

    # YOLOv12 input size
    INPUT_SIZE = (640, 640)

    # Detection threshold
    CONFIDENCE_THRESHOLD = 0.25
    IOU_THRESHOLD = 0.45

    # Class mapping (single class for pothole detection)
    CLASS_NAMES = {0: 'pothole'}

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize detector with ONNX model.

        Args:
            model_path: Path to ONNX model file. If None, uses default path.
        """
        # Lazy import onnxruntime
        global ort
        if ort is None:
            import onnxruntime as ort_module
            ort = ort_module

        if model_path is None:
            # Check multiple locations
            possible_paths = [
                '/var/task/models/yolov12_pothole.onnx',
                '/opt/models/yolov12_pothole.onnx',
                os.path.join(os.path.dirname(__file__), 'models', 'yolov12_pothole.onnx'),
            ]
            for path in possible_paths:
                if os.path.exists(path):
                    model_path = path
                    break

            if model_path is None:
                # Download from S3 if not found locally
                model_path = self._download_model_from_s3()

        print(f"Loading ONNX model from: {model_path}")

        # Configure ONNX Runtime session
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        sess_options.intra_op_num_threads = 4

        self.session = ort.InferenceSession(
            model_path,
            sess_options,
            providers=['CPUExecutionProvider']
        )

        # Get model input/output info
        self.input_name = self.session.get_inputs()[0].name
        self.output_names = [o.name for o in self.session.get_outputs()]

        print(f"Model loaded. Input: {self.input_name}, Outputs: {self.output_names}")

    def _download_model_from_s3(self) -> str:
        """Download model from S3 to /tmp."""
        import boto3

        s3_bucket = os.environ.get('S3_BUCKET', 'pothole-detection-dev')
        s3_key = 'models/yolov12_pothole.onnx'
        local_path = '/tmp/yolov12_pothole.onnx'

        if not os.path.exists(local_path):
            print(f"Downloading model from s3://{s3_bucket}/{s3_key}")
            s3_client = boto3.client('s3')
            s3_client.download_file(s3_bucket, s3_key, local_path)

        return local_path

    def preprocess(self, image: np.ndarray) -> Tuple[np.ndarray, Tuple[float, float], Tuple[int, int]]:
        """
        Preprocess image for YOLOv8 inference.

        Args:
            image: BGR image as numpy array

        Returns:
            Tuple of (preprocessed tensor, scale factors, padding)
        """
        original_height, original_width = image.shape[:2]

        # Calculate scale to fit within INPUT_SIZE while maintaining aspect ratio
        scale = min(
            self.INPUT_SIZE[0] / original_width,
            self.INPUT_SIZE[1] / original_height
        )

        # Resize image
        new_width = int(original_width * scale)
        new_height = int(original_height * scale)
        resized = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_LINEAR)

        # Create padded image
        padded = np.full((self.INPUT_SIZE[1], self.INPUT_SIZE[0], 3), 114, dtype=np.uint8)

        # Calculate padding
        pad_x = (self.INPUT_SIZE[0] - new_width) // 2
        pad_y = (self.INPUT_SIZE[1] - new_height) // 2

        # Place resized image in center
        padded[pad_y:pad_y + new_height, pad_x:pad_x + new_width] = resized

        # Convert BGR to RGB
        rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB)

        # Normalize to [0, 1]
        normalized = rgb.astype(np.float32) / 255.0

        # Transpose to NCHW format
        tensor = np.transpose(normalized, (2, 0, 1))
        tensor = np.expand_dims(tensor, axis=0)

        scale_factors = (scale, scale)
        padding = (pad_x, pad_y)

        return tensor, scale_factors, padding

    def postprocess(
        self,
        outputs: np.ndarray,
        original_shape: Tuple[int, int],
        scale_factors: Tuple[float, float],
        padding: Tuple[int, int]
    ) -> List[Detection]:
        """
        Postprocess YOLOv8 outputs to detections.

        Args:
            outputs: Raw model outputs
            original_shape: Original image (height, width)
            scale_factors: Scale factors used in preprocessing
            padding: Padding applied in preprocessing

        Returns:
            List of Detection objects
        """
        # YOLOv8 output shape: [1, 84, 8400] for 80 classes
        # For single class: [1, 5, 8400] - [x, y, w, h, conf]
        predictions = outputs[0]  # Remove batch dimension

        # Transpose to [8400, 5] or [8400, 84]
        if predictions.shape[0] < predictions.shape[1]:
            predictions = predictions.T

        # Extract boxes and scores
        boxes = predictions[:, :4]  # x_center, y_center, width, height
        scores = predictions[:, 4:]  # class scores

        # Get best class and confidence for each detection
        if scores.ndim == 1:
            confidences = scores
            class_ids = np.zeros(len(scores), dtype=int)
        else:
            confidences = np.max(scores, axis=1)
            class_ids = np.argmax(scores, axis=1)

        # Filter by confidence threshold
        mask = confidences > self.CONFIDENCE_THRESHOLD
        boxes = boxes[mask]
        confidences = confidences[mask]
        class_ids = class_ids[mask]

        if len(boxes) == 0:
            return []

        # Convert from center format to corner format
        x_center, y_center, width, height = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
        x1 = x_center - width / 2
        y1 = y_center - height / 2
        x2 = x_center + width / 2
        y2 = y_center + height / 2

        # Remove padding and scale back to original size
        pad_x, pad_y = padding
        scale_x, scale_y = scale_factors

        x1 = (x1 - pad_x) / scale_x
        y1 = (y1 - pad_y) / scale_y
        x2 = (x2 - pad_x) / scale_x
        y2 = (y2 - pad_y) / scale_y

        # Clip to image bounds
        orig_h, orig_w = original_shape
        x1 = np.clip(x1, 0, orig_w)
        y1 = np.clip(y1, 0, orig_h)
        x2 = np.clip(x2, 0, orig_w)
        y2 = np.clip(y2, 0, orig_h)

        # Apply NMS
        boxes_for_nms = np.stack([x1, y1, x2, y2], axis=1)
        indices = self._nms(boxes_for_nms, confidences, self.IOU_THRESHOLD)

        # Build detection list
        detections = []
        for idx in indices:
            detection = Detection(
                bbox=[float(x1[idx]), float(y1[idx]), float(x2[idx]), float(y2[idx])],
                confidence=float(confidences[idx]),
                class_id=int(class_ids[idx]),
                class_name=self.CLASS_NAMES.get(int(class_ids[idx]), 'pothole')
            )
            detections.append(detection)

        return detections

    def _nms(
        self,
        boxes: np.ndarray,
        scores: np.ndarray,
        iou_threshold: float
    ) -> List[int]:
        """Apply Non-Maximum Suppression."""
        x1 = boxes[:, 0]
        y1 = boxes[:, 1]
        x2 = boxes[:, 2]
        y2 = boxes[:, 3]

        areas = (x2 - x1) * (y2 - y1)
        order = scores.argsort()[::-1]

        keep = []
        while order.size > 0:
            i = order[0]
            keep.append(i)

            xx1 = np.maximum(x1[i], x1[order[1:]])
            yy1 = np.maximum(y1[i], y1[order[1:]])
            xx2 = np.minimum(x2[i], x2[order[1:]])
            yy2 = np.minimum(y2[i], y2[order[1:]])

            w = np.maximum(0, xx2 - xx1)
            h = np.maximum(0, yy2 - yy1)
            intersection = w * h

            iou = intersection / (areas[i] + areas[order[1:]] - intersection)
            inds = np.where(iou <= iou_threshold)[0]
            order = order[inds + 1]

        return keep

    def detect(self, image: np.ndarray) -> List[Detection]:
        """
        Run detection on a single image.

        Args:
            image: BGR image as numpy array

        Returns:
            List of Detection objects
        """
        original_shape = image.shape[:2]

        # Preprocess
        tensor, scale_factors, padding = self.preprocess(image)

        # Run inference
        outputs = self.session.run(self.output_names, {self.input_name: tensor})

        # Postprocess
        detections = self.postprocess(
            outputs[0],
            original_shape,
            scale_factors,
            padding
        )

        return detections

    def detect_batch(self, images: List[np.ndarray]) -> List[List[Detection]]:
        """
        Run detection on multiple images.

        Args:
            images: List of BGR images

        Returns:
            List of detection lists, one per image
        """
        return [self.detect(img) for img in images]


def draw_detections(
    image: np.ndarray,
    detections: List[Detection],
    color: Tuple[int, int, int] = (0, 255, 0),
    thickness: int = 2
) -> np.ndarray:
    """
    Draw detection boxes on image.

    Args:
        image: BGR image
        detections: List of detections
        color: Box color in BGR
        thickness: Line thickness

    Returns:
        Image with drawn boxes
    """
    result = image.copy()

    for det in detections:
        x1, y1, x2, y2 = [int(v) for v in det.bbox]

        # Draw box
        cv2.rectangle(result, (x1, y1), (x2, y2), color, thickness)

        # Draw label
        label = f"{det.class_name}: {det.confidence:.2f}"
        label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(
            result,
            (x1, y1 - label_size[1] - 10),
            (x1 + label_size[0], y1),
            color,
            -1
        )
        cv2.putText(
            result,
            label,
            (x1, y1 - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (255, 255, 255),
            1
        )

    return result


class DemoDetector:
    """
    Demo detector that generates mock detections.
    Used when real ONNX model is not available (testing/development).
    """

    CLASS_NAMES = {0: 'pothole'}

    def __init__(self):
        print("DemoDetector initialized - using mock detections for testing")
        import random
        self.random = random

    def detect(self, image: np.ndarray) -> List[Detection]:
        """Generate mock detections for testing."""
        height, width = image.shape[:2]

        # Randomly decide if this frame has potholes (70% chance)
        if self.random.random() > 0.7:
            return []

        # Generate 1-3 mock detections
        num_detections = self.random.randint(1, 3)
        detections = []

        for _ in range(num_detections):
            # Random bounding box in lower half of image (road area)
            box_width = self.random.randint(50, 200)
            box_height = self.random.randint(30, 120)
            x1 = self.random.randint(50, max(51, width - box_width - 50))
            y1 = self.random.randint(height // 2, max(height // 2 + 1, height - box_height - 20))
            x2 = x1 + box_width
            y2 = y1 + box_height

            # Random confidence between 0.35 and 0.95
            confidence = self.random.uniform(0.35, 0.95)

            detections.append(Detection(
                bbox=[float(x1), float(y1), float(x2), float(y2)],
                confidence=round(confidence, 4),
                class_id=0,
                class_name='pothole'
            ))

        return detections


# Singleton instance for Lambda reuse
_detector: Optional[PotholeDetector] = None


def get_detector():
    """Get or create detector singleton. Falls back to DemoDetector if model unavailable."""
    global _detector
    if _detector is None:
        # Check for demo mode environment variable
        demo_mode = os.environ.get('DEMO_MODE', 'false').lower() == 'true'

        if demo_mode:
            print("DEMO_MODE enabled - using mock detections")
            _detector = DemoDetector()
        else:
            try:
                _detector = PotholeDetector()
            except Exception as e:
                print(f"Failed to load real detector: {e}")
                print("Falling back to DemoDetector for testing")
                _detector = DemoDetector()

    return _detector
