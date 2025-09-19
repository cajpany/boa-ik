# 🌐 Service Endpoints Reference

**Last Updated**: September 19, 2025  
**Cluster**: gke-hackathon-cluster (us-central1)

## 🎯 **Public Access**

### **Bank of Anthos Frontend** 
- **URL**: http://34.44.90.53
- **Type**: LoadBalancer (External)
- **Port**: 80
- **Status**: ✅ LIVE

**🌐 Manual Browser Access:**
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

## 🧪 **Testing Commands**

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

## 📝 **Notes for Development**

- **External Access**: Only frontend has external LoadBalancer
- **Internal Communication**: Services communicate via ClusterIP
- **DNS Resolution**: Services can reach each other by name (e.g., `http://userservice:8080`)
- **Security**: All backend services are internal-only (good security practice)

---

**🚀 Ready for AI Agent Integration!** Use these endpoints to build the MCP server and intelligent agents.