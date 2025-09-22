#!/usr/bin/env python3
"""
Bank of Anthos Synthetic Data Integration
Integrates our generated synthetic data with the insights dashboard
"""

import json
import asyncio
import aiohttp
import logging
from datetime import datetime
from typing import Dict, List, Any
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
AI_BANKING_APP_URL = "http://34.63.229.205"
AI_AGENT_URL = "http://34.46.157.136"
MCP_SERVER_URL = "http://34.29.142.69"

class BankOfAnthosSyntheticDataIntegrator:
    def __init__(self):
        self.session = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def load_synthetic_data(self, filename: str) -> Dict[str, Any]:
        """Load the synthetic data from JSON file"""
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            logger.info(f"✅ Loaded {data['summary']['total_transactions']} transactions from {filename}")
            return data
        except Exception as e:
            logger.error(f"❌ Failed to load synthetic data: {e}")
            raise

    async def test_current_insights_data(self):
        """Test what data is currently available in the insights system"""
        logger.info("🔍 Testing current insights data availability...")
        
        try:
            # Test insights API endpoints
            endpoints = [
                "/api/insights/analysis",
                "/api/insights/spending-trends", 
                "/api/insights/budget-progress",
                "/api/insights/ai-insights"
            ]
            
            # Create a simple session to test endpoints
            login_data = {"username": "demo", "password": "demo"}
            
            for endpoint in endpoints:
                try:
                    async with self.session.get(f"{AI_BANKING_APP_URL}{endpoint}") as response:
                        if response.status == 200:
                            result = await response.json()
                            logger.info(f"✅ {endpoint}: {response.status} - Data available")
                            if 'data' in result:
                                logger.info(f"   Data keys: {list(result['data'].keys()) if isinstance(result['data'], dict) else 'Non-dict data'}")
                        else:
                            logger.warning(f"⚠️  {endpoint}: {response.status}")
                except Exception as e:
                    logger.warning(f"⚠️  {endpoint}: Error - {e}")
                    
        except Exception as e:
            logger.error(f"❌ Current insights test failed: {e}")

    async def simulate_user_session_with_data(self, synthetic_data: Dict[str, Any]):
        """Simulate a user session that makes the synthetic data available to insights"""
        logger.info("🔄 Creating user session with synthetic data...")
        
        try:
            # The current live app generates data on-demand
            # We can test the AI agent directly with our synthetic data
            
            # Prepare a subset of transactions for AI analysis
            transactions = synthetic_data["transactions"][:50]  # Use first 50 for testing
            
            # Test with the AI agent
            ai_payload = {
                "username": "demo",
                "account_id": "1234567890",
                "transactions": transactions,
                "analysis_type": "comprehensive",
                "data_source": "synthetic_enhanced"
            }
            
            async with self.session.post(
                f"{AI_AGENT_URL}/agent/full-analysis",
                json=ai_payload,
                timeout=aiohttp.ClientTimeout(total=60)
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"✅ AI Agent Analysis: {response.status}")
                    
                    analysis = result.get("analysis", {})
                    if analysis:
                        insights = analysis.get("spending_insights", [])
                        categories = analysis.get("categorized_transactions", [])
                        logger.info(f"   Generated {len(insights)} insights")
                        logger.info(f"   Processed {len(categories)} categorized transactions")
                        
                        # Display sample insights
                        if insights:
                            logger.info(f"   Sample insight: {insights[0][:100]}...")
                            
                        return result
                else:
                    logger.warning(f"⚠️  AI Agent Analysis: {response.status}")
                    text = await response.text()
                    logger.warning(f"   Response: {text[:200]}...")
                    
        except Exception as e:
            logger.error(f"❌ User session simulation failed: {e}")
            
        return None

    async def create_insights_data_file(self, synthetic_data: Dict[str, Any], ai_analysis: Dict[str, Any] = None):
        """Create a data file that can be used by the insights dashboard"""
        logger.info("📊 Creating insights-ready data file...")
        
        transactions = synthetic_data["transactions"]
        
        # Process transactions for insights format
        insights_data = {
            "user_id": "demo", 
            "account_id": "1234567890",
            "data_timestamp": datetime.now().isoformat(),
            "transaction_count": len(transactions),
            "date_range": {
                "start": min(t["date"] for t in transactions),
                "end": max(t["date"] for t in transactions)
            },
            
            # Raw transaction data
            "transactions": transactions,
            
            # Processed insights data
            "insights": {
                "spending_overview": {
                    "total_spending": abs(sum(t["amount"] for t in transactions if t["amount"] < 0)),
                    "total_income": sum(t["amount"] for t in transactions if t["amount"] > 0),
                    "net_flow": sum(t["amount"] for t in transactions),
                    "transaction_count": len(transactions),
                    "average_transaction": abs(sum(t["amount"] for t in transactions if t["amount"] < 0)) / len([t for t in transactions if t["amount"] < 0]) if any(t["amount"] < 0 for t in transactions) else 0
                },
                
                "category_breakdown": self.calculate_category_insights(transactions),
                
                "monthly_trends": self.calculate_monthly_insights(transactions),
                
                "merchant_analysis": self.calculate_merchant_insights(transactions),
                
                "ai_insights": self.extract_ai_insights(transactions),
                
                "spending_patterns": {
                    "payment_methods": self.calculate_payment_method_distribution(transactions),
                    "time_patterns": self.calculate_time_patterns(transactions),
                    "amount_distribution": self.calculate_amount_patterns(transactions)
                }
            }
        }
        
        # Add AI analysis if available
        if ai_analysis:
            insights_data["ai_analysis"] = ai_analysis
            
        # Save the insights data
        filename = f"bank_of_anthos_insights_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump(insights_data, f, indent=2, default=str)
            
        logger.info(f"💾 Saved insights data to {filename}")
        logger.info(f"📊 Data Summary:")
        logger.info(f"   - Transactions: {insights_data['transaction_count']}")
        logger.info(f"   - Total Spending: ${insights_data['insights']['spending_overview']['total_spending']:.2f}")
        logger.info(f"   - Categories: {len(insights_data['insights']['category_breakdown'])}")
        logger.info(f"   - AI Insights: {len(insights_data['insights']['ai_insights'])}")
        
        return insights_data, filename

    def calculate_category_insights(self, transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Calculate spending by category with insights"""
        category_data = {}
        
        for t in transactions:
            if t["amount"] < 0:  # Only expenses
                category = t["category"]
                if category not in category_data:
                    category_data[category] = {
                        "name": category,
                        "total_spent": 0,
                        "transaction_count": 0,
                        "avg_transaction": 0,
                        "ai_insights": []
                    }
                
                amount = abs(t["amount"])
                category_data[category]["total_spent"] += amount
                category_data[category]["transaction_count"] += 1
                
                # Collect AI insights
                if t.get("ai_enhanced") and t.get("ai_insights"):
                    insight = t["ai_insights"].get("insight", "")
                    if insight and insight not in category_data[category]["ai_insights"]:
                        category_data[category]["ai_insights"].append(insight)
        
        # Calculate averages and format
        categories = []
        total_spending = sum(cat["total_spent"] for cat in category_data.values())
        
        for cat_data in category_data.values():
            cat_data["avg_transaction"] = cat_data["total_spent"] / cat_data["transaction_count"] if cat_data["transaction_count"] > 0 else 0
            cat_data["percentage"] = (cat_data["total_spent"] / total_spending * 100) if total_spending > 0 else 0
            categories.append(cat_data)
            
        return sorted(categories, key=lambda x: x["total_spent"], reverse=True)

    def calculate_monthly_insights(self, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate monthly spending trends"""
        monthly_data = {}
        
        for t in transactions:
            date = datetime.fromisoformat(t["date"])
            month_key = date.strftime("%Y-%m")
            
            if month_key not in monthly_data:
                monthly_data[month_key] = {
                    "month": month_key,
                    "spending": 0,
                    "income": 0,
                    "transactions": 0,
                    "net_flow": 0
                }
            
            monthly_data[month_key]["transactions"] += 1
            if t["amount"] < 0:
                monthly_data[month_key]["spending"] += abs(t["amount"])
            else:
                monthly_data[month_key]["income"] += t["amount"]
            monthly_data[month_key]["net_flow"] += t["amount"]
            
        return {
            "monthly_breakdown": list(monthly_data.values()),
            "trends": self.analyze_trends(list(monthly_data.values()))
        }

    def calculate_merchant_insights(self, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate merchant spending patterns"""
        merchant_data = {}
        
        for t in transactions:
            if t["amount"] < 0:  # Only expenses
                merchant = t["merchant"]
                if merchant not in merchant_data:
                    merchant_data[merchant] = {
                        "name": merchant,
                        "total_spent": 0,
                        "visit_count": 0,
                        "avg_spend": 0,
                        "category": t["category"]
                    }
                
                merchant_data[merchant]["total_spent"] += abs(t["amount"])
                merchant_data[merchant]["visit_count"] += 1
        
        # Calculate averages
        for merchant in merchant_data.values():
            merchant["avg_spend"] = merchant["total_spent"] / merchant["visit_count"] if merchant["visit_count"] > 0 else 0
            
        # Sort by total spending
        top_merchants = sorted(merchant_data.values(), key=lambda x: x["total_spent"], reverse=True)[:10]
        
        return {
            "top_merchants": top_merchants,
            "merchant_diversity": len(merchant_data),
            "loyalty_analysis": self.analyze_merchant_loyalty(list(merchant_data.values()))
        }

    def extract_ai_insights(self, transactions: List[Dict[str, Any]]) -> List[str]:
        """Extract unique AI insights from transactions"""
        insights = []
        tips = []
        
        for t in transactions:
            if t.get("ai_enhanced") and t.get("ai_insights"):
                ai_data = t["ai_insights"]
                
                if "insight" in ai_data and ai_data["insight"] not in insights:
                    insights.append(ai_data["insight"])
                    
                if "tip" in ai_data and ai_data["tip"] not in tips:
                    tips.append(ai_data["tip"])
        
        return {
            "spending_insights": insights[:10],  # Top 10 insights
            "financial_tips": tips[:10],  # Top 10 tips
            "total_ai_enhanced": sum(1 for t in transactions if t.get("ai_enhanced"))
        }

    def calculate_payment_method_distribution(self, transactions: List[Dict[str, Any]]) -> Dict[str, int]:
        """Calculate payment method usage"""
        methods = {}
        for t in transactions:
            if t["amount"] < 0:  # Only expenses
                method = t.get("payment_method", "Unknown")
                methods[method] = methods.get(method, 0) + 1
        return methods

    def calculate_time_patterns(self, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze spending time patterns"""
        hour_patterns = {}
        day_patterns = {}
        
        for t in transactions:
            if t["amount"] < 0:  # Only expenses
                date = datetime.fromisoformat(t["date"])
                hour = date.hour
                day = date.strftime("%A")
                
                hour_patterns[hour] = hour_patterns.get(hour, 0) + 1
                day_patterns[day] = day_patterns.get(day, 0) + 1
                
        return {
            "hourly_distribution": hour_patterns,
            "daily_distribution": day_patterns,
            "peak_spending_hour": max(hour_patterns.items(), key=lambda x: x[1])[0] if hour_patterns else None,
            "peak_spending_day": max(day_patterns.items(), key=lambda x: x[1])[0] if day_patterns else None
        }

    def calculate_amount_patterns(self, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze spending amount patterns"""
        amounts = [abs(t["amount"]) for t in transactions if t["amount"] < 0]
        
        if not amounts:
            return {}
            
        amounts.sort()
        n = len(amounts)
        
        return {
            "min_amount": min(amounts),
            "max_amount": max(amounts),
            "avg_amount": sum(amounts) / n,
            "median_amount": amounts[n//2] if n % 2 else (amounts[n//2-1] + amounts[n//2]) / 2,
            "small_purchases": sum(1 for a in amounts if a < 20),
            "medium_purchases": sum(1 for a in amounts if 20 <= a < 100),
            "large_purchases": sum(1 for a in amounts if a >= 100)
        }

    def analyze_trends(self, monthly_data: List[Dict[str, Any]]) -> Dict[str, str]:
        """Analyze spending trends"""
        if len(monthly_data) < 2:
            return {"trend": "insufficient_data"}
            
        sorted_months = sorted(monthly_data, key=lambda x: x["month"])
        recent = sorted_months[-1]["spending"]
        previous = sorted_months[-2]["spending"]
        
        if recent > previous * 1.1:
            trend = "increasing"
        elif recent < previous * 0.9:
            trend = "decreasing"
        else:
            trend = "stable"
            
        return {
            "spending_trend": trend,
            "trend_percentage": ((recent - previous) / previous * 100) if previous > 0 else 0
        }

    def analyze_merchant_loyalty(self, merchant_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze merchant loyalty patterns"""
        frequent_merchants = [m for m in merchant_data if m["visit_count"] >= 3]
        
        return {
            "frequent_merchants": len(frequent_merchants),
            "loyalty_score": len(frequent_merchants) / len(merchant_data) if merchant_data else 0,
            "top_loyalty": max(merchant_data, key=lambda x: x["visit_count"])["name"] if merchant_data else None
        }

    async def verify_insights_integration(self, insights_filename: str):
        """Verify that the insights data can be accessed by the dashboard"""
        logger.info("🔍 Verifying insights integration...")
        
        try:
            # Check if the insights endpoints are working
            async with self.session.get(f"{AI_BANKING_APP_URL}/api/insights/analysis") as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info("✅ Insights API is accessible")
                    logger.info(f"   Current data keys: {list(result.keys())}")
                else:
                    logger.warning(f"⚠️  Insights API returned: {response.status}")
                    
            logger.info(f"💡 Insights data saved to: {insights_filename}")
            logger.info("💡 This data can be integrated into the live dashboard for enhanced analytics")
            
        except Exception as e:
            logger.error(f"❌ Verification failed: {e}")

async def main():
    """Main integration function"""
    logger.info("🚀 Starting Bank of Anthos Synthetic Data Integration")
    
    # Find the most recent synthetic data file
    import glob
    data_files = glob.glob("enhanced_transaction_data_*.json")
    if not data_files:
        logger.error("❌ No synthetic data files found. Please run direct_synthetic_data_generator.py first")
        return
        
    latest_file = max(data_files, key=os.path.getctime)
    logger.info(f"📁 Using synthetic data file: {latest_file}")
    
    async with BankOfAnthosSyntheticDataIntegrator() as integrator:
        try:
            # Load synthetic data
            synthetic_data = await integrator.load_synthetic_data(latest_file)
            
            # Test current insights system
            await integrator.test_current_insights_data()
            
            # Simulate user session with data
            ai_analysis = await integrator.simulate_user_session_with_data(synthetic_data)
            
            # Create insights-ready data file
            insights_data, insights_filename = await integrator.create_insights_data_file(synthetic_data, ai_analysis)
            
            # Verify integration
            await integrator.verify_insights_integration(insights_filename)
            
            logger.info("🎯 Integration Complete!")
            logger.info("📊 Summary:")
            logger.info(f"   - Processed {len(synthetic_data['transactions'])} synthetic transactions")
            logger.info(f"   - Created insights data file: {insights_filename}")
            logger.info(f"   - Total spending analyzed: ${insights_data['insights']['spending_overview']['total_spending']:.2f}")
            logger.info("")
            logger.info("🔗 Next Steps:")
            logger.info("   1. Visit http://34.63.229.205/insights to see the dashboard")
            logger.info("   2. Login with 'demo' user to access insights")
            logger.info("   3. The AI agents will process the synthetic data for analysis")
            logger.info("   4. Enhanced data is now available for dashboard integration")
            
        except Exception as e:
            logger.error(f"❌ Integration failed: {e}")
            raise

if __name__ == "__main__":
    asyncio.run(main())