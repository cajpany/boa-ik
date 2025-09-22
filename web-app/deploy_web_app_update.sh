#!/bin/bash

# Deploy Updated Web App with Budget Integration
# This script builds and deploys the updated web app with live budget features

set -e

PROJECT_ID="gke-hackathon-boa"
REGION="us-central1"
IMAGE_NAME="ai-banking-web-app"
TAG="v2-budget-integration"

echo "🚀 Starting deployment of updated AI Banking Web App..."
echo "   - Project: $PROJECT_ID"  
echo "   - Image: $IMAGE_NAME:$TAG"
echo "   - Features: Live Budget Integration"
echo ""

# Set Google Cloud project
gcloud config set project $PROJECT_ID

# Build Docker image for AMD64 platform (GKE compatibility)
echo "📦 Building Docker image..."
docker build --platform linux/amd64 -t gcr.io/$PROJECT_ID/$IMAGE_NAME:$TAG .

if [ $? -ne 0 ]; then
    echo "❌ Docker build failed!"
    exit 1
fi

echo "✅ Docker image built successfully"

# Push image to Google Container Registry
echo "⬆️  Pushing image to Google Container Registry..."
docker push gcr.io/$PROJECT_ID/$IMAGE_NAME:$TAG

if [ $? -ne 0 ]; then
    echo "❌ Docker push failed!"
    exit 1
fi

echo "✅ Image pushed to GCR"

# Update the deployment with the new image
echo "🔄 Updating Kubernetes deployment..."
kubectl set image deployment/ai-banking-web-app ai-banking-web-app=gcr.io/$PROJECT_ID/$IMAGE_NAME:$TAG

if [ $? -ne 0 ]; then
    echo "❌ Kubernetes deployment update failed!"
    exit 1
fi

# Wait for rollout to complete
echo "⏳ Waiting for deployment rollout..."
kubectl rollout status deployment/ai-banking-web-app --timeout=300s

if [ $? -ne 0 ]; then
    echo "❌ Deployment rollout failed!"
    exit 1
fi

echo "✅ Deployment rollout completed"

# Get service status
echo ""
echo "📊 Deployment Status:"
kubectl get deployment ai-banking-web-app
echo ""

echo "🔗 Service Endpoints:" 
kubectl get services | grep -E "(ai-banking|web)"
echo ""

echo "📱 Application URLs:"
EXTERNAL_IP=$(kubectl get service ai-banking-web-app-service -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "Loading...")
echo "   - Main App: http://$EXTERNAL_IP"
echo "   - Budget Page: http://$EXTERNAL_IP/insights/budgets"
echo "   - API Health: http://$EXTERNAL_IP/api/budget/health"
echo ""

echo "✅ Web App deployment complete!"
echo ""
echo "🧪 Next Steps:"
echo "   1. Visit http://$EXTERNAL_IP/insights/budgets to test live budget features"
echo "   2. Verify Budget API integration with http://$EXTERNAL_IP/api/budget/health"  
echo "   3. Check browser console for budget data loading"
echo ""

echo "🔍 To verify Budget API connectivity:"
echo "   kubectl port-forward service/budget-api-service 8001:8001"
echo "   curl http://localhost:8001/api/budget/health"
echo ""

echo "📱 The live budget page should now show:"
echo "   ✓ Real transaction data from synthetic dataset"
echo "   ✓ Dynamic budget categories and spending"
echo "   ✓ AI-powered recommendations"
echo "   ✓ Live refresh functionality"