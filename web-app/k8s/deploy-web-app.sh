#!/bin/bash

# Deploy AI Banking Web App to GKE cluster
# Usage: ./deploy-web-app.sh [PROJECT_ID] [SECRET_KEY]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default values
PROJECT_ID=${1:-"gke-hackathon-boa"}
SECRET_KEY=${2:-"production-secret-key-$(date +%s)"}
REGION="us-central1"
CLUSTER_NAME="gke-hackathon-cluster"

echo -e "${GREEN}🚀 Deploying AI Banking Web App to GKE${NC}"
echo "Project ID: ${PROJECT_ID}"
echo "Region: ${REGION}"
echo "Cluster: ${CLUSTER_NAME}"
echo ""

# Check if kubectl is configured for the correct cluster
echo -e "${YELLOW}📋 Checking cluster connection...${NC}"
if ! kubectl cluster-info | grep -q "gke-hackathon-cluster"; then
    echo -e "${YELLOW}🔧 Connecting to GKE cluster...${NC}"
    gcloud container clusters get-credentials ${CLUSTER_NAME} --region=${REGION} --project=${PROJECT_ID}
fi

# Verify cluster is accessible
if ! kubectl get nodes > /dev/null 2>&1; then
    echo -e "${RED}❌ Unable to connect to cluster. Check your GKE setup.${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Connected to GKE cluster${NC}"

# Step 1: Build and push Docker image
echo -e "${YELLOW}🏗️  Building and pushing Docker image...${NC}"
cd ..  # Go back to web-app root directory

# Build the image
docker build -t us-central1-docker.pkg.dev/${PROJECT_ID}/gke-hackathon-repo/ai-banking-web-app:latest .

# Push the image
echo -e "${YELLOW}📤 Pushing image to Artifact Registry...${NC}"
docker push us-central1-docker.pkg.dev/${PROJECT_ID}/gke-hackathon-repo/ai-banking-web-app:latest

cd k8s  # Return to k8s directory

# Step 2: Update deployment manifest with project ID
echo -e "${YELLOW}🛠️  Preparing deployment manifests...${NC}"
sed "s/PROJECT_ID/${PROJECT_ID}/g" web-app-deployment.yaml > web-app-deployment-updated.yaml

# Step 3: Create ConfigMap
echo -e "${YELLOW}📝 Creating ConfigMap...${NC}"
kubectl apply -f web-app-configmap.yaml

# Step 4: Create Secrets
echo -e "${YELLOW}🔐 Creating Secrets...${NC}"
ENCODED_SECRET_KEY=$(echo -n "${SECRET_KEY}" | base64)
ENCODED_DATABASE_URL=$(echo -n "sqlite:///./banking_app.db" | base64)

cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Secret
metadata:
  name: web-app-secrets
  namespace: default
  labels:
    app: ai-banking-web-app
    component: configuration
type: Opaque
data:
  secret-key: ${ENCODED_SECRET_KEY}
  database-url: ${ENCODED_DATABASE_URL}
EOF

# Step 5: Deploy Web App
echo -e "${YELLOW}🚀 Deploying Web Application...${NC}"
kubectl apply -f web-app-deployment-updated.yaml
kubectl apply -f web-app-service.yaml

# Step 6: Deploy LoadBalancer
echo -e "${YELLOW}🌐 Deploying LoadBalancer...${NC}"
kubectl apply -f web-app-loadbalancer.yaml

# Step 7: Wait for deployment
echo -e "${YELLOW}⏳ Waiting for deployment to be ready...${NC}"
kubectl wait --for=condition=available --timeout=300s deployment/ai-banking-web-app

# Step 8: Get service information
echo -e "${GREEN}✅ Deployment completed successfully!${NC}"
echo ""
echo -e "${GREEN}📊 Service Status:${NC}"
kubectl get pods -l app=ai-banking-web-app -o wide
echo ""
echo -e "${GREEN}🌐 Services:${NC}"
kubectl get services | grep ai-banking-web-app
echo ""

# Get LoadBalancer information
echo -e "${GREEN}🔗 External Access:${NC}"
LB_IP=$(kubectl get service ai-banking-web-app-lb -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
if [ -z "$LB_IP" ]; then
    echo "⏳ LoadBalancer IP is being provisioned. Check with: kubectl get service ai-banking-web-app-lb"
else
    echo "🌐 AI Banking Web App: http://${LB_IP}"
    echo "📱 Live Demo URL: http://${LB_IP}"
fi

# Cleanup temporary files
rm -f web-app-deployment-updated.yaml

echo ""
echo -e "${GREEN}🎉 AI Banking Web App is now running on GKE!${NC}"
echo ""
echo -e "${YELLOW}Next steps:${NC}"
echo "1. Verify web app: kubectl get pods -l app=ai-banking-web-app"
echo "2. Check logs: kubectl logs -l app=ai-banking-web-app"
echo "3. Test the web app once LoadBalancer IP is available"
echo "4. Access the live demo at the LoadBalancer IP"