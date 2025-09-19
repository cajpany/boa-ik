# Kubernetes Manifests for AI Services

This directory contains Kubernetes manifests to deploy the Bank of Anthos Transaction Intelligence Agent AI services to Google Kubernetes Engine (GKE).

## Prerequisites

1. **GKE Cluster**: You need a running GKE cluster with the Bank of Anthos application deployed
2. **kubectl**: Configured to connect to your GKE cluster
3. **Docker Images**: AI service images built and pushed to Artifact Registry
4. **Gemini API Key**: Google Gemini API key for AI functionality

## Architecture

The deployment includes:

- **MCP Server**: Model Context Protocol gateway for Bank of Anthos API integration
- **Transaction Intelligence Agent**: AI-powered transaction analysis and insights
- **Supporting Resources**: ConfigMaps, Secrets, Services, and Ingress

## Quick Start

### 1. Prepare Environment

```bash
# Set environment variables
export PROJECT_ID="your-gcp-project-id"
export GEMINI_API_KEY="your-gemini-api-key"
export REGION="us-central1"
```

### 2. Build and Push Docker Images

First, ensure your Docker images are built and pushed to Artifact Registry:

```bash
# From the project root
cd smart-banking-ai/mcp-server
docker build -t us-central1-docker.pkg.dev/${PROJECT_ID}/boa-hackathon/mcp-server:latest .
docker push us-central1-docker.pkg.dev/${PROJECT_ID}/boa-hackathon/mcp-server:latest

cd ../transaction-agent
docker build -t us-central1-docker.pkg.dev/${PROJECT_ID}/boa-hackathon/transaction-agent:latest .
docker push us-central1-docker.pkg.dev/${PROJECT_ID}/boa-hackathon/transaction-agent:latest
```

### 3. Deploy to GKE

Use the automated deployment script:

```bash
cd smart-banking-ai/k8s-manifests
./deploy.sh ${PROJECT_ID} ${GEMINI_API_KEY}
```

### 4. Verify Deployment

```bash
# Check pod status
kubectl get pods -l component=ai-gateway
kubectl get pods -l component=ai-intelligence

# Check services
kubectl get services | grep -E "(mcp-server|transaction-agent)"

# Check ingress (may take a few minutes to get IP)
kubectl get ingress ai-services-ingress
```

## Manual Deployment

If you prefer to deploy manually:

### 1. Create Configuration

```bash
# Update ConfigMap with your project ID
sed "s/PROJECT_ID_PLACEHOLDER/${PROJECT_ID}/g" ai-config.yaml | kubectl apply -f -

# Create secrets
ENCODED_GEMINI_KEY=$(echo -n "${GEMINI_API_KEY}" | base64)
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
```

### 2. Deploy Services

```bash
# Update deployment files with project ID
sed "s/PROJECT_ID/${PROJECT_ID}/g" mcp-server-deployment.yaml | kubectl apply -f -
sed "s/PROJECT_ID/${PROJECT_ID}/g" transaction-agent-deployment.yaml | kubectl apply -f -

# Deploy services
kubectl apply -f mcp-server-service.yaml
kubectl apply -f transaction-agent-service.yaml

# Deploy ingress
kubectl apply -f ai-services-ingress.yaml
```

## File Structure

```
k8s-manifests/
├── README.md                           # This file
├── deploy.sh                          # Automated deployment script
├── cleanup.sh                         # Cleanup script
├── ai-config.yaml                     # ConfigMap for configuration
├── ai-secrets-template.yaml           # Secret template (for reference)
├── mcp-server-deployment.yaml         # MCP Server deployment
├── mcp-server-service.yaml           # MCP Server service
├── transaction-agent-deployment.yaml  # Transaction Agent deployment
├── transaction-agent-service.yaml    # Transaction Agent service
└── ai-services-ingress.yaml          # Ingress for external access
```

## Service Configuration

### MCP Server
- **Port**: 8080
- **Replicas**: 2
- **Resources**: 256Mi-512Mi memory, 200m-500m CPU
- **Health Checks**: `/health` endpoint
- **Environment**: Connects to all Bank of Anthos services

### Transaction Intelligence Agent
- **Port**: 8080  
- **Replicas**: 2
- **Resources**: 512Mi-1Gi memory, 300m-800m CPU
- **Health Checks**: `/health` endpoint
- **Dependencies**: MCP Server, Gemini AI API

### External Access

The services are exposed via Ingress:
- **MCP Server**: `http://<INGRESS_IP>/mcp`
- **Transaction Agent**: `http://<INGRESS_IP>/agent`

## Environment Variables

### ConfigMap (ai-config)
- `project-id`: GCP project ID
- `region`: GCP region (us-central1)
- `environment`: deployment environment (production)
- Service URLs for Bank of Anthos integration

### Secrets (ai-secrets)
- `gemini-api-key`: Base64 encoded Gemini API key
- Optional database connection strings

## Monitoring and Debugging

### Check Pod Status
```bash
# Get pod status
kubectl get pods -l component=ai-gateway
kubectl get pods -l component=ai-intelligence

# Describe problematic pods
kubectl describe pod <pod-name>
```

### View Logs
```bash
# MCP Server logs
kubectl logs -l app=mcp-server -f

# Transaction Agent logs  
kubectl logs -l app=transaction-agent -f

# Previous container logs (if crashed)
kubectl logs -l app=mcp-server --previous
```

### Debug Network Issues
```bash
# Check services
kubectl get services
kubectl describe service mcp-server

# Check ingress
kubectl get ingress ai-services-ingress
kubectl describe ingress ai-services-ingress

# Port forward for local testing
kubectl port-forward service/mcp-server 8080:8080
```

### Resource Usage
```bash
# Check resource usage
kubectl top pods -l component=ai-gateway
kubectl top pods -l component=ai-intelligence

# Check cluster events
kubectl get events --sort-by=.metadata.creationTimestamp
```

## Testing

### Health Checks
```bash
# Port forward and test health endpoints
kubectl port-forward service/mcp-server 8080:8080 &
curl http://localhost:8080/health

kubectl port-forward service/transaction-agent 8081:8080 &
curl http://localhost:8081/health
```

### API Testing
```bash
# Test MCP Server endpoints
curl http://localhost:8080/mcp/list_resources
curl -X POST http://localhost:8080/mcp/call_tool \
  -H "Content-Type: application/json" \
  -d '{"name": "get_user_transactions", "arguments": {"user_id": "testuser"}}'

# Test Transaction Agent
curl -X POST http://localhost:8081/analyze \
  -H "Content-Type: application/json" \
  -d '{"user_id": "testuser", "analysis_type": "spending_patterns"}'
```

## Cleanup

Remove all AI services:

```bash
./cleanup.sh
```

Or manually:

```bash
kubectl delete ingress ai-services-ingress
kubectl delete service mcp-server transaction-agent  
kubectl delete deployment mcp-server transaction-agent
kubectl delete configmap ai-config
kubectl delete secret ai-secrets
```

## Security Considerations

1. **Secrets**: Gemini API keys are stored as Kubernetes secrets
2. **Network**: Services use ClusterIP (internal) with Ingress for external access
3. **RBAC**: Default service account (consider creating dedicated service accounts)
4. **Container Security**: Non-root user, read-only filesystem, no privilege escalation

## Scaling

### Horizontal Scaling
```bash
# Scale MCP Server
kubectl scale deployment mcp-server --replicas=3

# Scale Transaction Agent  
kubectl scale deployment transaction-agent --replicas=3
```

### Vertical Scaling
Update resource limits in deployment manifests and reapply.

## Troubleshooting

### Common Issues

1. **ImagePullBackOff**: Ensure images are pushed to Artifact Registry and accessible
2. **CrashLoopBackOff**: Check logs for startup errors, verify secrets and config
3. **Pending Pods**: Check resource quotas and node availability
4. **Service Unreachable**: Verify service selectors and pod labels match
5. **Ingress IP Not Assigned**: Wait 5-10 minutes or check ingress controller

### Recovery Commands
```bash
# Restart deployments
kubectl rollout restart deployment/mcp-server
kubectl rollout restart deployment/transaction-agent

# Check rollout status
kubectl rollout status deployment/mcp-server
kubectl rollout status deployment/transaction-agent
```

## Performance Tuning

### Resource Optimization
- Monitor actual resource usage with `kubectl top`
- Adjust CPU/memory requests and limits based on usage
- Use Horizontal Pod Autoscaler for automatic scaling

### Network Optimization  
- Consider using headless services for internal communication
- Implement connection pooling in applications
- Use persistent connections where possible