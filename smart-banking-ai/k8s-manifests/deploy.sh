#!/bin/bash

# Deploy AI services to GKE cluster
# Usage: ./deploy.sh [PROJECT_ID] [GEMINI_API_KEY]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default values
PROJECT_ID=${1:-"your-project-id"}
GEMINI_API_KEY=${2:-""}
REGION="us-central1"
CLUSTER_NAME="gke-hackathon-cluster"

echo -e "${GREEN}🚀 Deploying AI Services to GKE${NC}"
echo "Project ID: ${PROJECT_ID}"
echo "Region: ${REGION}"
echo "Cluster: ${CLUSTER_NAME}"
echo ""

# Check if Gemini API key is provided
if [ -z "$GEMINI_API_KEY" ]; then
    echo -e "${RED}❌ GEMINI_API_KEY is required${NC}"
    echo "Usage: ./deploy.sh [PROJECT_ID] [GEMINI_API_KEY]"
    exit 1
fi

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

# Step 1: Update ConfigMap with actual project ID
echo -e "${YELLOW}📝 Creating ConfigMap...${NC}"
sed "s/PROJECT_ID_PLACEHOLDER/${PROJECT_ID}/g" ai-config.yaml | kubectl apply -f -

# Step 2: Create Secret with Gemini API Key
echo -e "${YELLOW}🔐 Creating Secrets...${NC}"
ENCODED_GEMINI_KEY=$(echo -n "$GEMINI_API_KEY" | base64)
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Secret
metadata:
  name: ai-secrets
  namespace: default
  labels:
    component: ai-configuration
type: Opaque
data:
  gemini-api-key: ${ENCODED_GEMINI_KEY}
EOF

# Step 3: Update deployment manifests with project ID
echo -e "${YELLOW}🛠️  Preparing deployment manifests...${NC}"
sed "s/PROJECT_ID/${PROJECT_ID}/g" mcp-server-deployment.yaml > mcp-server-deployment-updated.yaml
sed "s/PROJECT_ID/${PROJECT_ID}/g" transaction-agent-deployment.yaml > transaction-agent-deployment-updated.yaml

# Step 4: Deploy MCP Server
echo -e "${YELLOW}🚀 Deploying MCP Server...${NC}"
kubectl apply -f mcp-server-deployment-updated.yaml
kubectl apply -f mcp-server-service.yaml

# Step 5: Deploy Transaction Agent
echo -e "${YELLOW}🤖 Deploying Transaction Intelligence Agent...${NC}"
kubectl apply -f transaction-agent-deployment-updated.yaml
kubectl apply -f transaction-agent-service.yaml

# Step 6: Deploy Ingress
echo -e "${YELLOW}🌐 Deploying Ingress...${NC}"
kubectl apply -f ai-services-ingress.yaml

# Step 7: Wait for deployments
echo -e "${YELLOW}⏳ Waiting for deployments to be ready...${NC}"
kubectl wait --for=condition=available --timeout=300s deployment/mcp-server
kubectl wait --for=condition=available --timeout=300s deployment/transaction-agent

# Step 8: Get service information
echo -e "${GREEN}✅ Deployment completed successfully!${NC}"
echo ""
echo -e "${GREEN}📊 Service Status:${NC}"
kubectl get pods -l component=ai-gateway -o wide
kubectl get pods -l component=ai-intelligence -o wide
echo ""
echo -e "${GREEN}🌐 Service Endpoints:${NC}"
kubectl get services | grep -E "(mcp-server|transaction-agent)"
echo ""

# Get ingress information
echo -e "${GREEN}🔗 External Access:${NC}"
INGRESS_IP=$(kubectl get ingress ai-services-ingress -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
if [ -z "$INGRESS_IP" ]; then
    echo "⏳ Ingress IP is being provisioned. Check with: kubectl get ingress ai-services-ingress"
else
    echo "🌐 MCP Server: http://${INGRESS_IP}/mcp"
    echo "🤖 Transaction Agent: http://${INGRESS_IP}/agent"
fi

# Cleanup temporary files
rm -f mcp-server-deployment-updated.yaml transaction-agent-deployment-updated.yaml

echo ""
echo -e "${GREEN}🎉 AI services are now running on GKE!${NC}"
echo ""
echo -e "${YELLOW}Next steps:${NC}"
echo "1. Verify services: kubectl get pods"
echo "2. Check logs: kubectl logs -l app=mcp-server"
echo "3. Test endpoints once ingress IP is available"
echo "4. Port forward for testing: kubectl port-forward service/mcp-server 8080:8080"