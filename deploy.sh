#!/bin/bash

set -e

PROJECT_ID=${PROJECT_ID:-"your-project-id"}
SERVICE_NAME="python-executor"
REGION=${REGION:-"us-central1"}
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

echo "Deploying Python Executor to Google Cloud Run"
echo "============================================="
echo "Project ID: ${PROJECT_ID}"
echo "Service Name: ${SERVICE_NAME}"
echo "Region: ${REGION}"
echo ""

if [ "${PROJECT_ID}" == "your-project-id" ]; then
    echo "Error: Please set PROJECT_ID environment variable"
    echo "Example: export PROJECT_ID='my-gcp-project'"
    exit 1
fi

echo "Setting GCP project..."
gcloud config set project ${PROJECT_ID}

echo "Enabling required APIs..."
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com

echo "Building and pushing Docker image..."
gcloud builds submit --tag ${IMAGE_NAME} .

echo "Deploying to Cloud Run..."
gcloud run deploy ${SERVICE_NAME} \
    --image ${IMAGE_NAME} \
    --platform managed \
    --region ${REGION} \
    --allow-unauthenticated \
    --memory 1Gi \
    --cpu 1 \
    --timeout 30 \
    --max-instances 100 \
    --port 8080

echo ""
echo "Deployment complete!"
echo "==================="
SERVICE_URL=$(gcloud run services describe ${SERVICE_NAME} \
    --platform managed \
    --region ${REGION} \
    --format 'value(status.url)')

echo "Service URL: ${SERVICE_URL}"
echo ""
echo "Test your deployment with:"
echo "curl -X POST ${SERVICE_URL}/execute \\"
echo "  -H 'Content-Type: application/json' \\"
echo "  -d '{\"script\": \"def main():\\n    return {\\\"message\\\": \\\"Hello from Cloud Run!\\\"}\"}'\"