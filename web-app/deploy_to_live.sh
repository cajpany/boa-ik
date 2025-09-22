#!/bin/bash

# 🚀 Deploy Live Budget System to Existing Infrastructure
# This script deploys the Budget API to your GKE cluster

set -e

echo "🚀 Deploying Live Budget System to http://34.63.229.205/insights/budgets"
echo "============================================================================"

# Configuration
PROJECT_ID=${PROJECT_ID:-$(gcloud config get-value project)}
CLUSTER_NAME=${CLUSTER_NAME:-"gke-hackathon-cluster"}
REGION=${REGION:-"us-central1"}

# Build and push Docker image
echo "📦 Building Budget API Docker image..."
docker build -f budget-api.Dockerfile -t gcr.io/$PROJECT_ID/budget-api:latest .

echo "🚀 Pushing to Google Container Registry..."
docker push gcr.io/$PROJECT_ID/budget-api:latest

# Create ConfigMap with synthetic transaction data
echo "📊 Creating synthetic transaction data ConfigMap..."
kubectl create configmap synthetic-transaction-data \
    --from-file=enhanced_transaction_data_20250921_121014.json \
    --dry-run=client -o yaml | kubectl apply -f -

# Update the deployment YAML with correct project ID
echo "⚙️  Updating deployment configuration..."
sed "s/PROJECT_ID/$PROJECT_ID/g" k8s/budget-api-deployment.yaml > /tmp/budget-api-deployment.yaml

# Deploy to Kubernetes
echo "🌟 Deploying to GKE cluster..."
kubectl apply -f /tmp/budget-api-deployment.yaml

# Wait for deployment to be ready
echo "⏳ Waiting for deployment to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment/budget-api

# Get service information
echo "📋 Deployment Status:"
kubectl get pods -l app=budget-api
kubectl get svc budget-api-service

# Port forward for testing (optional)
echo "🔌 Setting up port forwarding for testing..."
kubectl port-forward svc/budget-api-service 8001:8001 &
PORT_FORWARD_PID=$!

# Test the API
echo "🧪 Testing Budget API..."
sleep 5
curl -f http://localhost:8001/api/budget/health || echo "❌ API health check failed"

# Kill port forward
kill $PORT_FORWARD_PID 2>/dev/null || true

echo ""
echo "✅ Budget API deployed successfully!"
echo ""
echo "🎯 Next Steps:"
echo "1. Update your existing web app to include the Budget API endpoints"
echo "2. Replace the static budget page content with our dynamic components"
echo "3. Add the budget_integration.js to your frontend assets"
echo ""
echo "🔗 Integration Files Ready:"
echo "  - Backend: budget_api.py (contains all API endpoints)"
echo "  - Frontend: budget_integration.js (Alpine.js components)"
echo "  - Kubernetes: Deployed as budget-api service"
echo ""
echo "🌟 Visit http://34.63.229.205/insights/budgets after integration!"

# Optional: Show integration commands
echo ""
echo "🛠️  Quick Integration Commands:"
echo ""
echo "# Copy API endpoints to your existing FastAPI app:"
echo "cat budget_api.py"
echo ""
echo "# Add JavaScript to your budget page:"
echo "cp budget_integration.js /path/to/your/static/js/"
echo ""
echo "# Update your budget page template to use x-data='budgetApp()'"