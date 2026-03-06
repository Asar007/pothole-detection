# Pothole Detection & Complaint System

An event-driven serverless system on AWS that processes dashcam videos to automatically detect potholes, classify their severity, generate bilingual PDF complaints (Hindi/English), and email them to Indian government authorities.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [System Flow](#system-flow)
3. [AWS Resources](#aws-resources)
4. [Project Structure](#project-structure)
5. [Components Deep Dive](#components-deep-dive)
6. [Data Models](#data-models)
7. [Deployment](#deployment)
8. [Usage](#usage)
9. [Configuration](#configuration)
10. [Monitoring & Debugging](#monitoring--debugging)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           POTHOLE DETECTION SYSTEM                              │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│   ┌──────────┐      ┌─────────────┐      ┌─────────────────┐                   │
│   │  User    │      │     S3      │      │  EventBridge    │                   │
│   │ Uploads  │─────>│   Bucket    │─────>│     Rule        │                   │
│   │  Video   │      │             │      │                 │                   │
│   └──────────┘      └─────────────┘      └────────┬────────┘                   │
│                                                   │                             │
│                                                   ▼                             │
│   ┌─────────────────────────────────────────────────────────────────────────┐  │
│   │                      STEP FUNCTIONS PIPELINE                            │  │
│   │  ┌───────────────┐   ┌───────────────┐   ┌───────────────┐             │  │
│   │  │    Frame      │   │   Pothole     │   │   Complaint   │             │  │
│   │  │   Extractor   │──>│   Detector    │──>│   Generator   │             │  │
│   │  │   (Lambda)    │   │   (Lambda)    │   │   (Lambda)    │             │  │
│   │  └───────────────┘   └───────────────┘   └───────┬───────┘             │  │
│   │         │                   │                    │                      │  │
│   │         ▼                   ▼                    ▼                      │  │
│   │    Extract GPS         YOLOv8 ONNX          Generate PDF               │  │
│   │    + Frames            Inference            + Geocoding                 │  │
│   └─────────────────────────────────────────────────┬───────────────────────┘  │
│                                                     │                          │
│                                                     ▼                          │
│   ┌───────────────┐      ┌───────────────┐      ┌───────────────┐             │
│   │     SQS       │<─────│   Webhook     │<─────│   Send to     │             │
│   │    Queue      │      │  Dispatcher   │      │  Authority    │             │
│   └───────────────┘      └───────────────┘      └───────────────┘             │
│                                 │                                              │
│                                 ▼                                              │
│   ┌───────────────┐      ┌───────────────┐                                    │
│   │   DynamoDB    │      │   AWS SES     │                                    │
│   │   (Records)   │      │   (Email)     │                                    │
│   └───────────────┘      └───────────────┘                                    │
│                                                                                │
└────────────────────────────────────────────────────────────────────────────────┘
```

---

## System Flow

### Step-by-Step Process

```
1. VIDEO UPLOAD
   └─> User uploads dashcam video to S3: uploads/raw/{user_id}/{filename}.mp4

2. EVENT TRIGGER
   └─> EventBridge detects S3 Object Created event
   └─> Triggers Step Functions state machine with video metadata

3. FRAME EXTRACTION (Lambda: pothole-frame-extractor-dev)
   ├─> Downloads video from S3
   ├─> Extracts frames at 1 FPS using FFmpeg
   ├─> Extracts GPS metadata using multiple strategies:
   │   ├─> EXIF metadata
   │   ├─> FFprobe stream data
   │   ├─> Novatek dashcam format
   │   └─> GPX sidecar files
   ├─> Uploads frames to S3: processing/{video_id}/frames/
   └─> Returns frame paths + GPS coordinates

4. POTHOLE DETECTION (Lambda: pothole-detector-dev)
   ├─> Downloads frames from S3
   ├─> Runs YOLOv8 ONNX inference on each frame
   ├─> For each detection:
   │   ├─> Extracts bounding box + confidence
   │   ├─> Calculates severity score:
   │   │   └─> 40% size + 35% position + 25% confidence
   │   └─> Classifies into Stage 1/2/3
   ├─> Saves annotated frames to S3
   └─> Returns detection results with GPS + severity

5. COMPLAINT GENERATION (Lambda: pothole-complaint-generator-dev)
   ├─> Receives detection data
   ├─> Performs reverse geocoding (Nominatim API)
   ├─> Determines responsible authority:
   │   ├─> NHAI (National Highways)
   │   ├─> State PWD (State Roads)
   │   └─> Municipal Corporation (City Roads)
   ├─> Generates bilingual PDF complaint (Hindi + English)
   ├─> Includes QR code with complaint reference
   ├─> Uploads PDF to S3: complaints/{complaint_id}.pdf
   └─> Returns complaint metadata

6. WEBHOOK DISPATCH (Lambda: pothole-webhook-dispatcher-dev)
   ├─> Receives complaint data via SQS
   ├─> Sends email via AWS SES:
   │   ├─> To: Relevant authority email
   │   ├─> CC: User email
   │   └─> Attachment: Complaint PDF
   └─> Updates DynamoDB with delivery status

7. COMPLETION
   └─> All records stored in DynamoDB
   └─> User receives confirmation email
   └─> Authority receives official complaint
```

---

## AWS Resources

### Infrastructure Stack (pothole-detection-core-dev)

| Resource | Name | Purpose |
|----------|------|---------|
| S3 Bucket | `pothole-detection-dev-258049577439` | Video uploads, frames, PDFs |
| DynamoDB Table | `pothole-detection-dev` | Single-table design for all data |
| SQS Queue | `pothole-webhook-queue-dev` | Webhook delivery queue |
| SQS DLQ | `pothole-webhook-dlq-dev` | Failed webhook retries |
| SNS Topic | `pothole-alerts-dev` | System alerts |
| ECR Repo | `pothole-frame-extractor-dev` | Frame extractor container |
| ECR Repo | `pothole-detector-dev` | Pothole detector container |

### Lambda Stack (pothole-detection-lambdas-dev)

| Lambda Function | Type | Memory | Timeout | Trigger |
|-----------------|------|--------|---------|---------|
| `pothole-frame-extractor-dev` | Container | 2048 MB | 120s | Step Functions |
| `pothole-detector-dev` | Container | 3008 MB | 300s | Step Functions |
| `pothole-complaint-generator-dev` | Zip | 512 MB | 60s | Step Functions |
| `pothole-webhook-dispatcher-dev` | Zip | 256 MB | 30s | SQS |

### Other Resources

| Resource | Name | Purpose |
|----------|------|---------|
| Step Functions | `pothole-pipeline-dev` | Orchestrates the pipeline |
| EventBridge Rule | `pothole-s3-upload-trigger-dev` | Triggers on S3 upload |
| CloudWatch Logs | `/aws/states/pothole-pipeline-dev` | Pipeline execution logs |

---

## Project Structure

```
pothole-detection/
├── README.md                          # This documentation
├── Makefile                           # Build and deploy commands
│
├── shared/                            # Shared Python modules
│   ├── __init__.py
│   ├── models.py                      # Data models (Pydantic)
│   └── dynamodb.py                    # DynamoDB operations
│
├── frame-extractor/                   # Frame Extraction Lambda
│   ├── Dockerfile                     # Container definition
│   ├── requirements.txt               # Python dependencies
│   ├── handler.py                     # Lambda entry point
│   └── gps_extractor.py              # GPS extraction strategies
│
├── pothole-detector/                  # Pothole Detection Lambda
│   ├── Dockerfile                     # Container definition
│   ├── requirements.txt               # Python dependencies
│   ├── handler.py                     # Lambda entry point
│   ├── detector.py                    # YOLOv8 ONNX inference
│   └── severity.py                    # Severity classification
│
├── complaint-generator/               # Complaint Generation Lambda
│   ├── requirements.txt               # Python dependencies
│   ├── handler.py                     # Lambda entry point
│   ├── pdf_generator.py              # PDF generation (WeasyPrint)
│   ├── geocoding.py                  # Reverse geocoding + authority routing
│   └── templates/
│       └── complaint_bilingual.html  # HTML template for PDF
│
├── webhook-dispatcher/                # Email Dispatch Lambda
│   ├── requirements.txt               # Python dependencies
│   ├── handler.py                     # Lambda entry point
│   └── email_submitter.py            # SES email sending
│
├── api/                               # Frontend API Lambda
│   ├── handler.py                     # REST API endpoints
│   └── requirements.txt               # Python dependencies
│
├── frontend/                          # React Web Application
│   ├── package.json                   # NPM dependencies
│   ├── vite.config.js                 # Vite build config
│   ├── tailwind.config.js             # TailwindCSS config
│   ├── .env.example                   # Environment template
│   ├── index.html                     # Entry HTML
│   └── src/
│       ├── main.jsx                   # React entry
│       ├── App.jsx                    # Router + auth
│       ├── config/aws-config.js       # AWS configuration
│       ├── components/                # React components
│       ├── pages/                     # Page components
│       └── hooks/                     # Custom hooks
│
├── infrastructure/                    # AWS Infrastructure
│   ├── template.yaml                  # Full SAM template
│   ├── template-lambdas.yaml         # Lambda-only SAM template
│   ├── template-frontend.yaml        # Frontend infrastructure (Cognito, API GW, CloudFront)
│   ├── template-api.yaml             # Standalone API template
│   ├── deploy-core.yaml              # Core infrastructure CFN
│   └── step-functions/
│       └── pipeline.asl.json         # Step Functions definition
│
├── models/                            # ML Models
│   └── yolov8s.onnx                  # YOLOv8 model (base)
│
└── tests/                             # Test files
    ├── test_frame_extractor.py
    ├── test_pothole_detector.py
    └── test_complaint_generator.py
```

---

## Components Deep Dive

### 1. Frame Extractor (`frame-extractor/`)

**Purpose:** Extract video frames and GPS metadata from dashcam videos.

**Key Features:**
- Extracts frames at 1 FPS using FFmpeg
- Multiple GPS extraction strategies for compatibility
- Supports various dashcam formats (Novatek, generic MP4)

**GPS Extraction Strategies:**
```python
1. EXIF Metadata    - Standard image GPS tags
2. FFprobe          - Video stream GPS data
3. Novatek Format   - Proprietary dashcam GPS format
4. GPX Sidecar      - External GPX track files
```

**Input:**
```json
{
  "s3_bucket": "pothole-detection-dev-...",
  "s3_key": "uploads/raw/user123/video.mp4",
  "video_id": "uuid-1234"
}
```

**Output:**
```json
{
  "video_id": "uuid-1234",
  "frame_count": 120,
  "frames": [
    {
      "frame_number": 1,
      "s3_key": "processing/uuid-1234/frames/frame_0001.jpg",
      "timestamp": 0.0,
      "gps": {"latitude": 28.6139, "longitude": 77.2090}
    }
  ]
}
```

---

### 2. Pothole Detector (`pothole-detector/`)

**Purpose:** Detect potholes in frames using YOLOv8 and classify severity.

**Key Features:**
- YOLOv8 inference via ONNX Runtime (no PyTorch needed)
- Non-Maximum Suppression (NMS) for overlapping detections
- 3-stage severity classification

**Severity Classification Formula:**
```
severity_score = (0.40 × size_factor) + (0.35 × position_factor) + (0.25 × confidence)

Where:
- size_factor = bbox_area / frame_area (larger = more severe)
- position_factor = 1.0 if in driving lane, 0.5 if on edge
- confidence = model confidence score

Stages:
- Stage 1 (Minor):    score < 0.4
- Stage 2 (Moderate): score 0.4 - 0.7
- Stage 3 (Severe):   score > 0.7
```

**Input:**
```json
{
  "video_id": "uuid-1234",
  "frames": [
    {"frame_number": 1, "s3_key": "...", "gps": {...}}
  ]
}
```

**Output:**
```json
{
  "video_id": "uuid-1234",
  "detections": [
    {
      "frame_number": 45,
      "pothole_id": "ph-001",
      "bbox": [100, 200, 150, 80],
      "confidence": 0.87,
      "severity": "Stage 2",
      "severity_score": 0.65,
      "gps": {"latitude": 28.6139, "longitude": 77.2090}
    }
  ]
}
```

---

### 3. Complaint Generator (`complaint-generator/`)

**Purpose:** Generate official bilingual PDF complaints with proper formatting.

**Key Features:**
- Reverse geocoding via Nominatim API
- Automatic authority routing (NHAI/PWD/Municipal)
- Bilingual template (Hindi + English)
- QR code with complaint reference

**Authority Routing Logic:**
```python
def determine_authority(road_info):
    if "NH" in road_info or "National Highway" in road_info:
        return "NHAI"  # National Highways Authority of India
    elif "SH" in road_info or "State Highway" in road_info:
        return "PWD"   # Public Works Department
    else:
        return "Municipal Corporation"
```

**PDF Template Structure:**
```
┌─────────────────────────────────────────┐
│           POTHOLE COMPLAINT             │
│         गड्ढा शिकायत पत्र              │
├─────────────────────────────────────────┤
│ Reference: PH-2026-XXXXX                │
│ Date: 05-03-2026                        │
├─────────────────────────────────────────┤
│ LOCATION / स्थान:                       │
│ [Address from reverse geocoding]        │
│ GPS: 28.6139°N, 77.2090°E              │
├─────────────────────────────────────────┤
│ SEVERITY / गंभीरता: Stage 2 (Moderate) │
├─────────────────────────────────────────┤
│ EVIDENCE / साक्ष्य:                     │
│ [Annotated frame image]                 │
├─────────────────────────────────────────┤
│ [QR Code]                               │
└─────────────────────────────────────────┘
```

---

### 4. Webhook Dispatcher (`webhook-dispatcher/`)

**Purpose:** Send complaint emails to authorities via AWS SES.

**Key Features:**
- SES email with PDF attachment
- Retry mechanism via SQS
- Dead Letter Queue for failures
- Delivery status tracking in DynamoDB

**Email Structure:**
```
To: authority@gov.in
CC: user@email.com
Subject: Pothole Complaint - Reference PH-2026-XXXXX

Body:
Dear Sir/Madam,

Please find attached an official complaint regarding a pothole...

Attachment: complaint_PH-2026-XXXXX.pdf
```

---

## Data Models

### DynamoDB Single-Table Design

**Primary Key:** `PK` (Partition Key), `SK` (Sort Key)

**Entity Types:**

| Entity | PK | SK | GSI1PK | GSI1SK |
|--------|----|----|--------|--------|
| Video Upload | `VIDEO#{video_id}` | `METADATA` | `USER#{user_id}` | `VIDEO#{timestamp}` |
| Detection | `VIDEO#{video_id}` | `DETECTION#{detection_id}` | `USER#{user_id}` | `DETECTION#{timestamp}` |
| Complaint | `COMPLAINT#{complaint_id}` | `METADATA` | `USER#{user_id}` | `COMPLAINT#{timestamp}` |
| Webhook | `COMPLAINT#{complaint_id}` | `WEBHOOK#{webhook_id}` | `STATUS#{status}` | `WEBHOOK#{timestamp}` |

---

## Deployment

### Prerequisites

- AWS CLI configured with appropriate permissions
- Docker Desktop installed and running
- SAM CLI installed
- Python 3.9+ (for local development)

### Deploy Commands

```bash
# 1. Deploy core infrastructure (S3, DynamoDB, SQS, SNS, ECR)
aws cloudformation deploy \
  --template-file infrastructure/deploy-core.yaml \
  --stack-name pothole-detection-core-dev \
  --parameter-overrides Environment=dev AlertEmail=your@email.com \
  --capabilities CAPABILITY_IAM \
  --region ap-south-1

# 2. Build and push container images
docker build -t pothole-frame-extractor-dev -f frame-extractor/Dockerfile .
docker build -t pothole-detector-dev -f pothole-detector/Dockerfile .

aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.ap-south-1.amazonaws.com

docker tag pothole-frame-extractor-dev:latest <account-id>.dkr.ecr.ap-south-1.amazonaws.com/pothole-frame-extractor-dev:latest
docker push <account-id>.dkr.ecr.ap-south-1.amazonaws.com/pothole-frame-extractor-dev:latest

docker tag pothole-detector-dev:latest <account-id>.dkr.ecr.ap-south-1.amazonaws.com/pothole-detector-dev:latest
docker push <account-id>.dkr.ecr.ap-south-1.amazonaws.com/pothole-detector-dev:latest

# 3. Deploy Lambda functions and Step Functions
sam build --template-file infrastructure/template-lambdas.yaml --use-container
sam deploy --stack-name pothole-detection-lambdas-dev \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides Environment=dev SESEmail=your@email.com \
  --resolve-image-repos --resolve-s3 \
  --region ap-south-1
```

### Verify SES Email

```bash
# Check verification status
aws ses get-identity-verification-attributes \
  --identities your@email.com \
  --region ap-south-1
```

---

## Usage

### Upload a Video

```bash
# Upload dashcam video to trigger the pipeline
aws s3 cp dashcam-video.mp4 \
  s3://pothole-detection-dev-258049577439/uploads/raw/user123/dashcam.mp4 \
  --region ap-south-1
```

### Monitor Execution

```bash
# List recent executions
aws stepfunctions list-executions \
  --state-machine-arn arn:aws:states:ap-south-1:258049577439:stateMachine:pothole-pipeline-dev \
  --region ap-south-1

# Get execution details
aws stepfunctions describe-execution \
  --execution-arn <execution-arn> \
  --region ap-south-1

# View execution history
aws stepfunctions get-execution-history \
  --execution-arn <execution-arn> \
  --region ap-south-1
```

### Check Lambda Logs

```bash
# Frame Extractor logs
aws logs tail /aws/lambda/pothole-frame-extractor-dev --region ap-south-1 --follow

# Pothole Detector logs
aws logs tail /aws/lambda/pothole-detector-dev --region ap-south-1 --follow

# Complaint Generator logs
aws logs tail /aws/lambda/pothole-complaint-generator-dev --region ap-south-1 --follow
```

---

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | Deployment environment | `dev` |
| `S3_BUCKET` | S3 bucket name | Auto-generated |
| `DYNAMODB_TABLE` | DynamoDB table name | `pothole-detection-{env}` |
| `WEBHOOK_QUEUE_URL` | SQS queue URL | Auto-generated |
| `SES_EMAIL` | Verified SES email | Required |
| `MODEL_PATH` | Path to ONNX model | `/var/task/models/yolov8_pothole.onnx` |

### S3 Bucket Structure

```
pothole-detection-dev-{account-id}/
├── uploads/
│   └── raw/
│       └── {user_id}/
│           └── {filename}.mp4          # Original videos
├── processing/
│   └── {video_id}/
│       └── frames/
│           └── frame_XXXX.jpg          # Extracted frames
├── detections/
│   └── {video_id}/
│       └── annotated_XXXX.jpg          # Annotated frames
└── complaints/
    └── {complaint_id}.pdf              # Generated PDFs
```

---

## Monitoring & Debugging

### CloudWatch Dashboards

Create a dashboard with these metrics:
- Lambda invocations and errors
- Step Functions execution status
- SQS message counts
- DynamoDB read/write capacity

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| Execution never starts | EventBridge rule not matching | Check S3 prefix is `uploads/raw/` |
| Frame extraction fails | FFmpeg/ExifTool not installed | Rebuild Docker image |
| Detection timeout | Large video/many frames | Increase Lambda timeout |
| Email not sent | SES not verified | Verify email address in SES |
| PDF generation fails | Missing fonts | Install required fonts in Lambda |

### Debug Commands

```bash
# Check S3 bucket contents
aws s3 ls s3://pothole-detection-dev-258049577439/ --recursive --region ap-south-1

# Check DynamoDB items
aws dynamodb scan --table-name pothole-detection-dev --region ap-south-1

# Check SQS messages
aws sqs get-queue-attributes \
  --queue-url https://sqs.ap-south-1.amazonaws.com/258049577439/pothole-webhook-queue-dev \
  --attribute-names All \
  --region ap-south-1

# Check failed webhooks (DLQ)
aws sqs receive-message \
  --queue-url https://sqs.ap-south-1.amazonaws.com/258049577439/pothole-webhook-dlq-dev \
  --region ap-south-1
```

---

## Cost Estimation (Monthly)

| Service | Usage | Estimated Cost |
|---------|-------|----------------|
| S3 | 10 GB storage | ~$0.25 |
| Lambda | 10,000 invocations | ~$2.00 |
| Step Functions | 10,000 transitions | ~$0.25 |
| DynamoDB | On-demand | ~$1.00 |
| SQS | 100,000 requests | ~$0.04 |
| SES | 1,000 emails | ~$0.10 |
| **Total** | | **~$4/month** |

---

## Frontend Application

The system includes a React-based web application for uploading videos and viewing results.

### Frontend Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     FRONTEND APPLICATION                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│   ┌──────────────┐      ┌──────────────┐      ┌─────────────┐  │
│   │   CloudFront │      │   S3 Bucket  │      │   Cognito   │  │
│   │     (CDN)    │─────>│   (Static)   │      │ (Auth/OAuth)│  │
│   └──────────────┘      └──────────────┘      └──────┬──────┘  │
│          │                                           │          │
│          │              ┌────────────────────────────┘          │
│          │              │                                       │
│          ▼              ▼                                       │
│   ┌────────────────────────────┐                               │
│   │       API Gateway          │                               │
│   │  (Cognito JWT Authorizer)  │                               │
│   └─────────────┬──────────────┘                               │
│                 │                                               │
│                 ▼                                               │
│   ┌─────────────────────────────┐                              │
│   │      API Lambda             │                              │
│   │  • Presigned URLs           │                              │
│   │  • Upload Status            │                              │
│   │  • PDF Downloads            │                              │
│   └─────────────────────────────┘                              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Frontend Structure

```
frontend/
├── package.json              # Dependencies
├── vite.config.js            # Vite build config
├── tailwind.config.js        # TailwindCSS config
├── index.html                # Entry HTML
├── .env.example              # Environment template
├── src/
│   ├── main.jsx              # React entry point
│   ├── App.jsx               # Router + auth wrapper
│   ├── index.css             # Tailwind imports
│   ├── config/
│   │   └── aws-config.js     # Cognito + API config
│   ├── components/
│   │   ├── Layout.jsx        # Nav + responsive shell
│   │   ├── AuthButton.jsx    # Sign in/out
│   │   ├── VideoUpload.jsx   # Drag-drop upload
│   │   ├── UploadList.jsx    # Upload history
│   │   ├── StatusTracker.jsx # Pipeline progress
│   │   ├── ResultsView.jsx   # Detection results
│   │   └── ComplaintCard.jsx # PDF download
│   ├── pages/
│   │   ├── Home.jsx          # Landing + upload
│   │   ├── Dashboard.jsx     # Upload list
│   │   └── UploadDetail.jsx  # Single upload view
│   └── hooks/
│       ├── useAuth.js        # Cognito auth hook
│       └── useUpload.js      # Upload state management
└── public/
    └── favicon.svg
```

### Frontend API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | /uploads/presign | Get presigned S3 upload URL |
| GET | /uploads | List user's uploads |
| GET | /uploads/{id} | Get upload status & results |
| POST | /uploads/{id}/gps | Submit manual GPS coordinates |
| GET | /complaints/{id}/pdf | Get PDF download URL |

### Deploy Frontend

**1. Deploy Infrastructure (Cognito + API Gateway + CloudFront)**

```bash
cd infrastructure
sam build --template-file template-frontend.yaml
sam deploy --stack-name pothole-frontend-dev \
  --parameter-overrides Environment=dev \
  --capabilities CAPABILITY_IAM \
  --region ap-south-1
```

**2. Note the outputs:**
```bash
aws cloudformation describe-stacks \
  --stack-name pothole-frontend-dev \
  --query 'Stacks[0].Outputs' \
  --region ap-south-1
```

**3. Configure frontend:**
```bash
cd frontend
cp .env.example .env.local
# Edit .env.local with values from CloudFormation outputs
```

**4. Build and deploy:**
```bash
npm install
npm run build

# Upload to S3
aws s3 sync dist/ s3://pothole-detection-frontend-dev-{account-id}/ --delete

# Invalidate CloudFront cache
aws cloudfront create-invalidation \
  --distribution-id {distribution-id} \
  --paths "/*"
```

### Local Development

```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:5173
```

The frontend runs in "demo mode" when Cognito is not configured, allowing testing without authentication.

---

## Future Enhancements

1. **Model Improvement**: Train custom YOLOv8 model on Indian pothole dataset
2. **Real-time Processing**: Add Kinesis for live dashcam streaming
3. **Mobile App**: React Native app for direct video capture
4. **Analytics Dashboard**: QuickSight dashboard for pothole statistics
5. **Authority Integration**: Direct API integration with CPGRAMS/state portals
6. **Multi-language Support**: Add more regional languages

---

## License

MIT License - See LICENSE file for details.

---

## Support

For issues or questions:
- Create an issue on GitHub
- Email: support@example.com
