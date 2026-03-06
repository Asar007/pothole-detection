# Frame Extractor Lambda Container
# Extracts frames from dashcam videos and GPS metadata

FROM public.ecr.aws/lambda/python:3.11

# Install system dependencies (Amazon Linux 2)
RUN yum install -y tar gzip xz perl make perl-ExtUtils-MakeMaker && yum clean all

# Install ExifTool from GitHub release (more reliable than exiftool.org)
RUN curl -L https://github.com/exiftool/exiftool/archive/refs/tags/12.76.tar.gz -o /tmp/exiftool.tar.gz && \
    cd /tmp && tar xzf exiftool.tar.gz && \
    cd exiftool-12.76 && \
    perl Makefile.PL && make install && \
    cd / && rm -rf /tmp/exiftool* /tmp/exiftool-*

# Install FFmpeg from static build
RUN curl -L https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz -o /tmp/ffmpeg.tar.xz && \
    cd /tmp && tar xf ffmpeg.tar.xz && \
    mv ffmpeg-*-amd64-static/ffmpeg /usr/local/bin/ && \
    mv ffmpeg-*-amd64-static/ffprobe /usr/local/bin/ && \
    rm -rf /tmp/ffmpeg* && \
    chmod +x /usr/local/bin/ffmpeg /usr/local/bin/ffprobe

# Copy requirements and install Python dependencies
COPY frame-extractor/requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

# Copy shared modules
COPY shared/ ${LAMBDA_TASK_ROOT}/shared/

# Copy function code
COPY frame-extractor/handler.py ${LAMBDA_TASK_ROOT}/
COPY frame-extractor/gps_extractor.py ${LAMBDA_TASK_ROOT}/

# Set the handler
CMD ["handler.lambda_handler"]
