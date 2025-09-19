# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project Overview

This is the **Bank of Anthos Transaction Intelligence Agent** project - a GKE Turns 10 Hackathon submission that demonstrates AI-powered intelligence on top of Google's Bank of Anthos microservices application. The project adds intelligent transaction analysis, fraud detection, and financial insights using AI agents without modifying the core Bank of Anthos application.

**Key Architecture:**
- **Base Layer**: Bank of Anthos (9 microservices) deployed on GKE Autopilot 
- **AI Layer**: Intelligent agents for transaction categorization, spending analysis, and financial insights
- **Platform**: Google Kubernetes Engine with Google Gemini AI integration

## Development Commands

### Cluster Management
```bash
# Connect to GKE cluster
gcloud container clusters get-credentials gke-hackathon-cluster --region=us-central1 --project=${PROJECT_ID}

# Check cluster status
kubectl get nodes
kubectl get pods --all-namespaces

# View service endpoints
kubectl get services
kubectl get ingress
```

### Bank of Anthos Management
```bash
# Deploy Bank of Anthos (base application)
kubectl apply -f ./bank-of-anthos/extras/jwt/jwt-secret.yaml
kubectl apply -f ./bank-of-anthos/kubernetes-manifests

# Check Bank of Anthos status
kubectl get pods | grep -E "(frontend|userservice|balance|transaction|ledger|contact)"
kubectl get service frontend  # Get external IP

# Port forward for local API testing
kubectl port-forward service/userservice 8080:8080 &
kubectl port-forward service/balancereader 8081:8080 &
kubectl port-forward service/transactionhistory 8082:8080 &
```

### Testing and Verification
```bash
# Health checks
curl -I http://$(kubectl get service frontend -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

# API testing (requires port-forwarding)
curl http://localhost:8080/ready    # userservice
curl http://localhost:8081/ready    # balancereader
curl http://localhost:8082/ready    # transactionhistory

# End-to-end testing
make test-e2e  # From bank-of-anthos directory
make test-unit # From bank-of-anthos directory
```

### Development Environment Setup
```bash
# Set required environment variables
export PROJECT_ID="your-project-id"
export REGION="us-central1" 
export ZONE="us-central1-a"

# Verify Google Cloud setup
gcloud config list
gcloud services list --enabled | grep -E "(container|artifactregistry|cloudbuild|aiplatform)"

# Verify tools
kubectl version --client
docker --version
```

## Project Architecture

### Repository Structure
```
/Users/himeshp/apps/hackthons/gke-10/boa-clean/
├── bank-of-anthos/              # Base Bank of Anthos application (Google's)
│   ├── src/                     # 9 microservices (Python, Java)
│   ├── kubernetes-manifests/    # K8s deployments
│   ├── Makefile                # Build and deploy commands
│   └── README.md               # Original Bank of Anthos docs
├── smart-banking-ai/           # AI agent services (to be developed)
│   ├── mcp-server/            # Model Context Protocol gateway
│   ├── transaction-agent/     # Core intelligence agent
│   ├── fraud-agent/          # Fraud detection agent
│   └── k8s-manifests/        # AI services deployments
├── README.md                  # Project overview and status
├── IMPLEMENTATION_GUIDE.md   # Detailed phase-by-phase plan
├── ENDPOINTS.md              # Service URLs and API references
├── TECH_STACK.md            # Complete technology stack
└── [other docs]/            # Supporting documentation
```

### Bank of Anthos Services (Base Layer)
The foundation consists of 9 microservices already deployed and running:

| Service | Language | Port | Purpose |
|---------|----------|------|---------|
| **frontend** | Python | 80 | Web UI (external LoadBalancer) |
| **userservice** | Python | 8080 | User management & authentication |
| **balancereader** | Java | 8080 | Account balance queries |
| **transactionhistory** | Java | 8080 | Historical transaction data |
| **ledgerwriter** | Java | 8080 | Transaction processing |
| **contacts** | Python | 8080 | User contact management |
| **accounts-db** | PostgreSQL | 5432 | User accounts database |
| **ledger-db** | PostgreSQL | 5432 | Transaction ledger database |
| **loadgenerator** | Python | 8080 | Traffic simulation |

### AI Agent Integration Points
- **MCP Server**: Acts as API gateway between AI agents and Bank of Anthos services
- **Service Communication**: Internal ClusterIP services accessible via `http://service-name:port`
- **Database Access**: PostgreSQL databases contain transaction and account data for analysis
- **Authentication**: JWT-based auth system already implemented

## Technology Stack

### Required Technologies (Hackathon Compliance)
- **Google Kubernetes Engine (GKE)**: Primary platform
- **Google Gemini AI**: Core AI capabilities for transaction analysis
- **Agent Development Kit (ADK)**: Agent framework
- **Model Context Protocol (MCP)**: AI-microservice communication  
- **Agent-to-Agent (A2A) Protocol**: Inter-agent communication
- **kubectl-ai**: AI-powered Kubernetes operations
- **Gemini CLI**: Development workflow assistance

### Implementation Stack
- **Backend**: Python 3.11+ with FastAPI, aiohttp
- **AI/ML**: Google Generative AI SDK, Google Cloud AI Platform SDK
- **Containerization**: Docker with multi-stage builds
- **Database**: PostgreSQL (existing Bank of Anthos databases)
- **Monitoring**: Google Cloud Operations Suite

### Bank of Anthos Languages
- **Python**: frontend, userservice, contacts, loadgenerator
- **Java**: ledgerwriter, balancereader, transactionhistory  
- **PostgreSQL**: accounts-db, ledger-db

## Development Workflow

### Phase 1: Foundation (✅ COMPLETE)
- GKE Autopilot cluster deployed and running
- Bank of Anthos application fully operational
- All service endpoints documented and accessible
- External IP: Frontend available at http://34.44.90.53

### Phase 2: AI Agent Development (🔄 IN PROGRESS)
- MCP Server development for API gateway
- Transaction Intelligence Agent with Gemini integration
- A2A Protocol implementation for multi-agent communication

### Local Development Process
1. **Port Forward**: Use `kubectl port-forward` to access internal services locally
2. **API Testing**: Test Bank of Anthos APIs before building MCP server
3. **Container Development**: Build and test AI agents locally with Docker
4. **GKE Deployment**: Push to Artifact Registry and deploy to same GKE cluster

## Key Integration Points

### Bank of Anthos API Integration
- **Service Discovery**: Services communicate via Kubernetes DNS (`http://service-name:port`)
- **Authentication**: JWT tokens from userservice for API access
- **Database Access**: Direct PostgreSQL connections for transaction analysis
- **Load Balancer**: Only frontend has external access; all backend services are internal

### AI Agent Architecture 
- **MCP Server**: Python/aiohttp gateway interfacing with Bank of Anthos APIs
- **Transaction Agent**: FastAPI service with Gemini AI for categorization and insights
- **Agent Registry**: A2A protocol hub for agent discovery and communication
- **Deployment**: All AI services deployed as additional microservices on same GKE cluster

## Security and Configuration

### Environment Variables
```bash
PROJECT_ID=your-project-id          # Google Cloud project
REGION=us-central1                  # GKE cluster region
GEMINI_API_KEY=your-gemini-key     # Google Gemini API access
CLUSTER_NAME=gke-hackathon-cluster # GKE cluster name
```

### Kubernetes Secrets
- JWT secrets for Bank of Anthos authentication
- Gemini API keys for AI agent access
- Database credentials (managed by Bank of Anthos)

### Network Security
- **External Access**: Only frontend LoadBalancer (port 80)
- **Internal Communication**: All backend services use ClusterIP
- **API Security**: JWT-based authentication for all service-to-service calls

## Troubleshooting

### Common Issues
- **Pod Not Running**: Check `kubectl get pods` and `kubectl describe pod <name>`
- **Service Unreachable**: Verify service exists with `kubectl get services`
- **API Access**: Ensure port-forwarding is active for local testing
- **External IP**: Frontend LoadBalancer may take 5-10 minutes to provision

### Debugging Commands
```bash
# Check all pod status
kubectl get pods --all-namespaces

# View pod logs
kubectl logs <pod-name> -f

# Describe problematic resources
kubectl describe pod <pod-name>
kubectl describe service <service-name>

# Check cluster events
kubectl get events --sort-by=.metadata.creationTimestamp
```

### Resource Management
- **GKE Autopilot**: Automatic scaling and resource management
- **Cost Optimization**: Estimated $30-40 total for hackathon duration
- **Quotas**: Monitor usage in Google Cloud Console

## Project Goals and Context

This hackathon project demonstrates:
- **AI Enhancement**: Adding intelligence to traditional banking apps without modification
- **Microservices Integration**: AI agents as additional microservices on GKE
- **Modern Architecture**: Cloud-native, scalable, and production-ready approach
- **Google Cloud Technologies**: Showcasing GKE + Gemini AI capabilities

The solution maintains the original Bank of Anthos application while adding a layer of intelligent agents that provide transaction categorization, spending analysis, fraud detection, and personalized financial recommendations.