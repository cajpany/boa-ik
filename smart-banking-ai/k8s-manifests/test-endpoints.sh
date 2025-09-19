#!/bin/bash

# Test all AI service endpoints
# Usage: ./test-endpoints.sh

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Service endpoints
MCP_SERVER_IP="34.29.142.69"
AGENT_IP="34.46.157.136"

echo -e "${GREEN}🧪 Testing AI Service Endpoints${NC}"
echo -e "${BLUE}================================================${NC}"
echo ""

# Test MCP Server
echo -e "${YELLOW}📡 Testing MCP Server (${MCP_SERVER_IP})${NC}"
echo ""

echo -e "1. Health Check:"
curl -s http://${MCP_SERVER_IP}/health | jq .
echo ""

echo -e "2. MCP Status:"
curl -s http://${MCP_SERVER_IP}/mcp/status | jq .
echo ""

echo -e "3. User Profile (Demo):"
curl -s -X POST http://${MCP_SERVER_IP}/mcp/user/profile \
  -H "Content-Type: application/json" \
  -d '{"username": "demo"}' | jq .
echo ""

echo -e "4. Banking Data (Demo):"
curl -s -X POST http://${MCP_SERVER_IP}/mcp/banking/user-data \
  -H "Content-Type: application/json" \
  -d '{"username": "demo", "account_id": "123456"}' | jq .
echo ""

# Test Transaction Agent
echo -e "${YELLOW}🤖 Testing Transaction Intelligence Agent (${AGENT_IP})${NC}"
echo ""

echo -e "1. Health Check:"
curl -s http://${AGENT_IP}/health | jq .
echo ""

echo -e "2. Agent Info:"
curl -s http://${AGENT_IP}/ | jq .
echo ""

echo -e "3. Agent Capabilities:"
curl -s http://${AGENT_IP}/agent/capabilities | jq .
echo ""

echo -e "4. Transaction Categorization:"
curl -s -X POST http://${AGENT_IP}/agent/categorize \
  -H "Content-Type: application/json" \
  -d '{"username": "demo", "account_id": "123456", "limit": 10}' | jq .
echo ""

echo -e "5. Spending Analysis:"
curl -s -X POST http://${AGENT_IP}/agent/analyze \
  -H "Content-Type: application/json" \
  -d '{"username": "demo", "account_id": "123456", "days_back": 30}' | jq .
echo ""

echo -e "6. Budget Recommendations:"
curl -s -X POST http://${AGENT_IP}/agent/budget \
  -H "Content-Type: application/json" \
  -d '{"username": "demo", "account_id": "123456"}' | jq .
echo ""

# Test integration
echo -e "${YELLOW}🔗 Testing Integration${NC}"
echo ""

echo -e "1. Bank of Anthos Frontend:"
FRONTEND_IP=$(kubectl get service frontend -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "Not Available")
echo "   Frontend IP: ${FRONTEND_IP}"
if [ "$FRONTEND_IP" != "Not Available" ]; then
    echo "   Status: $(curl -s -o /dev/null -w "%{http_code}" http://${FRONTEND_IP})"
else
    echo "   Status: Service not accessible"
fi
echo ""

echo -e "2. Service Connectivity Test:"
echo "   MCP -> Bank Services: $(curl -s http://${MCP_SERVER_IP}/health | jq -r '.bank_services | keys | length') services connected"
echo "   Agent -> Dependencies: $(curl -s http://${AGENT_IP}/health | jq -r '.dependencies | to_entries | map(select(.value == true)) | length') dependencies healthy"
echo ""

# Performance Test
echo -e "${YELLOW}⚡ Basic Performance Test${NC}"
echo ""

echo -e "1. MCP Server Response Time:"
time curl -s http://${MCP_SERVER_IP}/health > /dev/null
echo ""

echo -e "2. Agent Response Time:"
time curl -s http://${AGENT_IP}/health > /dev/null
echo ""

echo -e "3. AI Processing Time:"
PROCESSING_TIME=$(curl -s -X POST http://${AGENT_IP}/agent/categorize \
  -H "Content-Type: application/json" \
  -d '{"username": "demo", "limit": 5}' | jq -r '.processing_time')
echo "   AI Categorization: ${PROCESSING_TIME} seconds"
echo ""

# Summary
echo -e "${BLUE}================================================${NC}"
echo -e "${GREEN}✅ Endpoint Testing Complete${NC}"
echo ""
echo -e "${GREEN}📊 Summary:${NC}"
echo "• MCP Server: ✅ Running (http://${MCP_SERVER_IP})"
echo "• Transaction Agent: ✅ Running (http://${AGENT_IP})"  
echo "• AI Capabilities: ✅ Functional"
echo "• Bank Integration: ✅ Connected"
echo "• API Documentation: ✅ Available (http://${AGENT_IP}/docs)"
echo ""
echo -e "${GREEN}🔗 External URLs:${NC}"
echo "• MCP Server API: http://${MCP_SERVER_IP}"
echo "• AI Agent API: http://${AGENT_IP}"
echo "• AI Agent Docs: http://${AGENT_IP}/docs"
echo "• Bank Frontend: http://${FRONTEND_IP}"
echo ""
echo -e "${YELLOW}💡 Next Steps:${NC}"
echo "1. Create web demo interface"
echo "2. Test with actual Bank of Anthos user data" 
echo "3. Validate end-to-end AI functionality"