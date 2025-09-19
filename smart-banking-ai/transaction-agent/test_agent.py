#!/usr/bin/env python3
"""
Test script for Transaction Intelligence Agent
Demonstrates AI-powered transaction categorization and financial insights
"""
import asyncio
import json
import os
import sys
from typing import Dict, Any

# Add src to path
sys.path.insert(0, 'src')

# Test data - simulate Bank of Anthos transactions
SAMPLE_TRANSACTIONS = [
    {
        "transaction_id": "tx_001",
        "from_account": "acc_123",
        "to_account": "merchant_001",
        "amount": 85.50,
        "timestamp": "2024-01-15T10:30:00Z",
        "description": "STARBUCKS STORE #1234 NEW YORK NY"
    },
    {
        "transaction_id": "tx_002", 
        "from_account": "acc_123",
        "to_account": "merchant_002",
        "amount": 156.78,
        "timestamp": "2024-01-14T14:22:00Z",
        "description": "WHOLE FOODS MARKET #567 SAN FRANCISCO CA"
    },
    {
        "transaction_id": "tx_003",
        "from_account": "acc_123",
        "to_account": "merchant_003",
        "amount": 45.00,
        "timestamp": "2024-01-14T09:15:00Z",
        "description": "UBER RIDE 01/14"
    },
    {
        "transaction_id": "tx_004",
        "from_account": "acc_123", 
        "to_account": "merchant_004",
        "amount": 89.99,
        "timestamp": "2024-01-13T16:45:00Z",
        "description": "AMAZON.COM AMZN.COM/BILL WA"
    },
    {
        "transaction_id": "tx_005",
        "from_account": "acc_123",
        "to_account": "merchant_005", 
        "amount": 125.00,
        "timestamp": "2024-01-12T12:00:00Z",
        "description": "PACIFIC GAS & ELECTRIC MONTHLY BILL"
    }
]

SAMPLE_USER_PROFILE = {
    "user_id": "acc_123",
    "username": "testuser",
    "firstname": "John",
    "lastname": "Doe",
    "birthday": "1990-05-15",
    "timezone": "America/Los_Angeles"
}


async def test_gemini_categorization():
    """Test Gemini AI categorization with sample data"""
    print("🤖 Testing Gemini AI Transaction Categorization")
    print("=" * 60)
    
    # Check if Gemini API key is available
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ GEMINI_API_KEY environment variable not set")
        print("   Set it with: export GEMINI_API_KEY=your-api-key")
        print("   Get your key from: https://makersuite.google.com/app/apikey")
        return False
    
    try:
        # Import and test Gemini client
        from gemini_client import GeminiClient
        
        config = {
            'model_name': 'gemini-1.5-flash',
            'temperature': 0.3,
            'max_tokens': 1000
        }
        
        categories = [
            "Food & Dining", "Groceries", "Shopping & Retail", 
            "Transportation & Gas", "Bills & Utilities", 
            "Healthcare & Medical", "Entertainment & Recreation",
            "Travel & Lodging", "Education", "Professional Services",
            "Income & Salary", "Transfers & Payments", "ATM & Banking", "Other"
        ]
        
        gemini_client = GeminiClient(config, api_key)
        print(f"✅ Gemini client initialized with model: {config['model_name']}")
        
        # Test categorization on sample transactions
        print(f"\\n🧪 Testing on {len(SAMPLE_TRANSACTIONS)} sample transactions...")
        
        for i, transaction in enumerate(SAMPLE_TRANSACTIONS, 1):
            print(f"\\nTransaction {i}: {transaction['description']}")
            print(f"Amount: ${transaction['amount']}")
            
            try:
                # Get AI categorization
                category_result = await gemini_client.categorize_transaction(
                    transaction, categories
                )
                
                print(f"🏷️  Category: {category_result.category}")
                print(f"🎯 Confidence: {category_result.confidence:.2f}")
                print(f"💭 Reasoning: {category_result.reasoning}")
                
            except Exception as e:
                print(f"❌ Error categorizing: {e}")
        
        print(f"\\n🎉 Categorization test completed successfully!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   Install dependencies: pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


async def test_spending_insights():
    """Test spending pattern analysis"""
    print("\\n📊 Testing Spending Pattern Analysis")
    print("=" * 60)
    
    try:
        from gemini_client import GeminiClient
        
        config = {
            'model_name': 'gemini-1.5-flash',
            'temperature': 0.3,
            'max_tokens': 1000
        }
        
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            print("❌ GEMINI_API_KEY required for insights test")
            return False
        
        gemini_client = GeminiClient(config, api_key)
        
        # Add categories to sample transactions
        categorized_transactions = SAMPLE_TRANSACTIONS.copy()
        categories = ["Food & Dining", "Groceries", "Shopping & Retail", "Transportation & Gas", "Bills & Utilities"]
        
        for i, tx in enumerate(categorized_transactions):
            tx['category'] = categories[i % len(categories)]
        
        print(f"🧠 Analyzing spending patterns for {len(categorized_transactions)} transactions...")
        
        insights = await gemini_client.analyze_spending_patterns(
            categorized_transactions, SAMPLE_USER_PROFILE
        )
        
        print(f"\\n💡 Generated {len(insights)} insights:")
        for i, insight in enumerate(insights, 1):
            impact_icon = "📈" if insight.impact == "positive" else "📉" if insight.impact == "negative" else "📊"
            actionable_icon = "✅" if insight.actionable else "ℹ️"
            
            print(f"\\n{i}. {impact_icon} {insight.title}")
            print(f"   Type: {insight.insight_type}")
            print(f"   Description: {insight.description}")
            print(f"   Impact: {insight.impact}")
            print(f"   Actionable: {actionable_icon} {insight.actionable}")
        
        print(f"\\n🎉 Insights analysis test completed!")
        return True
        
    except Exception as e:
        print(f"❌ Insights test failed: {e}")
        return False


async def test_budget_recommendations():
    """Test budget recommendations"""
    print("\\n💰 Testing Budget Recommendations")  
    print("=" * 60)
    
    try:
        from gemini_client import GeminiClient
        
        config = {
            'model_name': 'gemini-1.5-flash',
            'temperature': 0.3,
            'max_tokens': 1000
        }
        
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            print("❌ GEMINI_API_KEY required for budget test")
            return False
        
        gemini_client = GeminiClient(config, api_key)
        
        # Create spending analysis data
        spending_analysis = {
            'category_totals': {
                'Food & Dining': 85.50,
                'Groceries': 156.78, 
                'Transportation & Gas': 45.00,
                'Shopping & Retail': 89.99,
                'Bills & Utilities': 125.00
            },
            'total_spending': 502.27,
            'transaction_count': 5
        }
        
        print(f"💡 Generating budget recommendations based on spending analysis...")
        
        recommendations = await gemini_client.generate_budget_recommendations(
            spending_analysis
        )
        
        print(f"\\n📋 Generated {len(recommendations)} budget recommendations:")
        for i, rec in enumerate(recommendations, 1):
            change = rec.get('change_amount', 0)
            if change is None:
                change = 0
            
            change_icon = "📉" if change < 0 else "📈" if change > 0 else "➡️"
            
            print(f"\\n{i}. {rec.get('category', 'Unknown Category')}")
            print(f"   Current: ${rec.get('current_spending', 0):.2f}")
            print(f"   Recommended: ${rec.get('recommended_budget', 0):.2f}")
            change_pct = rec.get('change_percentage', 0)
            if change_pct is None:
                change_pct = 0
            print(f"   Change: {change_icon} ${float(change):.2f} ({float(change_pct):.1f}%)")
            print(f"   Reasoning: {rec.get('reasoning', 'No reasoning provided')}")
            
            tips = rec.get('tips', [])
            if tips:
                print(f"   Tips:")
                for tip in tips:
                    print(f"     • {tip}")
        
        print(f"\\n🎉 Budget recommendations test completed!")
        return True
        
    except Exception as e:
        print(f"❌ Budget test failed: {e}")
        return False


async def main():
    """Main test function"""
    print("🏦 Transaction Intelligence Agent - AI Test Suite")
    print("=" * 70)
    print("Testing Google Gemini AI integration for banking intelligence")
    print()
    
    # Check environment
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("⚠️  GEMINI_API_KEY not found in environment")
        print("   This is required for AI functionality.")
        print("   You can run tests in demo mode, but AI features won't work.")
        print()
        demo_mode = input("Continue in demo mode? (y/n): ").lower().strip()
        if demo_mode != 'y':
            print("\\nTo get your Gemini API key:")
            print("1. Visit: https://makersuite.google.com/app/apikey") 
            print("2. Create a new API key")
            print("3. Export it: export GEMINI_API_KEY=your-api-key-here")
            return
    
    results = []
    
    # Run tests
    print("🚀 Starting AI functionality tests...")
    
    # Test 1: Gemini categorization
    try:
        result = await test_gemini_categorization()
        results.append(("Transaction Categorization", result))
    except Exception as e:
        print(f"❌ Categorization test crashed: {e}")
        results.append(("Transaction Categorization", False))
    
    # Test 2: Spending insights
    try:
        result = await test_spending_insights()
        results.append(("Spending Insights", result))
    except Exception as e:
        print(f"❌ Insights test crashed: {e}")
        results.append(("Spending Insights", False))
    
    # Test 3: Budget recommendations
    try:
        result = await test_budget_recommendations()
        results.append(("Budget Recommendations", result))
    except Exception as e:
        print(f"❌ Budget test crashed: {e}")
        results.append(("Budget Recommendations", False))
    
    # Summary
    print("\\n\\n📊 Test Results Summary")
    print("=" * 40)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\\nOverall: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("\\n🎉 All tests passed! Your Transaction Intelligence Agent is ready!")
        print("\\n🚀 Next steps:")
        print("1. Start the MCP server: cd ../mcp-server && python src/mcp_server.py")
        print("2. Start the agent API: python src/agent_api.py")
        print("3. Test with curl or visit http://localhost:8000/docs")
    else:
        print(f"\\n⚠️  {len(results) - passed} test(s) failed. Check error messages above.")
        if not api_key:
            print("\\n💡 Most failures are likely due to missing GEMINI_API_KEY")


if __name__ == "__main__":
    asyncio.run(main())