# AI Banking Web App - GKE Deployment

This directory contains Kubernetes manifests and deployment scripts for deploying the AI Banking Web Application to Google Kubernetes Engine (GKE).

## 🎯 Overview

The AI Banking Web App is a production-ready FastAPI application that provides:
- Live AI-powered financial predictions using Google Gemini AI
- Real-time integration with Bank of Anthos transaction data
- Interactive dashboard with spending analysis and budget optimization
- WebSocket support for live updates
- Comprehensive security and session management

## 📁 Files

```
k8s/
├── README.md                        # This file
├── deploy-web-app.sh               # Automated deployment script
├── web-app-deployment.yaml         # Main application deployment
├── web-app-service.yaml           # ClusterIP service for internal communication
├── web-app-loadbalancer.yaml      # LoadBalancer service for external access
├── web-app-configmap.yaml         # Configuration settings
└── web-app-secrets-template.yaml  # Secrets template (for reference)
```

## 🚀 Quick Start

### Prerequisites

1. **GKE Cluster**: Running cluster with Bank of Anthos and AI services
2. **kubectl**: Configured to connect to your GKE cluster
3. **Docker & gcloud**: For building and pushing images
4. **Artifact Registry**: Repository for storing container images

### Automated Deployment

The easiest way to deploy is using the automated script:

```bash
# Navigate to the k8s directory
cd k8s/

# Run the deployment script
./deploy-web-app.sh [PROJECT_ID] [SECRET_KEY]

# Example:
./deploy-web-app.sh gke-hackathon-boa my-super-secret-key-2024
```

This script will:
1. Build and push the Docker image to Artifact Registry
2. Create ConfigMap and Secrets
3. Deploy the web application with 2 replicas
4. Create LoadBalancer service for external access
5. Wait for deployment to be ready
6. Display access information

## 🔧 Manual Deployment

### Step 1: Build and Push Docker Image

```bash
# From the web-app root directory
cd ..

# Build the image
docker build -t us-central1-docker.pkg.dev/YOUR_PROJECT_ID/gke-hackathon-repo/ai-banking-web-app:latest .

# Push to Artifact Registry
docker push us-central1-docker.pkg.dev/YOUR_PROJECT_ID/gke-hackathon-repo/ai-banking-web-app:latest

cd k8s
```

### Step 2: Create Configuration

```bash
# Create ConfigMap
kubectl apply -f web-app-configmap.yaml

# Create Secrets (update with your values)
SECRET_KEY="your-production-secret-key"
DATABASE_URL="sqlite:///./banking_app.db"

kubectl create secret generic web-app-secrets \
  --from-literal=secret-key="${SECRET_KEY}" \
  --from-literal=database-url="${DATABASE_URL}"
```

### Step 3: Deploy Application

```bash
# Update deployment with your project ID
sed "s/PROJECT_ID/your-project-id/g" web-app-deployment.yaml | kubectl apply -f -

# Deploy services
kubectl apply -f web-app-service.yaml
kubectl apply -f web-app-loadbalancer.yaml
```

### Step 4: Verify Deployment

```bash
# Check pod status
kubectl get pods -l app=ai-banking-web-app

# Check services
kubectl get services | grep ai-banking-web-app

# Get LoadBalancer IP
kubectl get service ai-banking-web-app-lb
```

## 🏗️ Architecture

### Application Configuration

- **Replicas**: 2 (for high availability)
- **Resources**: 256Mi-512Mi memory, 200m-500m CPU
- **Port**: 8000 (internal), 80 (LoadBalancer)
- **Health Checks**: `/health` endpoint with proper timeouts

### Environment Variables

The application uses these environment variables (set via ConfigMap/Secrets):

- `MCP_SERVER_URL`: MCP server endpoint (internal: `http://mcp-server:8080`)
- `AI_AGENT_URL`: AI agent endpoint (internal: `http://transaction-agent:8080`)
- `BANK_FRONTEND_URL`: Bank of Anthos frontend URL
- `SECRET_KEY`: Application secret key (from Secret)
- `DATABASE_URL`: Database connection string (from Secret)
- `ENVIRONMENT`: Set to "production"

### Network Architecture

```
Internet
    ↓
LoadBalancer (External IP)
    ↓
AI Banking Web App (2 replicas)
    ↓
ClusterIP Services (Internal)
    ↓
MCP Server ↔ Transaction Agent ↔ Bank of Anthos Services
```

### Security Features

- **Non-root user**: Application runs as user ID 1000
- **Read-only filesystem**: Enhanced security
- **No privilege escalation**: Restricted capabilities
- **Resource limits**: CPU and memory constraints
- **Network policies**: Internal cluster communication only

## 🔍 Monitoring & Debugging

### Check Application Status

```bash
# Pod status and details
kubectl get pods -l app=ai-banking-web-app -o wide
kubectl describe pod <pod-name>

# Service endpoints
kubectl get services
kubectl get endpoints ai-banking-web-app

# Resource usage
kubectl top pods -l app=ai-banking-web-app
```

### View Logs

```bash
# Application logs
kubectl logs -l app=ai-banking-web-app -f

# Previous container logs (if crashed)
kubectl logs -l app=ai-banking-web-app --previous

# Specific pod logs
kubectl logs <pod-name> -f
```

### Health Checks

```bash
# Port forward for local testing
kubectl port-forward service/ai-banking-web-app 8080:8000

# Test health endpoint
curl http://localhost:8080/health

# Test AI integration
curl -s http://localhost:8080/health | jq .dependencies
```

### Troubleshooting

#### Common Issues

1. **ImagePullBackOff**
   - Ensure image exists in Artifact Registry
   - Check registry permissions
   - Verify project ID in deployment

2. **CrashLoopBackOff**
   - Check logs: `kubectl logs <pod-name>`
   - Verify environment variables
   - Check resource limits

3. **Service Unreachable**
   - Verify service selectors match pod labels
   - Check service endpoints: `kubectl get endpoints`
   - Test internal connectivity

4. **LoadBalancer Pending**
   - Wait 5-10 minutes for IP provisioning
   - Check GCP quotas and limits
   - Verify cluster networking

#### Recovery Commands

```bash
# Restart deployment
kubectl rollout restart deployment/ai-banking-web-app

# Check rollout status
kubectl rollout status deployment/ai-banking-web-app

# Scale replicas
kubectl scale deployment/ai-banking-web-app --replicas=3

# Delete and redeploy
kubectl delete deployment ai-banking-web-app
kubectl apply -f web-app-deployment.yaml
```

## 🌐 Accessing the Application

### External Access

Once deployed, the application will be available via LoadBalancer:

```bash
# Get external IP
LB_IP=$(kubectl get service ai-banking-web-app-lb -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
echo "AI Banking Platform: http://${LB_IP}"
```

### Internal Access (from within cluster)

- **Service DNS**: `http://ai-banking-web-app:8000`
- **Cluster IP**: Check with `kubectl get service ai-banking-web-app`

## 📊 Integration with AI Services

The web app automatically connects to:

1. **MCP Server** (`http://mcp-server:8080`)
   - Bank of Anthos data gateway
   - Transaction history and user data

2. **Transaction Agent** (`http://transaction-agent:8080`)
   - AI-powered financial analysis
   - Google Gemini AI integration
   - Spending insights and predictions

3. **Bank of Anthos Frontend** (`http://34.44.90.53`)
   - Original banking interface
   - External link for users

## 🔄 Updates and Maintenance

### Application Updates

```bash
# Build new version
docker build -t us-central1-docker.pkg.dev/PROJECT_ID/gke-hackathon-repo/ai-banking-web-app:v1.1 .
docker push us-central1-docker.pkg.dev/PROJECT_ID/gke-hackathon-repo/ai-banking-web-app:v1.1

# Update deployment
kubectl set image deployment/ai-banking-web-app web-app=us-central1-docker.pkg.dev/PROJECT_ID/gke-hackathon-repo/ai-banking-web-app:v1.1
```

### Configuration Updates

```bash
# Update ConfigMap
kubectl apply -f web-app-configmap.yaml

# Restart pods to pick up changes
kubectl rollout restart deployment/ai-banking-web-app
```

### Scaling

```bash
# Scale up
kubectl scale deployment/ai-banking-web-app --replicas=4

# Scale down
kubectl scale deployment/ai-banking-web-app --replicas=1
```

## 🧹 Cleanup

To remove the web app deployment:

```bash
# Delete all web app resources
kubectl delete service ai-banking-web-app ai-banking-web-app-lb
kubectl delete deployment ai-banking-web-app
kubectl delete configmap web-app-config
kubectl delete secret web-app-secrets

# Or delete by label
kubectl delete all -l app=ai-banking-web-app
```

## 📈 Performance & Scaling

### Resource Requirements

- **Minimum**: 256Mi memory, 200m CPU per replica
- **Recommended**: 512Mi memory, 500m CPU per replica
- **Scaling**: 2-10 replicas based on traffic

### Performance Optimization

- **Health check tuning**: Adjust probe timings based on response times
- **Resource limits**: Monitor usage and adjust as needed  
- **Connection pooling**: Configured for AI service communication
- **Static file serving**: Efficiently handled by FastAPI

## 🔐 Security Considerations

1. **Secrets Management**: Use Kubernetes secrets for sensitive data
2. **Network Policies**: Restrict pod-to-pod communication
3. **RBAC**: Use service accounts with minimal permissions
4. **Image Security**: Regular base image updates
5. **TLS/SSL**: Configure ingress with HTTPS in production

---

**🎉 The AI Banking Web App is now production-ready on GKE!**

For support and issues, check the application logs and ensure all dependent services (MCP server, Transaction Agent) are running properly.