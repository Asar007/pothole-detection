# Pothole Detection System - Makefile
# Usage: make <target>

.PHONY: help build deploy test clean

ENVIRONMENT ?= dev
STACK_NAME = pothole-detection-$(ENVIRONMENT)
AWS_REGION ?= ap-south-1
ACCOUNT_ID := $(shell aws sts get-caller-identity --query Account --output text)

help:
	@echo "Pothole Detection System - Build & Deploy"
	@echo ""
	@echo "Usage: make <target> [ENVIRONMENT=dev|staging|prod]"
	@echo ""
	@echo "Targets:"
	@echo "  build           Build all Lambda containers and packages"
	@echo "  build-frames    Build frame-extractor container"
	@echo "  build-detector  Build pothole-detector container"
	@echo "  build-zip       Build zip-based Lambda packages"
	@echo "  push-ecr        Push containers to ECR"
	@echo "  deploy          Deploy SAM stack"
	@echo "  deploy-all      Build and deploy everything"
	@echo "  test            Run tests"
	@echo "  clean           Clean build artifacts"
	@echo ""
	@echo "Current settings:"
	@echo "  ENVIRONMENT: $(ENVIRONMENT)"
	@echo "  STACK_NAME:  $(STACK_NAME)"
	@echo "  AWS_REGION:  $(AWS_REGION)"

# Build all containers
build: build-frames build-detector build-zip
	@echo "Build complete!"

# Build frame-extractor container
build-frames:
	@echo "Building frame-extractor container..."
	cd frame-extractor && docker build -t pothole-frame-extractor-$(ENVIRONMENT) .

# Build pothole-detector container
build-detector:
	@echo "Building pothole-detector container..."
	cd pothole-detector && docker build -t pothole-detector-$(ENVIRONMENT) .

# Build zip-based Lambdas
build-zip:
	@echo "Building zip packages..."
	@mkdir -p .build
	cd complaint-generator && pip install -r requirements.txt -t ../.build/complaint-generator/
	cp -r complaint-generator/* .build/complaint-generator/
	cp -r shared .build/complaint-generator/
	cd webhook-dispatcher && pip install -r requirements.txt -t ../.build/webhook-dispatcher/
	cp -r webhook-dispatcher/* .build/webhook-dispatcher/
	cp -r shared .build/webhook-dispatcher/

# Login to ECR
ecr-login:
	aws ecr get-login-password --region $(AWS_REGION) | docker login --username AWS --password-stdin $(ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com

# Create ECR repositories (run once)
create-ecr:
	aws ecr create-repository --repository-name pothole-frame-extractor-$(ENVIRONMENT) --region $(AWS_REGION) || true
	aws ecr create-repository --repository-name pothole-detector-$(ENVIRONMENT) --region $(AWS_REGION) || true

# Push containers to ECR
push-ecr: ecr-login
	@echo "Pushing frame-extractor to ECR..."
	docker tag pothole-frame-extractor-$(ENVIRONMENT):latest $(ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/pothole-frame-extractor-$(ENVIRONMENT):latest
	docker push $(ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/pothole-frame-extractor-$(ENVIRONMENT):latest
	@echo "Pushing pothole-detector to ECR..."
	docker tag pothole-detector-$(ENVIRONMENT):latest $(ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/pothole-detector-$(ENVIRONMENT):latest
	docker push $(ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/pothole-detector-$(ENVIRONMENT):latest

# Deploy SAM stack
deploy:
	@echo "Deploying SAM stack..."
	cd infrastructure && sam deploy \
		--stack-name $(STACK_NAME) \
		--region $(AWS_REGION) \
		--capabilities CAPABILITY_NAMED_IAM \
		--parameter-overrides Environment=$(ENVIRONMENT) \
		--no-confirm-changeset

# Full build and deploy
deploy-all: build push-ecr deploy
	@echo "Deployment complete!"

# Validate SAM template
validate:
	cd infrastructure && sam validate --lint

# Run tests
test:
	@echo "Running tests..."
	python -m pytest tests/ -v

# Test single Lambda locally
test-local-frames:
	cd frame-extractor && sam local invoke FrameExtractorFunction --event ../tests/events/frame-extractor-event.json

test-local-detector:
	cd pothole-detector && sam local invoke PotholeDetectorFunction --event ../tests/events/detector-event.json

# Clean build artifacts
clean:
	rm -rf .build
	rm -rf .aws-sam
	rm -rf **/__pycache__
	rm -rf **/*.pyc

# Upload test model to S3
upload-model:
	@echo "Uploading YOLO model to S3..."
	aws s3 cp models/yolov8_pothole.onnx s3://pothole-detection-$(ENVIRONMENT)-$(ACCOUNT_ID)/models/yolov8_pothole.onnx

# View logs
logs-frames:
	aws logs tail /aws/lambda/pothole-frame-extractor-$(ENVIRONMENT) --follow

logs-detector:
	aws logs tail /aws/lambda/pothole-detector-$(ENVIRONMENT) --follow

logs-complaint:
	aws logs tail /aws/lambda/pothole-complaint-generator-$(ENVIRONMENT) --follow

logs-webhook:
	aws logs tail /aws/lambda/pothole-webhook-dispatcher-$(ENVIRONMENT) --follow

logs-stepfunctions:
	aws logs tail /aws/states/pothole-pipeline-$(ENVIRONMENT) --follow
