# Pothole Detector Lambda Container
# Uses Roboflow Serverless API for inference

FROM public.ecr.aws/lambda/python:3.11

# Install system dependencies (Amazon Linux 2)
RUN yum install -y mesa-libGL && yum clean all

# Copy requirements and install Python dependencies
COPY pothole-detector/requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

# Copy shared modules
COPY shared/ ${LAMBDA_TASK_ROOT}/shared/

# Copy function code
COPY pothole-detector/handler.py ${LAMBDA_TASK_ROOT}/
COPY pothole-detector/detector.py ${LAMBDA_TASK_ROOT}/
COPY pothole-detector/severity.py ${LAMBDA_TASK_ROOT}/
COPY pothole-detector/roboflow_detector.py ${LAMBDA_TASK_ROOT}/
COPY pothole-detector/gemini_detector.py ${LAMBDA_TASK_ROOT}/

# Set the handler
CMD ["handler.lambda_handler"]
