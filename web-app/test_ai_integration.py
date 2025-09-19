#!/usr/bin/env python3
"""
AI Integration Test Script
Tests AI client functionality and integration with MCP data
"""
import asyncio
import json
import logging
from datetime import datetime
from decimal import Decimal

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_ai_client():
    """Test AI client functionality"""
    try:
        from app.clients.ai_client import get_ai_client
        from app.schemas.mcp_schemas import TransactionAnalysisResponse
        
        print("🤖 Testing AI Client Integration...")
        
        # Get AI client
        ai_client = await get_ai_client()
        
        # Test 1: Health Check
        print("\n1. Testing AI Health Check...")
        health_status = await ai_client.get_health_status()
        print(f"   Status: {health_status.status}")
        print(f"   Model Available: {health_status.model_available}")
        
        if not health_status.model_available:
            print("   ⚠️  AI service unavailable - check GEMINI_API_KEY configuration")
            return
        
        # Test 2: Mock Transaction Data
        print("\n2. Testing Transaction Analysis...")
        mock_transaction_data = TransactionAnalysisResponse(
            username="testuser",
            analysis_period_days=30,
            transactions=[],
            total_transactions=25,
            total_amount=Decimal('1250.75'),
            categories={
                'Groceries & Food': 8,
                'Transportation & Gas': 6,
                'Entertainment & Dining': 5,
                'Shopping & Retail': 4,
                'Bills & Utilities': 2
            },
            merchants={
                'Whole Foods Market': 4,
                'Shell Gas Station': 3,
                'Netflix': 2,
                'Amazon': 3,
                'Starbucks': 3
            },
            date_range={'start': datetime.now(), 'end': datetime.now()}
        )
        
        # Test spending analysis
        try:
            spending_analysis = await ai_client.analyze_spending_patterns(mock_transaction_data)
            print(f"   ✅ Spending Analysis Complete")
            print(f"   - Insights Generated: {len(spending_analysis.key_insights)}")
            print(f"   - Patterns Identified: {len(spending_analysis.spending_patterns)}")
            print(f"   - Confidence Score: {spending_analysis.confidence_score}")
            
            if spending_analysis.key_insights:
                print(f"   - First Insight: {spending_analysis.key_insights[0].title}")
                
        except Exception as e:
            print(f"   ❌ Spending Analysis Failed: {str(e)}")
        
        # Test 3: Transaction Categorization
        print("\n3. Testing Transaction Categorization...")
        mock_transactions = [
            {
                'transaction_id': 'txn_001',
                'amount': 45.67,
                'description': 'WHOLE FOODS MARKET #123',
                'merchant': 'Whole Foods Market',
                'date': '2024-01-15'
            },
            {
                'transaction_id': 'txn_002', 
                'amount': 25.00,
                'description': 'SHELL GAS STATION',
                'merchant': 'Shell',
                'date': '2024-01-14'
            }
        ]
        
        try:
            categorization = await ai_client.categorize_transactions(mock_transactions)
            print(f"   ✅ Transaction Categorization Complete")
            print(f"   - Processed: {categorization.processed_count}")
            print(f"   - Successful: {categorization.successful_count}")
            print(f"   - Processing Time: {categorization.processing_time_ms}ms")
            
        except Exception as e:
            print(f"   ❌ Transaction Categorization Failed: {str(e)}")
        
        # Test 4: Insights Generation
        print("\n4. Testing Insights Generation...")
        try:
            insights = await ai_client.generate_insights(mock_transaction_data, "spending")
            print(f"   ✅ Insights Generated")
            print(f"   - Type: {insights.get('type', 'Unknown')}")
            print(f"   - Insights Count: {len(insights.get('insights', []))}")
            
        except Exception as e:
            print(f"   ❌ Insights Generation Failed: {str(e)}")
        
        print("\n🎉 AI Client Integration Test Complete!")
        
    except Exception as e:
        print(f"❌ AI Integration Test Failed: {str(e)}")

async def test_mcp_client():
    """Test MCP client functionality"""
    try:
        from app.clients.mcp_client import get_mcp_client
        
        print("\n🔗 Testing MCP Client Integration...")
        
        # Get MCP client
        mcp_client = await get_mcp_client()
        
        # Test health check
        print("\n1. Testing MCP Health Check...")
        health = await mcp_client.health_check()
        print(f"   Status: {health.status}")
        
        # Test ping
        print("\n2. Testing MCP Connectivity...")
        ping_result = await mcp_client.ping()
        print(f"   Connectivity: {'✅ Connected' if ping_result else '❌ Failed'}")
        
        print("\n🔗 MCP Client Test Complete!")
        
    except Exception as e:
        print(f"❌ MCP Integration Test Failed: {str(e)}")

async def main():
    """Run all integration tests"""
    print("🏦 AI Banking Platform - Integration Tests")
    print("=" * 50)
    
    # Test MCP client
    await test_mcp_client()
    
    # Test AI client
    await test_ai_client()
    
    print("\n" + "=" * 50)
    print("✅ All Tests Complete!")
    print("\n💡 To enable AI features:")
    print("   1. Set GEMINI_API_KEY in your .env file")
    print("   2. Ensure MCP server endpoints are accessible")
    print("   3. Run: python test_ai_integration.py")

if __name__ == "__main__":
    asyncio.run(main())