FROM public.ecr.aws/lambda/python:3.11

# Install system dependencies for Pillow and fonts
RUN yum install -y \
    libjpeg-turbo \
    zlib \
    freetype \
    && yum clean all

# Copy requirements and install Python dependencies
COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

# Copy application code
COPY handler.py ${LAMBDA_TASK_ROOT}/
COPY pdf_generator.py ${LAMBDA_TASK_ROOT}/
COPY geocoding.py ${LAMBDA_TASK_ROOT}/

# Copy templates directory
COPY templates/ ${LAMBDA_TASK_ROOT}/templates/

# Set the handler
CMD ["handler.lambda_handler"]
