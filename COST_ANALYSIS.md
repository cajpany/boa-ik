# 💰 GKE Cluster Cost Analysis

**Cluster**: gke-hackathon-cluster  
**Type**: GKE Autopilot  
**Location**: us-central1  
**Analysis Date**: September 19, 2025

## 🏗️ **Current Configuration**

### **Cluster Specs**
- **Kubernetes Version**: 1.33.4-gke.1172000
- **Node Count**: 3 nodes (auto-scaling)
- **Machine Type**: ek-standard-8 (Autopilot optimized)
- **Disk Size**: 100GB per node
- **OS**: Container-Optimized OS from Google

### **Node Details**
```bash
# Current active nodes:
gk3-gke-hackathon-cluster-pool-2-b9493b0f-m57l  (34.29.142.69)
gk3-gke-hackathon-cluster-pool-2-c61e81b6-ngq6  (34.56.233.171) 
gk3-gke-hackathon-cluster-pool-6-aae54d09-lplp  (34.170.204.102)
```

## 💸 **Cost Breakdown (Monthly Estimates)**

### **GKE Autopilot Pricing** 
- **Cluster Management**: $2.40/day × 30 = **$72/month**
- **Compute Resources**: Pay-per-pod resource consumption

### **Current Workload Costs** (Bank of Anthos)
Based on current pod resource usage:

| Service | CPU Request | Memory Request | Est. Cost/Month |
|---------|-------------|----------------|-----------------|
| Frontend | 100m | 64Mi | ~$15 |
| UserService | 100m | 64Mi | ~$15 |
| BalanceReader | 100m | 64Mi | ~$15 |
| TransactionHistory | 100m | 64Mi | ~$15 |
| LedgerWriter | 100m | 64Mi | ~$15 |
| Contacts | 100m | 64Mi | ~$15 |
| PostgreSQL DBs (2) | 250m each | 512Mi each | ~$50 |
| LoadGenerator | 100m | 64Mi | ~$15 |

**Estimated Total**: ~**$175-200/month**

### **Additional Costs**
- **LoadBalancer**: ~$18/month (for frontend external IP)
- **Persistent Disks**: ~$10/month (database storage)
- **Network Egress**: ~$10-20/month (varies by usage)

## 🧮 **Total Monthly Cost Estimate**

```
Cluster Management:     $72
Compute (Pods):        $175
LoadBalancer:          $18
Storage:               $10
Network:               $15
------------------------
TOTAL:                 ~$290/month
```

## 💡 **Cost Optimization Tips**

### **For Development/Hackathon** 
1. **Scale down non-essential services** when not testing
2. **Use preemptible nodes** (not available in Autopilot)
3. **Delete cluster when not in use** (recreate as needed)

### **Daily Costs During Hackathon**
- **Current setup**: ~$10/day
- **Your $300 credit**: Will last ~30 days at current usage
- **Hackathon duration**: 3-4 days = ~$30-40 total

## ⚠️ **Important Notes**

### **Free Tier Considerations**
- **$300 credit** covers this entirely for hackathon
- **Always-free tier** doesn't include GKE clusters
- **Autopilot** is more cost-effective than Standard GKE for this workload

### **Monitoring Recommendations**
```bash
# Check current resource usage
kubectl top nodes
kubectl top pods

# Monitor costs in GCP Console
# Navigate to: Billing → Cost Breakdown → GKE
```

## 🎯 **Hackathon Budget Impact**

**✅ GOOD NEWS**: Your current setup will cost approximately **$30-40** for the entire hackathon period, well within your $300 credit budget!

**Remaining credit after hackathon**: ~$260 for continued development.

---

**💰 Bottom Line**: The cluster is appropriately sized for the hackathon and won't consume your entire budget!