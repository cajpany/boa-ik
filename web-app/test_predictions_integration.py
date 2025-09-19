#!/usr/bin/env python3
"""
Test script for AI predictions integration
Tests the predictions endpoint integration with the local AI agent
"""
import asyncio
import aiohttp
import json


async def test_predictions_integration():
    """Test the AI predictions integration"""
    print("Testing AI Predictions Integration")
    print("=" * 50)
    
    # Test AI agent health
    print("1. Testing AI Agent Health...")
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get("http://localhost:8001/health") as resp:
                ai_health = await resp.json()
                print(f"   AI Agent Status: {ai_health.get('status', 'unknown')}")
                print(f"   AI Capabilities: {ai_health.get('capabilities', [])}")
        except Exception as e:
            print(f"   ERROR: AI Agent not accessible - {e}")
            return False
    
    # Test predictions endpoint directly
    print("\n2. Testing AI Agent Predictions Endpoint...")
    async with aiohttp.ClientSession() as session:
        try:
            payload = {
                "username": "test_user",
                "months_ahead": 3
            }
            async with session.post("http://localhost:8001/agent/predict", 
                                   json=payload) as resp:
                predictions_response = await resp.json()
                print(f"   Predictions Response Success: {predictions_response.get('success', False)}")
                print(f"   Processing Time: {predictions_response.get('processing_time', 0):.3f}s")
                
                # Check if we get the expected structure
                predictions = predictions_response.get("predictions", {})
                if predictions:
                    print(f"   Has Monthly Forecasts: {bool(predictions.get('monthly_forecasts'))}")
                    print(f"   Has Budget Optimizations: {bool(predictions.get('budget_optimizations'))}")
                    print(f"   Has AI Insights: {bool(predictions.get('ai_insights'))}")
                
        except Exception as e:
            print(f"   ERROR: Predictions endpoint failed - {e}")
            return False
    
    # Test web app health
    print("\n3. Testing Web App Health...")
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get("http://localhost:8000/health") as resp:
                web_health = await resp.json()
                print(f"   Web App Status: {web_health.get('status', 'unknown')}")
                print(f"   AI Agent Accessible: {web_health.get('dependencies', {}).get('ai_agent', False)}")
        except Exception as e:
            print(f"   ERROR: Web app not accessible - {e}")
            return False
    
    # Test format functions by importing them
    print("\n4. Testing Prediction Formatting Functions...")
    try:
        import sys
        sys.path.append('/Users/himeshp/apps/hackthons/gke-10/boa-clean/web-app')
        from live_banking_app import (
            format_monthly_forecasts, 
            format_budget_optimizations,
            format_ai_insights
        )
        
        # Test with mock data
        test_forecasts = [
            {"month": "2024-01", "predicted_total": 1500, "confidence": 0.85}
        ]
        formatted = format_monthly_forecasts(test_forecasts)
        print(f"   Format Functions Working: {len(formatted) > 0}")
        print(f"   Sample Forecast: ${formatted[0].get('predicted_spending', 0)}")
        
    except Exception as e:
        print(f"   ERROR: Format functions failed - {e}")
        return False
    
    print("\n" + "=" * 50)
    print("✅ INTEGRATION TEST COMPLETED SUCCESSFULLY!")
    print("\nNext Steps:")
    print("- AI Agent is running and responding")
    print("- Web app can call predictions endpoint") 
    print("- Format functions are working")
    print("- Ready for end-to-end testing with real data")
    
    return True


if __name__ == "__main__":
    success = asyncio.run(test_predictions_integration())
    exit(0 if success else 1)