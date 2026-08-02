# SENTINEL_KUBE - Environment Setup Script
# ========================================
# This script automates cluster creation, image building, and deployment.

$CLUSTER_NAME = 'sentinel-kube'
$IMAGE_NAME = 'chaos-api:latest'

Write-Host '[*] Checking if Docker is running...' -ForegroundColor Cyan
docker info > $null
if ($LASTEXITCODE -ne 0) {
    Write-Error 'Docker is not running. Please start Docker Desktop and try again.'
    exit 1
}

# 1. Create Kind Cluster
Write-Host "Check for Kind cluster '$CLUSTER_NAME'..." -ForegroundColor Cyan
$clusters = kind get clusters
if ($clusters -contains $CLUSTER_NAME) {
    Write-Host "Kind cluster '$CLUSTER_NAME' already exists. Skipping creation." -ForegroundColor Yellow
} else {
    Write-Host "Creating Kind cluster '$CLUSTER_NAME'..." -ForegroundColor Green
    kind create cluster --name $CLUSTER_NAME
    if ($LASTEXITCODE -ne 0) {
        Write-Error 'Failed to create Kind cluster.'
        exit 1
    }
}

# 2. Build the Chaos API image
Write-Host "Building Docker image '$IMAGE_NAME'..." -ForegroundColor Cyan
cd chaos-api
docker build -t $IMAGE_NAME .
if ($LASTEXITCODE -ne 0) {
    Write-Error 'Failed to build Docker image.'
    cd ..
    exit 1
}
cd ..

# 3. Load the image into Kind
Write-Host "Loading image '$IMAGE_NAME' into Kind cluster..." -ForegroundColor Cyan
kind load docker-image $IMAGE_NAME --name $CLUSTER_NAME
if ($LASTEXITCODE -ne 0) {
    Write-Error 'Failed to load image into Kind.'
    exit 1
}

# 4. Deploy Manifests
Write-Host 'Deploying Kubernetes manifests...' -ForegroundColor Cyan
kubectl apply -f chaos-api/k8s-manifests.yaml
if ($LASTEXITCODE -ne 0) {
    Write-Error 'Failed to apply Kubernetes manifests.'
    exit 1
}

# 5. Verify Pods
Write-Host 'Waiting for Pods to be ready...' -ForegroundColor Cyan
Start-Sleep -Seconds 5
kubectl get pods -n sentinel-kube -o wide
Write-Host ''
Write-Host 'Setup complete! You can test endpoint forward-routing by running:' -ForegroundColor Green
Write-Host 'kubectl port-forward svc/chaos-api-service 8000:8000 -n sentinel-kube' -ForegroundColor Yellow
Write-Host ''
