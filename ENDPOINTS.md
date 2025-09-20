# 🌐 Service Endpoints Reference

**Last Updated**: September 20, 2025  
**Cluster**: gke-hackathon-cluster (us-central1)
**Status**: 🎆 **FULL STACK DEPLOYED AND LIVE!**

## 🎯 **Public Access**

### **🏦 AI Banking Web Application - LIVE PRODUCTION**

#### **AI Banking Platform**
- **URL**: http://34.63.229.205
- **Type**: LoadBalancer (External)
- **Port**: 80 → 8000
- **Status**: ✅ LIVE
- **Purpose**: Complete AI-powered banking interface with unified AI agents dashboard
- **Features**: Fraud Detection Agent, Financial Coaching Agent, Smart Analytics Agent, Interactive Chat

#### **Health & Status Endpoints**
- **Health Check**: http://34.63.229.205/health
- **API Status**: http://34.63.229.205/api/status
- **Login**: Any username/password combination for demo

### **🤖 AI Services - LIVE DEMO URLS**

#### **MCP Server** (Model Context Protocol Gateway)
- **URL**: http://34.29.142.69
- **Type**: LoadBalancer (External)
- **Port**: 80 → 8080
- **Status**: ✅ LIVE
- **Purpose**: Bank of Anthos API gateway for AI agents

#### **Transaction Intelligence Agent**
- **URL**: http://34.46.157.136
- **Type**: LoadBalancer (External) 
- **Port**: 80 → 8080
- **Status**: ✅ LIVE
- **Purpose**: AI-powered transaction analysis with Gemini AI
- **Documentation**: http://34.46.157.136/docs

### **🏦 Bank of Anthos Frontend** 
- **URL**: http://34.44.90.53
- **Type**: LoadBalancer (External)
- **Port**: 80
- **Status**: ✅ LIVE

**🌐 Manual Browser Access:**

**🏦 AI Banking Platform (Recommended):**
```
1. Open your web browser
2. Go to: http://34.63.229.205
3. Login with ANY username/password (demo mode)
4. Explore AI-powered banking features!
```

**🏦 Original Bank of Anthos:**
```
1. Open your web browser
2. Go to: http://34.44.90.53
3. You should see the Bank of Anthos login page
4. Demo credentials: 
   - Username: testuser
   - Password: password
```

## 🔧 **Internal Services** (ClusterIP - Internal only)

### **Backend Services**
| Service | Internal IP | Port | Purpose |
|---------|-------------|------|---------|
| **userservice** | 34.118.231.73 | 8080 | User management & auth |
| **contacts** | 34.118.226.104 | 8080 | Contact information |
| **balancereader** | 34.118.229.48 | 8080 | Account balance queries |
| **transactionhistory** | 34.118.234.54 | 8080 | Transaction history |
| **ledgerwriter** | 34.118.229.28 | 8080 | Transaction writing |

### **Database Services**
| Service | Internal IP | Port | Purpose |
|---------|-------------|------|---------|
| **accounts-db** | 34.118.225.56 | 5432 | PostgreSQL - User accounts |
| **ledger-db** | 34.118.235.151 | 5432 | PostgreSQL - Transaction ledger |

## 🧠 **AI Services Testing**

### **🏦 Web App Production Testing**
```bash
# Test AI Banking Platform health
curl -s http://34.63.229.205/health | jq .
curl -s http://34.63.229.205/api/status | jq .

# Test main application
curl -I http://34.63.229.205/

# Test AI Agents Frontend (requires authentication)
curl -I http://34.63.229.205/ai-agents
curl -s http://34.63.229.205/api/ai-agents/status  # Returns auth error (expected)

# Check Kubernetes deployment
kubectl get pods -l app=ai-banking-web-app
kubectl get service ai-banking-web-app-lb
```

### **🚀 Quick AI Demo Commands**
```bash
# Test MCP Server health and Bank of Anthos connectivity
curl -s http://34.29.142.69/health | jq .
curl -s http://34.29.142.69/mcp/status | jq .

# Test AI Agent capabilities
curl -s http://34.46.157.136/health | jq .
curl -s http://34.46.157.136/agent/capabilities | jq .

# Test AI transaction categorization
curl -s -X POST http://34.46.157.136/agent/categorize \
  -H "Content-Type: application/json" \
  -d '{"username": "demo", "limit": 10}' | jq .
```

### **🐈 MCP Server API Endpoints**
```bash
# Base URL: http://34.29.142.69

# Health and status
GET  /health              # Service health + Bank connectivity  
GET  /mcp/status          # MCP protocol status

# User data (POST with JSON body)
POST /mcp/user/profile       # {"username": "user"}
POST /mcp/user/balance       # {"account_id": "123"}
POST /mcp/user/contacts      # {"username": "user"}
POST /mcp/transactions/history # {"account_id": "123", "limit": 100}

# AI-optimized endpoints
POST /mcp/banking/user-data           # Comprehensive user data
POST /mcp/banking/transaction-analysis # Transaction data for AI
```

### **🤖 AI Agent API Endpoints**
```bash
# Base URL: http://34.46.157.136

# Info and capabilities
GET  /                     # API information
GET  /health               # Agent health + dependencies
GET  /agent/capabilities   # AI capabilities and categories
GET  /docs                 # Interactive API documentation

# AI analysis endpoints (POST with JSON body)
POST /agent/categorize     # {"username": "user", "limit": 50}
POST /agent/analyze        # {"username": "user", "days_back": 30}
POST /agent/budget         # {"username": "user"}
POST /agent/full-analysis  # {"username": "user"}
```

### **Frontend Health Check**
```bash
curl -I http://34.44.90.53
```

### **Port Forward for Internal Services** 
```bash
# Access backend services locally
kubectl port-forward service/userservice 8080:8080 &
kubectl port-forward service/balancereader 8081:8080 &
kubectl port-forward service/transactionhistory 8082:8080 &

# Then test:
curl http://localhost:8080/ready    # userservice
curl http://localhost:8081/ready    # balancereader  
curl http://localhost:8082/ready    # transactionhistory
```

### **Service Discovery**
```bash
# List all services
kubectl get services

# Describe specific service
kubectl describe service frontend
kubectl describe service userservice

# Check pod status
kubectl get pods
kubectl logs <pod-name>
```

## 🔍 **API Investigation**

### **For AI Agent Development**
These are the key APIs we'll integrate with for our intelligent agents:

1. **User Service** - Authentication, user profiles
2. **Balance Reader** - Account balances for analysis
3. **Transaction History** - Historical data for categorization
4. **Ledger Writer** - For creating new transactions (if needed)
5. **Contacts** - User contact information

### **Example API Calls** (via port-forwarding)
```bash
# Get user information
curl http://localhost:8080/api/user/testuser

# Get transaction history
curl http://localhost:8082/api/transactions?user_id=testuser&limit=10

# Get account balance
curl http://localhost:8081/api/balance?user_id=testuser
```

## 📝 **Architecture Notes**

### **🎆 AI Services Architecture**
- **MCP Server**: Gateway between AI agents and Bank of Anthos services
- **Transaction Agent**: AI-powered analysis using Google Gemini 
- **Integration**: MCP ↔ Bank of Anthos ↔ AI Agent ↔ Gemini AI
- **Deployment**: Production-ready on GKE with LoadBalancer access

### **🔒 Security & Access**
- **External Access**: Frontend + AI Services have external LoadBalancers
- **Internal Communication**: Bank services communicate via ClusterIP
- **DNS Resolution**: Services reach each other by name (e.g., `http://userservice:8080`)
- **API Security**: All services validate requests and handle errors gracefully

### **🎨 Demo Features**
- **Live AI Categorization**: Real-time transaction analysis
- **Spending Insights**: AI-generated financial recommendations  
- **Interactive Documentation**: FastAPI Swagger UI at `/docs`
- **Health Monitoring**: All services have health check endpoints

---

**🎆 HACKATHON READY!** Full AI Banking Platform is live with:
- 🏦 Complete banking web application with AI-powered insights
- 🤖 Real-time AI transaction analysis and predictions
- 📊 Advanced analytics and predictive features
- 💬 Interactive AI chat assistant
- 🌐 Production-ready deployment on GKE

**🎉 DEMO**: Visit http://34.63.229.205 for the full AI banking experience!
