# 🛠️ Troubleshooting Guide

**Bank of Anthos on GKE Autopilot**

## 🔍 Common Issues & Solutions

### 1. "Could Not Load Transactions" Error

**Symptom**: Frontend shows "Error: Could Not Load Transactions" initially, then works after a few seconds.

**Root Cause**: This is **NORMAL BEHAVIOR** during cluster startup. Here's what's happening:

#### **Pod Startup Sequence**
```
1. Database pods (accounts-db, ledger-db) start first
2. Backend services (userservice, transactionhistory) start next
3. Frontend connects to backend services
4. Load balancer becomes ready
```

#### **Why the Delay?**
- **Service Dependencies**: Transaction History service needs database connection
- **Health Checks**: Kubernetes waits for readiness/liveness probes to pass
- **Load Balancer**: Takes 1-2 minutes to fully propagate
- **Authentication**: OAuth2 credentials need to initialize

#### **Evidence from Logs**
```bash
# These are NORMAL startup messages:
- "Startup probe failed" (services still initializing)
- "Liveness probe failed" (temporary during restart)
- "Connection refused" (service not ready yet)
```

### 2. Workload Identity Warnings

**Symptom**: Java OAuth2 authentication warnings in logs

**Status**: ✅ **SAFE TO IGNORE**
- These are warnings, not errors
- Services function correctly without Workload Identity
- For production, you'd configure proper GCP service accounts

### 3. Pod Restarts

**Symptom**: Pods show restart count > 0 (e.g., "1 (3m ago)")

**Status**: ✅ **NORMAL** for GKE Autopilot
- Autopilot automatically restarts unhealthy pods
- Health checks ensure service reliability
- Restarts indicate the system is self-healing correctly

## ✅ Health Check Commands

### **Verify All Services**
```bash
# Check pod status
kubectl get pods

# Check services and external IPs
kubectl get services

# Check recent events
kubectl get events --sort-by=.metadata.creationTimestamp | tail -5
```

### **Test Frontend Connectivity**
```bash
# Get frontend URL
export FRONTEND_IP=$(kubectl get service frontend -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
echo "Frontend URL: http://$FRONTEND_IP"

# Test connectivity
curl -I http://$FRONTEND_IP
```

### **Check Individual Service Health**
```bash
# Port-forward and test backend services
kubectl port-forward service/transactionhistory 8082:8080 &
curl http://localhost:8082/healthy

kubectl port-forward service/balancereader 8081:8080 &
curl http://localhost:8081/ready
```

## 🕐 Expected Startup Timeline

| Time | Status | What's Happening |
|------|--------|------------------|
| **0-2 min** | 🟡 Starting | Pods creating, images pulling |
| **2-4 min** | 🟡 Initializing | Services starting, dependencies connecting |
| **4-6 min** | 🟢 Stabilizing | Health checks passing, restarts settling |
| **6+ min** | ✅ **READY** | All services stable and responsive |

## 🚨 When to Be Concerned

**❌ Real Issues** (require investigation):
- Pods stuck in `CrashLoopBackOff` for > 10 minutes
- External IP not assigned to frontend service after 15 minutes  
- Multiple pods in `Error` or `Failed` state
- No pods reaching `Running` state after 20 minutes

**✅ Normal Behavior** (temporary):
- Pod restarts during first 5-10 minutes
- Intermittent "Could not load" messages during startup
- Health check failures in first few minutes
- Authentication warnings in logs

## 🔧 Quick Fixes

### **Force Pod Restart**
```bash
# Restart a specific deployment
kubectl rollout restart deployment transactionhistory
kubectl rollout restart deployment balancereader
```

### **Scale Down/Up (If Needed)**
```bash
# Scale down and back up (emergency only)
kubectl scale deployment transactionhistory --replicas=0
kubectl scale deployment transactionhistory --replicas=1
```

### **Check Resource Usage**
```bash
# Monitor resource consumption
kubectl top nodes
kubectl top pods
```

## 💡 Pro Tips

1. **Wait 5-10 minutes** after deployment for full stability
2. **Refresh the browser** if you see initial errors
3. **Check pod ages** - newer pods might still be starting
4. **Use `kubectl get events`** to see what's happening
5. **GKE Autopilot** handles most issues automatically

---

## ✅ Current Status: HEALTHY

Your Bank of Anthos deployment is **working correctly**! The initial transaction loading error was just normal startup behavior. All services are now stable and ready for AI agent integration.

**Frontend URL**: Check ENDPOINTS.md for current access details
**All Services**: Running and healthy
**Ready for**: Phase 2 AI Agent development