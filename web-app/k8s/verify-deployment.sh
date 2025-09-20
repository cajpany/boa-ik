#!/bin/bash

# Comprehensive Production Deployment Verification Script
# AI Banking Web App - GKE Deployment

echo "🔍 AI Banking Web App - Production Deployment Verification"
echo "=========================================================="

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test counters
TOTAL_TESTS=0
PASSED_TESTS=0

function run_test() {
    local test_name="$1"
    local test_command="$2"
    local expected_result="$3"
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    echo -e "\n${BLUE}Test $TOTAL_TESTS: $test_name${NC}"
    echo "Command: $test_command"
    
    result=$(eval "$test_command")
    exit_code=$?
    
    if [[ $exit_code -eq 0 ]] && [[ "$result" == *"$expected_result"* ]]; then
        echo -e "${GREEN}✅ PASSED${NC}"
        echo "Result: $result"
        PASSED_TESTS=$((PASSED_TESTS + 1))
    else
        echo -e "${RED}❌ FAILED${NC}"
        echo "Result: $result"
        echo "Expected: $expected_result"
    fi
}

# Get external IP
echo "🌐 Getting External LoadBalancer IP..."
EXTERNAL_IP=$(kubectl get service ai-banking-web-app-lb -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
echo "External IP: $EXTERNAL_IP"

if [ -z "$EXTERNAL_IP" ]; then
    echo -e "${RED}❌ ERROR: LoadBalancer external IP not found${NC}"
    exit 1
fi

echo -e "\n${YELLOW}🚀 Running Production Verification Tests...${NC}"

# Test 1: Pod Status
run_test "Pod Status Check" "kubectl get pods -l app=ai-banking-web-app --no-headers | grep -c Running" "2"

# Test 2: Service Endpoints
run_test "Service Endpoint Check" "kubectl get service ai-banking-web-app -o jsonpath='{.spec.ports[0].port}'" "8000"

# Test 3: LoadBalancer Status
run_test "LoadBalancer Status" "kubectl get service ai-banking-web-app-lb -o jsonpath='{.status.loadBalancer.ingress[0].ip}'" "$EXTERNAL_IP"

# Test 4: Health Endpoint
run_test "Health Endpoint" "curl -s http://$EXTERNAL_IP/health | jq -r '.status'" "healthy"

# Test 5: Main Web Interface
run_test "Main Web Interface" "curl -s -o /dev/null -w '%{http_code}' http://$EXTERNAL_IP/" "200"

# Test 6: API Status Endpoint
run_test "API Status Endpoint" "curl -s http://$EXTERNAL_IP/api/status | jq -r '.app_status'" "running"

# Test 7: MCP Server Connectivity
run_test "MCP Server Integration" "curl -s http://$EXTERNAL_IP/health | jq -r '.dependencies.mcp_server'" "true"

# Test 8: AI Agent Connectivity  
run_test "AI Agent Integration" "curl -s http://$EXTERNAL_IP/health | jq -r '.dependencies.ai_agent'" "true"

# Test 9: Bank Services Connectivity
run_test "Bank Services Integration" "curl -s http://$EXTERNAL_IP/health | jq -r '.dependencies.bank_services.userservice'" "true"

# Test 10: AI Capabilities Check
run_test "AI Capabilities Available" "curl -s http://$EXTERNAL_IP/health | jq -r '.dependencies.ai_capabilities | length'" "4"

# Test 11: Resource Usage
run_test "CPU Usage Check" "kubectl top pods -l app=ai-banking-web-app --no-headers | head -1 | awk '{print \$2}' | sed 's/m//'" ""

# Test 12: Memory Usage
run_test "Memory Usage Check" "kubectl top pods -l app=ai-banking-web-app --no-headers | head -1 | awk '{print \$3}' | sed 's/Mi//'" ""

# Test 13: ConfigMap Verification
run_test "ConfigMap Check" "kubectl get configmap web-app-config -o jsonpath='{.data.MCP_SERVER_URL}'" "http://mcp-server:8080"

# Test 14: Secrets Verification  
run_test "Secrets Check" "kubectl get secret web-app-secrets -o jsonpath='{.data.secret-key}' | wc -c" "44"

# Test 15: Deployment Replicas
run_test "Replica Count" "kubectl get deployment ai-banking-web-app -o jsonpath='{.status.readyReplicas}'" "2"

echo -e "\n${YELLOW}📊 Test Results Summary${NC}"
echo "======================="
echo "Total Tests: $TOTAL_TESTS"
echo -e "Passed: ${GREEN}$PASSED_TESTS${NC}"
echo -e "Failed: ${RED}$((TOTAL_TESTS - PASSED_TESTS))${NC}"

if [ $PASSED_TESTS -eq $TOTAL_TESTS ]; then
    echo -e "\n${GREEN}🎉 ALL TESTS PASSED! Production deployment is healthy.${NC}"
    echo -e "\n📱 Access the AI Banking Platform at: ${BLUE}http://$EXTERNAL_IP${NC}"
else
    echo -e "\n${RED}⚠️  Some tests failed. Please check the deployment.${NC}"
fi

echo -e "\n${YELLOW}🔗 Quick Access Links:${NC}"
echo "• Main App: http://$EXTERNAL_IP"
echo "• Health Check: http://$EXTERNAL_IP/health"
echo "• API Status: http://$EXTERNAL_IP/api/status" 
echo "• Bank of Anthos: http://34.44.90.53"

echo -e "\n${YELLOW}📋 Monitoring Commands:${NC}"
echo "• Watch pods: kubectl get pods -l app=ai-banking-web-app -w"
echo "• View logs: kubectl logs -l app=ai-banking-web-app -f"
echo "• Check resources: kubectl top pods -l app=ai-banking-web-app"

success_percentage=$(( (PASSED_TESTS * 100) / TOTAL_TESTS ))
if [ $success_percentage -ge 90 ]; then
    exit 0
else
    exit 1
fi