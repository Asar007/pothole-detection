"""
Download YOLOv12 pothole detection model from Roboflow.
Model: pothole-fine-tuning-ghl9u (fine-tuned for ZED cameras)
Usage: python download_roboflow_model.py <YOUR_ROBOFLOW_API_KEY>
"""

import sys
import os

def download_model(api_key: str):
    try:
        from roboflow import Roboflow
    except ImportError:
        print("Installing roboflow package...")
        os.system("pip install roboflow")
        from roboflow import Roboflow

    rf = Roboflow(api_key=api_key)

    # Access the project - pothole-fine-tuning from pothole-model-for-zed-cameras workspace
    project = rf.workspace("pothole-model-for-zed-cameras").project("pothole-fine-tuning-ghl9u")

    # Get the latest version
    version = project.version(1)  # Adjust version number if needed

    # Download in ONNX format
    print("Downloading model in ONNX format...")
    model = version.download("onnx")

    print(f"\nModel downloaded to: {model}")
    print("\nNext steps:")
    print("1. Find the .onnx file in the downloaded folder")
    print("2. Rename it to 'yolov12_pothole.onnx'")
    print("3. Upload to S3:")
    print("   aws s3 cp yolov12_pothole.onnx s3://pothole-detection-dev-258049577439/models/yolov12_pothole.onnx")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python download_roboflow_model.py <ROBOFLOW_API_KEY>")
        print("\nGet your API key from: https://app.roboflow.com/settings/api")
        sys.exit(1)

    download_model(sys.argv[1])
