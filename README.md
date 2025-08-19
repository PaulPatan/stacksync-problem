# Python Script Execution API

Flask API service that executes Python scripts and returns their results. Deployed on Google Cloud Run.

## Live API

**Service URL**: `https://python-executor-421012365308.us-central1.run.app`

### Test the API

```bash
# Simple test
curl -X POST https://python-executor-421012365308.us-central1.run.app/execute \
  -H "Content-Type: application/json" \
  -d '{"script": "def main():\n    return {\"message\": \"Hello!\", \"value\": 42}"}'

# With numpy/pandas
curl -X POST https://python-executor-421012365308.us-central1.run.app/execute \
  -H "Content-Type: application/json" \
  -d '{"script": "import numpy as np\ndef main():\n    return {\"mean\": float(np.mean([1,2,3]))}"}'
```

## API Format

**Request:**
```json
{
  "script": "def main():\n    return {\"result\": 123}"
}
```

**Response:**
```json
{
  "result": {"result": 123},
  "stdout": ""
}
```

## Local Development

```bash
# Build and run locally
docker build -f Dockerfile.simple -t python-executor .
docker run -p 8080:8080 python-executor

# Test locally
curl -X POST http://localhost:8080/execute \
  -H "Content-Type: application/json" \
  -d '{"script": "def main():\n    return {\"test\": \"local\"}"}'
```

## Deploy to Google Cloud Run

```bash
# Set project
export PROJECT_ID="your-project-id"

# Build and push
gcloud builds submit --config cloudbuild-cloudrun.yaml .

# Deploy
gcloud run deploy python-executor \
  --image gcr.io/$PROJECT_ID/python-executor-cloudrun \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --port 8080
```

## Security Aspects

### Original Design (Local/GKE)
The code was designed with **nsjail** for comprehensive sandboxing:
- Process isolation via Linux namespaces
- Filesystem restrictions (read-only mounts)
- Network isolation
- Resource limits (CPU, memory, file size)

### Cloud Run Deployment
Cloud Run's infrastructure **doesn't support nested namespaces**, preventing nsjail from functioning. The deployment uses:
- Cloud Run's container isolation
- Non-root user execution (appuser)
- Resource limits via Cloud Run
- Google's infrastructure security

### Why nsjail fails on Cloud Run
Cloud Run containers already run in a sandboxed environment using gVisor. When nsjail tries to create new namespaces (`CLONE_NEWNS`, `CLONE_NEWPID`, etc.), it fails because:
1. Cloud Run doesn't allow privileged operations
2. Nested namespace creation is blocked
3. The container already runs in restricted namespaces
