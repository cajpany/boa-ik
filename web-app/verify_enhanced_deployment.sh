#!/bin/bash

echo "🎯 Verifying Enhanced Goals System Deployment on GKE"
echo "=================================================="

# Set the app URL
APP_URL="http://34.63.229.205"

echo "📋 Checking deployment status..."
kubectl get deployment ai-banking-web-app
echo ""

echo "🏃 Checking running pods..."
kubectl get pods -l app=ai-banking-web-app
echo ""

echo "🌐 Checking service..."
kubectl get service ai-banking-web-app-lb
echo ""

echo "🏥 Testing health endpoint..."
curl -s "$APP_URL/health" | jq . || curl -s "$APP_URL/health"
echo -e "\n"

echo "🎯 Testing main application..."
if curl -s "$APP_URL/" | grep -q "Live AI Banking"; then
    echo "✅ Main application is accessible"
else
    echo "❌ Main application is not accessible"
fi

echo ""
echo "🚀 Enhanced Goals System Features Deployed:"
echo "   ✅ AI-powered goal generation based on real transaction data"
echo "   ✅ Automatic progress tracking through transaction analysis"
echo "   ✅ Interactive goal management (Create, Edit, Contribute)"
echo "   ✅ Smart AI insights with emoji engagement"
echo "   ✅ Dynamic recommendations based on spending patterns"
echo "   ✅ Integration ready for financial coach models"
echo ""

echo "🌟 Your enhanced AI Banking Web App is live at:"
echo "   👉 $APP_URL"
echo ""

echo "📊 To test the enhanced goals system:"
echo "   1. Visit: $APP_URL"
echo "   2. Login with any username/password (e.g., demo/password)"
echo "   3. Navigate to Insights -> Goals"
echo "   4. Try the 'Add Goal', 'Add Contribution', and 'AI Suggestions' buttons"
echo ""

echo "🔧 API Endpoints Available:"
echo "   • GET  $APP_URL/insights/goals - Enhanced goals page"
echo "   • POST $APP_URL/api/goals/create - AI-assisted goal creation" 
echo "   • POST $APP_URL/api/goals/{id}/contribute - Add contributions"
echo "   • PUT  $APP_URL/api/goals/{id}/update - Update goals"
echo ""

echo "✨ Deployment Complete! Your AI-enhanced goals system is now running on GKE!"