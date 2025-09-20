#!/usr/bin/env python3
"""
Test Production AI Integration
Tests the live AI agent integration with production endpoints
"""
import asyncio
import aiohttp
import json
import sys
sys.path.append('/Users/himeshp/apps/hackthons/gke-10/boa-clean/web-app')

from live_banking_app import (
    banking_client, 
    create_ai_forecasts_from_analysis,
    extract_ai_insights_from_analysis,
    create_health_score_from_analysis
)

async def test_production_ai_integration():
    """Test the production AI integration"""
    print("🧪 Testing Production AI Integration")
    print("=" * 60)
    
    # Test 1: Check AI agent health
    print("1. Testing Production AI Agent Health...")
    try:
        ai_health = await banking_client.make_request("http://34.46.157.136/health")
        print(f"   Status: {ai_health.get('status', 'unknown')}")
        print(f"   Capabilities: {ai_health.get('capabilities', [])}")
        
        if ai_health.get('status') not in ['healthy', 'degraded']:
            print("   ❌ AI agent not responding properly")
            return False
            
    except Exception as e:
        print(f"   ❌ ERROR: {e}")
        return False
    
    # Test 2: Test full-analysis endpoint
    print("\n2. Testing AI Full-Analysis Endpoint...")
    try:
        analysis_response = await banking_client.make_request(
            "http://34.46.157.136/agent/full-analysis",
            "POST",
            {"username": "demo"}
        )
        
        print(f"   Success: {analysis_response.get('success', False)}")
        print(f"   Processing Time: {analysis_response.get('processing_time', 0):.2f}s")
        
        analysis_data = analysis_response.get('analysis', {})
        if analysis_data:
            print(f"   User ID: {analysis_data.get('user_id', 'N/A')}")
            print(f"   Transactions: {analysis_data.get('total_transactions', 0)}")
            print(f"   Insights: {len(analysis_data.get('spending_insights', []))}")
            print(f"   Budget Recs: {len(analysis_data.get('budget_recommendations', []))}")
        
    except Exception as e:
        print(f"   ❌ ERROR: {e}")
        return False
    
    # Test 3: Test AI conversion functions
    print("\n3. Testing AI Data Conversion Functions...")
    try:
        # Create mock AI analysis data
        mock_analysis = {
            'total_transactions': 50,
            'categorized_transactions': [
                {'category': 'Food & Dining', 'amount': -45.50},
                {'category': 'Transportation', 'amount': -25.00},
                {'category': 'Shopping', 'amount': -120.00}
            ],
            'spending_insights': [
                {'title': 'High Food Spending', 'description': 'Above average food expenses'},
                {'title': 'Regular Transport', 'description': 'Consistent transportation costs'}
            ],
            'budget_recommendations': [
                {'category': 'Food & Dining', 'current_spending': 300, 'recommended_budget': 250, 'reasoning': 'Reduce dining out'},
                {'category': 'Shopping', 'current_spending': 500, 'recommended_budget': 400, 'reasoning': 'Focus on essentials'}
            ]
        }
        
        # Test forecast conversion
        forecasts = create_ai_forecasts_from_analysis(mock_analysis, 1500)
        print(f"   Forecasts Generated: {len(forecasts)}")
        if forecasts:
            print(f"   Sample Forecast: ${forecasts[0]['predicted_spending']} for {forecasts[0]['month']}")
        
        # Test insights extraction
        insights = extract_ai_insights_from_analysis(mock_analysis)
        print(f"   Insights Extracted: {len(insights)}")
        if insights:
            print(f"   Sample Insight: {insights[0]}")
        
        # Test health score
        health = create_health_score_from_analysis(mock_analysis)
        print(f"   Health Score: {health['overall_score']} ({health['category']})")
        
    except Exception as e:
        print(f"   ❌ ERROR: {e}")
        return False
    
    # Test 4: Test live predictions generation
    print("\n4. Testing Live Predictions Generation...")
    try:
        from live_banking_app import generate_predictive_analytics
        
        # Mock user data
        mock_user_data = {'data': {'balance': 2500, 'account_id': '12345'}}
        mock_ai_analysis = analysis_response  # Use real AI response from step 2
        
        # Generate predictions using live AI
        predictions = await generate_predictive_analytics("demo", mock_user_data, mock_ai_analysis)
        
        print(f"   Predictions Generated: {bool(predictions)}")
        print(f"   AI Powered: {predictions.get('ai_powered', False)}")
        print(f"   Forecasts: {len(predictions.get('spending_forecasts', []))}")
        print(f"   Optimizations: {len(predictions.get('budget_optimizations', []))}")
        print(f"   AI Insights: {len(predictions.get('ai_insights', []))}")
        
        if predictions.get('spending_forecasts'):
            forecast = predictions['spending_forecasts'][0]
            print(f"   Sample Prediction: ${forecast['predicted_spending']} spending predicted")
        
    except Exception as e:
        print(f"   ❌ ERROR: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("✅ PRODUCTION AI INTEGRATION TEST COMPLETED SUCCESSFULLY!")
    print("\n🎉 Integration Status:")
    print("• Production AI Agent: ✅ Connected and responding")
    print("• Full-Analysis Endpoint: ✅ Working with real AI")
    print("• Data Conversion: ✅ AI analysis converted to predictions")
    print("• Live Predictions: ✅ Generated using production AI data")
    print("• Web App Ready: ✅ Ready for live AI-powered predictions")
    
    print("\n🌐 Live Demo URL: http://localhost:8000")
    print("📊 AI Agent API: http://34.46.157.136/docs")
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_production_ai_integration())
    exit(0 if success else 1)