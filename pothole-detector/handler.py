"""
Pothole Detector Lambda Handler
Runs inference on frames using Gemini Vision API or YOLOv8 fallback.
"""

import os
import json
import tempfile
import uuid
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

import boto3
import cv2
import numpy as np

from detector import draw_detections, Detection
from severity import SeverityClassifier, get_max_severity, SeverityLevel

# Initialize AWS clients
s3_client = boto3.client('s3')

# Configuration
MAX_DETECTIONS_PER_FRAME = 10
ANNOTATED_FRAME_QUALITY = 85
# Detector preference: Roboflow (serverless API) > YOLO (local) > Gemini
USE_ROBOFLOW = os.environ.get('USE_ROBOFLOW', 'true').lower() == 'true'
MAX_PARALLEL_FRAMES = 3  # Reduced for API rate limits

# Initialize detector based on configuration
_detector = None

def get_detector():
    """Get the appropriate detector (Roboflow preferred)."""
    global _detector
    if _detector is not None:
        return _detector

    # Try Roboflow first (serverless, no local model needed)
    if USE_ROBOFLOW:
        try:
            from roboflow_detector import get_roboflow_detector
            _detector = get_roboflow_detector()
            print("Using Roboflow Serverless detector")
            return _detector
        except Exception as e:
            print(f"Failed to initialize Roboflow detector: {e}")

    # Fall back to local YOLO
    try:
        from detector import get_detector as get_local_detector
        _detector = get_local_detector()
        if _detector.__class__.__name__ == 'PotholeDetector':
            print("Using YOLOv12 ONNX detector")
            return _detector
    except Exception as e:
        print(f"Failed to initialize YOLO detector: {e}")

    # Fall back to Gemini
    if os.environ.get('GEMINI_API_KEY'):
        try:
            from gemini_detector import get_gemini_detector
            _detector = get_gemini_detector()
            print("Using Gemini Vision API for detection")
            return _detector
        except Exception as e:
            print(f"Failed to initialize Gemini detector: {e}")

    # Final fallback to Demo detector
    from detector import get_detector as get_local_detector
    _detector = get_local_detector()
    print("Using fallback detector")
    return _detector


def process_single_frame(args: tuple) -> Dict[str, Any]:
    """
    Process a single frame for pothole detection.
    Designed to run in parallel threads.
    """
    frame_idx, s3_key, s3_bucket, upload_id, temp_dir, detector = args

    result = {
        'frame_idx': frame_idx,
        's3_key': s3_key,
        'detections': [],
        'annotated_key': None,
        'frame_size': None,
        'error': None
    }

    try:
        # Download frame
        frame_path = os.path.join(temp_dir, f"frame_{frame_idx}.jpg")
        s3_client.download_file(s3_bucket, s3_key, frame_path)

        # Load image
        image = cv2.imread(frame_path)
        if image is None:
            result['error'] = f"Could not load frame {s3_key}"
            return result

        height, width = image.shape[:2]
        result['frame_size'] = (width, height)

        # Run detection
        detections = detector.detect(image)
        print(f"Frame {frame_idx}: Found {len(detections)} detections")

        if detections:
            # Limit detections per frame
            detections = detections[:MAX_DETECTIONS_PER_FRAME]

            # Add frame context to detections
            for det_idx, det in enumerate(detections):
                detection_dict = {
                    'detection_id': f"{upload_id}_{frame_idx}_{det_idx}",
                    'frame_number': frame_idx,
                    'frame_s3_key': s3_key,
                    'confidence': det.confidence,
                    'bbox': det.bbox,
                    'class_name': det.class_name
                }
                result['detections'].append(detection_dict)

            # Create annotated frame
            from detector import draw_detections
            annotated = draw_detections(image, detections)
            annotated_path = os.path.join(temp_dir, f"annotated_{frame_idx}.jpg")
            cv2.imwrite(
                annotated_path,
                annotated,
                [cv2.IMWRITE_JPEG_QUALITY, ANNOTATED_FRAME_QUALITY]
            )

            # Upload annotated frame
            annotated_s3_key = f"processing/detections/{upload_id}/annotated_{frame_idx}.jpg"
            s3_client.upload_file(
                annotated_path,
                s3_bucket,
                annotated_s3_key,
                ExtraArgs={'ContentType': 'image/jpeg'}
            )
            result['annotated_key'] = annotated_s3_key

    except Exception as e:
        result['error'] = str(e)
        print(f"Error processing frame {frame_idx}: {e}")

    return result


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for pothole detection.

    Input event:
    {
        "upload_id": "string",
        "s3_bucket": "string",
        "frame_s3_keys": ["string"]
    }

    Output:
    {
        "upload_id": "string",
        "detection_count": int,
        "detections": [SeverityResult],
        "max_severity": "string",
        "annotated_frame_keys": ["string"]
    }
    """
    print(f"Pothole Detector invoked with event: {json.dumps(event)}")

    upload_id = event['upload_id']
    s3_bucket = event['s3_bucket']
    frame_s3_keys = event['frame_s3_keys']

    # Initialize detector
    detector = get_detector()

    all_detections = []
    annotated_keys = []
    frame_sizes = {}

    with tempfile.TemporaryDirectory() as temp_dir:
        # Prepare arguments for parallel processing
        frame_args = [
            (frame_idx, s3_key, s3_bucket, upload_id, temp_dir, detector)
            for frame_idx, s3_key in enumerate(frame_s3_keys)
        ]

        print(f"Processing {len(frame_s3_keys)} frames in parallel (max {MAX_PARALLEL_FRAMES} concurrent)")

        # Process frames in parallel
        with ThreadPoolExecutor(max_workers=MAX_PARALLEL_FRAMES) as executor:
            future_to_frame = {
                executor.submit(process_single_frame, args): args[0]
                for args in frame_args
            }

            for future in as_completed(future_to_frame):
                frame_idx = future_to_frame[future]
                try:
                    result = future.result()

                    if result['error']:
                        print(f"Warning: Frame {frame_idx} error: {result['error']}")
                        continue

                    if result['frame_size']:
                        frame_sizes[result['frame_idx']] = result['frame_size']

                    all_detections.extend(result['detections'])

                    if result['annotated_key']:
                        annotated_keys.append(result['annotated_key'])

                except Exception as e:
                    print(f"Exception processing frame {frame_idx}: {e}")

    # Classify severity for all detections
    if all_detections:
        classifier = SeverityClassifier()
        severity_results = classifier.classify_all(all_detections, frame_sizes)

        # Convert to serializable format
        classified_detections = [r.to_dict() for r in severity_results]

        # Get max severity
        max_severity = get_max_severity(severity_results)
    else:
        classified_detections = []
        max_severity = SeverityLevel.STAGE_1_MINOR

    print(f"Total detections: {len(classified_detections)}, Max severity: {max_severity.value}")

    return {
        'upload_id': upload_id,
        'detection_count': len(classified_detections),
        'detections': classified_detections,
        'max_severity': max_severity.value,
        'annotated_frame_keys': annotated_keys
    }


def get_detection_summary(detections: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generate summary statistics for detections.

    Args:
        detections: List of classified detection dicts

    Returns:
        Summary statistics
    """
    if not detections:
        return {
            'total_count': 0,
            'by_severity': {},
            'avg_confidence': 0,
            'avg_severity_score': 0
        }

    severity_counts = {}
    total_confidence = 0
    total_severity_score = 0

    for det in detections:
        level = det['severity_level']
        severity_counts[level] = severity_counts.get(level, 0) + 1
        total_confidence += det['confidence']
        total_severity_score += det['severity_score']

    return {
        'total_count': len(detections),
        'by_severity': severity_counts,
        'avg_confidence': round(total_confidence / len(detections), 4),
        'avg_severity_score': round(total_severity_score / len(detections), 4)
    }
