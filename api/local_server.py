"""
Local development server for Pothole Detection API
Mimics API Gateway + Lambda for frontend testing
"""

import json
import os
import uuid
import http.server
import socketserver
from datetime import datetime
from urllib.parse import urlparse, parse_qs
import threading

# In-memory storage for demo
uploads_db = {}
complaints_db = {}

PORT = 3001

class CORSRequestHandler(http.server.BaseHTTPRequestHandler):
    """HTTP handler with CORS support"""

    def send_cors_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')

    def send_json_response(self, status_code, data):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_cors_headers()
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        # GET /uploads - List uploads
        if path == '/uploads':
            uploads = list(uploads_db.values())
            uploads.sort(key=lambda x: x.get('created_at', ''), reverse=True)
            self.send_json_response(200, {'uploads': uploads, 'count': len(uploads)})
            return

        # GET /uploads/{id} - Get upload details
        if path.startswith('/uploads/') and '/gps' not in path:
            upload_id = path.split('/')[2]
            if upload_id in uploads_db:
                upload = uploads_db[upload_id].copy()
                # Add mock annotated frames
                if upload.get('status') == 'COMPLETED':
                    upload['annotated_frames'] = [
                        {'s3_key': f'frame_{i}.jpg', 'url': f'https://picsum.photos/seed/{upload_id}{i}/640/360'}
                        for i in range(3)
                    ]
                # Add complaint if exists
                if upload.get('complaint_id') and upload['complaint_id'] in complaints_db:
                    upload['complaint'] = complaints_db[upload['complaint_id']]
                self.send_json_response(200, upload)
            else:
                self.send_json_response(404, {'error': 'Upload not found'})
            return

        # GET /complaints/{id}/pdf - Get PDF URL
        if path.startswith('/complaints/') and path.endswith('/pdf'):
            complaint_id = path.split('/')[2]
            if complaint_id in complaints_db:
                self.send_json_response(200, {
                    'complaint_id': complaint_id,
                    'reference_number': complaints_db[complaint_id].get('reference_number'),
                    'download_url': f'https://example.com/complaints/{complaint_id}.pdf',
                    'expires_in': 3600
                })
            else:
                self.send_json_response(404, {'error': 'Complaint not found'})
            return

        self.send_json_response(404, {'error': 'Not found'})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get('Content-Length', 0))
        body = {}
        if content_length > 0:
            body = json.loads(self.rfile.read(content_length))

        # POST /uploads/presign - Get presigned URL
        if path == '/uploads/presign':
            filename = body.get('filename', 'video.mp4')
            file_size = body.get('file_size', 0)

            # Validate
            if file_size > 50 * 1024 * 1024:
                self.send_json_response(400, {'error': 'File too large (max 50MB)'})
                return

            upload_id = str(uuid.uuid4())
            now = datetime.utcnow().isoformat()

            # Create upload record
            uploads_db[upload_id] = {
                'upload_id': upload_id,
                'filename': filename,
                'status': 'PENDING_UPLOAD',
                'created_at': now,
                'updated_at': now,
                'frame_count': 0,
                'detection_count': 0,
            }

            # Start simulated processing in background
            threading.Thread(target=simulate_processing, args=(upload_id,), daemon=True).start()

            self.send_json_response(200, {
                'upload_id': upload_id,
                'presigned_url': f'https://httpbin.org/put',  # Mock URL that accepts PUT
                's3_key': f'uploads/raw/demo-user/{upload_id}/{filename}',
                'expires_in': 900
            })
            return

        # POST /uploads/{id}/gps - Submit GPS
        if path.startswith('/uploads/') and path.endswith('/gps'):
            upload_id = path.split('/')[2]
            if upload_id not in uploads_db:
                self.send_json_response(404, {'error': 'Upload not found'})
                return

            lat = body.get('latitude')
            lng = body.get('longitude')

            if lat is None or lng is None:
                self.send_json_response(400, {'error': 'latitude and longitude required'})
                return

            uploads_db[upload_id]['gps_location'] = {
                'latitude': float(lat),
                'longitude': float(lng),
                'source': 'manual'
            }
            uploads_db[upload_id]['status'] = 'GPS_SUBMITTED'
            uploads_db[upload_id]['updated_at'] = datetime.utcnow().isoformat()

            # Continue processing
            threading.Thread(target=continue_after_gps, args=(upload_id,), daemon=True).start()

            self.send_json_response(200, {
                'message': 'GPS coordinates submitted',
                'upload_id': upload_id,
                'gps_location': {'latitude': lat, 'longitude': lng}
            })
            return

        self.send_json_response(404, {'error': 'Not found'})

    def log_message(self, format, *args):
        print(f"[API] {args[0]}")


def simulate_processing(upload_id):
    """Simulate the Step Functions pipeline"""
    import time

    stages = [
        ('EXTRACTING_FRAMES', 2),
        ('DETECTING_POTHOLES', 3),
        ('GENERATING_COMPLAINT', 2),
        ('COMPLETED', 0),
    ]

    # 30% chance of needing GPS input
    import random
    needs_gps = random.random() < 0.3

    for stage, delay in stages:
        time.sleep(delay)

        if upload_id not in uploads_db:
            return

        # Simulate GPS not found
        if stage == 'DETECTING_POTHOLES' and needs_gps:
            uploads_db[upload_id]['status'] = 'PENDING_GPS'
            uploads_db[upload_id]['updated_at'] = datetime.utcnow().isoformat()
            uploads_db[upload_id]['frame_count'] = 10
            uploads_db[upload_id]['detection_count'] = 3
            uploads_db[upload_id]['max_severity'] = 'STAGE_2_MODERATE'
            uploads_db[upload_id]['detections'] = generate_mock_detections()
            return

        uploads_db[upload_id]['status'] = stage
        uploads_db[upload_id]['updated_at'] = datetime.utcnow().isoformat()

        if stage == 'EXTRACTING_FRAMES':
            uploads_db[upload_id]['frame_count'] = 10
            uploads_db[upload_id]['gps_location'] = {
                'latitude': 28.6139 + random.uniform(-0.01, 0.01),
                'longitude': 77.2090 + random.uniform(-0.01, 0.01),
                'source': 'exif'
            }

        if stage == 'DETECTING_POTHOLES':
            uploads_db[upload_id]['detection_count'] = random.randint(1, 5)
            uploads_db[upload_id]['max_severity'] = random.choice([
                'STAGE_1_MINOR', 'STAGE_2_MODERATE', 'STAGE_3_SEVERE'
            ])
            uploads_db[upload_id]['detections'] = generate_mock_detections()

        if stage == 'GENERATING_COMPLAINT':
            complaint_id = str(uuid.uuid4())
            ref_num = f"PH-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

            complaints_db[complaint_id] = {
                'complaint_id': complaint_id,
                'reference_number': ref_num,
                'status': 'DISPATCHED',
                'authority_type': random.choice(['PWD', 'Municipal', 'NHAI']),
                'authority_email': 'pwd-complaints@example.gov.in',
                'created_at': datetime.utcnow().isoformat()
            }
            uploads_db[upload_id]['complaint_id'] = complaint_id


def continue_after_gps(upload_id):
    """Continue processing after GPS is submitted"""
    import time
    import random

    time.sleep(2)
    if upload_id not in uploads_db:
        return

    uploads_db[upload_id]['status'] = 'GENERATING_COMPLAINT'
    uploads_db[upload_id]['updated_at'] = datetime.utcnow().isoformat()

    time.sleep(2)

    complaint_id = str(uuid.uuid4())
    ref_num = f"PH-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    complaints_db[complaint_id] = {
        'complaint_id': complaint_id,
        'reference_number': ref_num,
        'status': 'DISPATCHED',
        'authority_type': random.choice(['PWD', 'Municipal', 'NHAI']),
        'authority_email': 'pwd-complaints@example.gov.in',
        'created_at': datetime.utcnow().isoformat()
    }
    uploads_db[upload_id]['complaint_id'] = complaint_id
    uploads_db[upload_id]['status'] = 'COMPLETED'
    uploads_db[upload_id]['updated_at'] = datetime.utcnow().isoformat()


def generate_mock_detections():
    """Generate mock detection data"""
    import random
    detections = []
    for i in range(random.randint(1, 5)):
        detections.append({
            'detection_id': str(uuid.uuid4()),
            'frame_number': random.randint(0, 9),
            'confidence': round(random.uniform(0.6, 0.95), 2),
            'severity_score': round(random.uniform(0.3, 0.9), 2),
            'severity_level': random.choice([
                'STAGE_1_MINOR', 'STAGE_2_MODERATE', 'STAGE_3_SEVERE'
            ]),
            'bbox': [
                random.randint(100, 300),
                random.randint(200, 400),
                random.randint(50, 150),
                random.randint(30, 80)
            ]
        })
    return detections


def run_server():
    with socketserver.TCPServer(("", PORT), CORSRequestHandler) as httpd:
        print(f"\n{'='*50}")
        print(f"  Pothole Detection API - Local Development Server")
        print(f"{'='*50}")
        print(f"  Running at: http://localhost:{PORT}")
        print(f"  Press Ctrl+C to stop")
        print(f"{'='*50}\n")
        httpd.serve_forever()


if __name__ == '__main__':
    run_server()
