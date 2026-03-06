"""
Frame Extractor Lambda Handler
Extracts frames from video at 1 FPS and GPS metadata.
"""

import os
import json
import tempfile
import uuid
from typing import List, Dict, Any, Optional

import boto3
import cv2
import numpy as np

from gps_extractor import extract_gps_from_video

# Initialize AWS clients
s3_client = boto3.client('s3')

# Configuration
FRAMES_PER_SECOND = 1  # Extract 1 frame per second
MAX_FRAMES = 15  # Maximum frames to extract from any video
FRAME_QUALITY = 85  # JPEG quality for extracted frames


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for frame extraction.

    Input event:
    {
        "upload_id": "string",  # optional - extracted from s3_key if not provided
        "user_id": "string",    # optional - extracted from s3_key if not provided
        "s3_bucket": "string",
        "s3_key": "string",
        "filename": "string"
    }

    Output:
    {
        "upload_id": "string",
        "frame_count": int,
        "frame_s3_keys": ["string"],
        "gps_location": {...} or null,
        "gps_source": "string" or null
    }
    """
    print(f"Frame Extractor invoked with event: {json.dumps(event)}")

    s3_bucket = event['s3_bucket']
    s3_key = event['s3_key']

    # Extract upload_id and user_id from s3_key if not provided
    # S3 key format: uploads/raw/{user_id}/{upload_id}/{filename}
    upload_id = event.get('upload_id')
    user_id = event.get('user_id')

    if not upload_id or not user_id:
        key_parts = s3_key.split('/')
        # Expected: ['uploads', 'raw', 'user_id', 'upload_id', 'filename']
        if len(key_parts) >= 5 and key_parts[0] == 'uploads' and key_parts[1] == 'raw':
            user_id = user_id or key_parts[2]
            upload_id = upload_id or key_parts[3]
            print(f"Extracted from S3 key - user_id: {user_id}, upload_id: {upload_id}")
        else:
            # Fallback: generate upload_id if we can't parse
            upload_id = upload_id or str(uuid.uuid4())
            user_id = user_id or 'unknown'
            print(f"Using fallback - user_id: {user_id}, upload_id: {upload_id}")

    # Create temp directory for processing
    with tempfile.TemporaryDirectory() as temp_dir:
        # Download video from S3
        video_path = os.path.join(temp_dir, 'input_video.mp4')
        print(f"Downloading video from s3://{s3_bucket}/{s3_key}")
        s3_client.download_file(s3_bucket, s3_key, video_path)

        # Extract GPS metadata
        print("Extracting GPS metadata...")
        gps_data = extract_gps_from_video(video_path)
        gps_source = gps_data.get('source') if gps_data else None

        if gps_data:
            print(f"GPS found: {gps_data['latitude']}, {gps_data['longitude']} (source: {gps_source})")
            # Remove source from gps_data for cleaner output
            gps_location = {
                'latitude': gps_data['latitude'],
                'longitude': gps_data['longitude'],
            }
            if gps_data.get('altitude'):
                gps_location['altitude'] = gps_data['altitude']
        else:
            print("No GPS data found in video")
            gps_location = None

        # Extract frames
        print("Extracting frames from video...")
        frame_paths = extract_frames(video_path, temp_dir, upload_id)
        print(f"Extracted {len(frame_paths)} frames")

        # Upload frames to S3
        frame_s3_keys = upload_frames(
            frame_paths,
            s3_bucket,
            upload_id,
            user_id
        )

    return {
        'upload_id': upload_id,
        'frame_count': len(frame_s3_keys),
        'frame_s3_keys': frame_s3_keys,
        'gps_location': gps_location,
        'gps_source': gps_source
    }


def extract_frames(
    video_path: str,
    output_dir: str,
    upload_id: str
) -> List[str]:
    """
    Extract frames from video at specified FPS.

    Args:
        video_path: Path to input video
        output_dir: Directory to save frames
        upload_id: Upload ID for naming

    Returns:
        List of paths to extracted frame images
    """
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError(f"Could not open video: {video_path}")

    # Get video properties
    video_fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / video_fps if video_fps > 0 else 0

    print(f"Video: {video_fps:.1f} FPS, {total_frames} frames, {duration:.1f}s duration")

    # Calculate frame interval for target FPS
    frame_interval = int(video_fps / FRAMES_PER_SECOND) if video_fps > 0 else 1

    extracted_frames = []
    frame_number = 0
    extracted_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Extract frame at interval
        if frame_number % frame_interval == 0 and extracted_count < MAX_FRAMES:
            # Generate frame filename
            frame_filename = f"frame_{upload_id}_{extracted_count:04d}.jpg"
            frame_path = os.path.join(output_dir, frame_filename)

            # Save frame as JPEG
            cv2.imwrite(
                frame_path,
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, FRAME_QUALITY]
            )

            extracted_frames.append(frame_path)
            extracted_count += 1

        frame_number += 1

    cap.release()

    return extracted_frames


def upload_frames(
    frame_paths: List[str],
    s3_bucket: str,
    upload_id: str,
    user_id: str
) -> List[str]:
    """
    Upload extracted frames to S3.

    Args:
        frame_paths: Local paths to frames
        s3_bucket: Target S3 bucket
        upload_id: Upload ID for path
        user_id: User ID for path

    Returns:
        List of S3 keys for uploaded frames
    """
    s3_keys = []

    for frame_path in frame_paths:
        filename = os.path.basename(frame_path)
        s3_key = f"processing/frames/{upload_id}/{filename}"

        print(f"Uploading frame to s3://{s3_bucket}/{s3_key}")
        s3_client.upload_file(
            frame_path,
            s3_bucket,
            s3_key,
            ExtraArgs={'ContentType': 'image/jpeg'}
        )

        s3_keys.append(s3_key)

    return s3_keys


def get_video_metadata(video_path: str) -> Dict[str, Any]:
    """Get basic video metadata using OpenCV."""
    cap = cv2.VideoCapture(video_path)

    metadata = {
        'fps': cap.get(cv2.CAP_PROP_FPS),
        'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        'codec': int(cap.get(cv2.CAP_PROP_FOURCC)),
    }

    if metadata['fps'] > 0:
        metadata['duration'] = metadata['frame_count'] / metadata['fps']

    cap.release()
    return metadata
