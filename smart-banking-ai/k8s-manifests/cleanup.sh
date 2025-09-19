#!/bin/bash

# Cleanup AI services from GKE cluster
# Usage: ./cleanup.sh

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}🧹 Cleaning up AI Services from GKE${NC}"

# Remove ingress
echo -e "${YELLOW}🌐 Removing Ingress...${NC}"
kubectl delete ingress ai-services-ingress --ignore-not-found=true

# Remove services
echo -e "${YELLOW}🔌 Removing Services...${NC}"
kubectl delete service mcp-server --ignore-not-found=true
kubectl delete service transaction-agent --ignore-not-found=true

# Remove deployments
echo -e "${YELLOW}🚀 Removing Deployments...${NC}"
kubectl delete deployment mcp-server --ignore-not-found=true
kubectl delete deployment transaction-agent --ignore-not-found=true

# Remove configmap and secrets
echo -e "${YELLOW}📝 Removing ConfigMap and Secrets...${NC}"
kubectl delete configmap ai-config --ignore-not-found=true
kubectl delete secret ai-secrets --ignore-not-found=true

# Wait for pods to be terminated
echo -e "${YELLOW}⏳ Waiting for pods to be terminated...${NC}"
kubectl wait --for=delete pod -l component=ai-gateway --timeout=120s || true
kubectl wait --for=delete pod -l component=ai-intelligence --timeout=120s || true

echo -e "${GREEN}✅ Cleanup completed successfully!${NC}"
echo ""
echo -e "${GREEN}📊 Remaining AI resources:${NC}"
kubectl get all -l component=ai-gateway || echo "No AI gateway resources found"
kubectl get all -l component=ai-intelligence || echo "No AI intelligence resources found"
echo ""
echo -e "${GREEN}🎉 AI services have been removed from GKE!${NC}"