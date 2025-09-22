#!/usr/bin/env python3
"""
Direct Synthetic Data Generator for Bank of Anthos
Creates rich transaction data for immediate integration with insights dashboard
"""

import json
import random
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
import asyncio
import aiohttp

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
AI_AGENT_URL = "http://34.46.157.136"
DEMO_USERNAME = "demo"

class DirectSyntheticDataGenerator:
    def __init__(self):
        self.session = None
        
        # Enhanced realistic transaction data
        self.transaction_patterns = {
            "Food & Dining": {
                "merchants": [
                    {"name": "Starbucks Downtown", "avg": 8.50, "freq": 0.8},
                    {"name": "McDonald's Main St", "avg": 12.75, "freq": 0.7},
                    {"name": "Olive Garden Mall", "avg": 45.00, "freq": 0.2},
                    {"name": "Local Pizza Co", "avg": 23.50, "freq": 0.4},
                    {"name": "Chipotle Express", "avg": 14.25, "freq": 0.6},
                    {"name": "Fine Dining Bistro", "avg": 125.00, "freq": 0.1},
                    {"name": "Subway Office", "avg": 9.75, "freq": 0.5},
                    {"name": "Thai Garden", "avg": 32.80, "freq": 0.3}
                ],
                "weight": 30
            },
            "Groceries": {
                "merchants": [
                    {"name": "Whole Foods Market", "avg": 87.50, "freq": 0.4},
                    {"name": "Safeway Neighborhood", "avg": 65.25, "freq": 0.6},
                    {"name": "Trader Joe's", "avg": 42.75, "freq": 0.5},
                    {"name": "Costco Wholesale", "avg": 156.80, "freq": 0.2},
                    {"name": "Target Grocery", "avg": 73.40, "freq": 0.4},
                    {"name": "Farmers Market", "avg": 34.60, "freq": 0.3}
                ],
                "weight": 20
            },
            "Transportation": {
                "merchants": [
                    {"name": "Shell Gas Station", "avg": 52.00, "freq": 0.3},
                    {"name": "Uber", "avg": 18.75, "freq": 0.7},
                    {"name": "Metro Transit", "avg": 3.25, "freq": 0.9},
                    {"name": "Airport Parking", "avg": 45.00, "freq": 0.1},
                    {"name": "Chevron Downtown", "avg": 48.50, "freq": 0.3},
                    {"name": "Lyft", "avg": 22.30, "freq": 0.6},
                    {"name": "Car Wash Express", "avg": 15.00, "freq": 0.2}
                ],
                "weight": 15
            },
            "Shopping": {
                "merchants": [
                    {"name": "Amazon", "avg": 67.30, "freq": 0.8},
                    {"name": "Target", "avg": 84.25, "freq": 0.5},
                    {"name": "Best Buy Electronics", "avg": 234.00, "freq": 0.2},
                    {"name": "Macy's Department", "avg": 95.60, "freq": 0.3},
                    {"name": "Home Depot", "avg": 127.80, "freq": 0.2},
                    {"name": "CVS Pharmacy", "avg": 24.50, "freq": 0.4},
                    {"name": "Nike Store", "avg": 78.90, "freq": 0.2}
                ],
                "weight": 20
            },
            "Entertainment": {
                "merchants": [
                    {"name": "Netflix Subscription", "avg": 15.99, "freq": 0.1},
                    {"name": "AMC Theaters", "avg": 28.50, "freq": 0.3},
                    {"name": "Spotify Premium", "avg": 9.99, "freq": 0.1},
                    {"name": "Concert Hall", "avg": 125.00, "freq": 0.1},
                    {"name": "Bowling Alley", "avg": 45.75, "freq": 0.2},
                    {"name": "Gaming Store", "avg": 59.99, "freq": 0.2}
                ],
                "weight": 8
            },
            "Healthcare": {
                "merchants": [
                    {"name": "Dr. Smith Medical", "avg": 75.00, "freq": 0.1},
                    {"name": "Walgreens Pharmacy", "avg": 28.40, "freq": 0.3},
                    {"name": "Dental Care Plus", "avg": 150.00, "freq": 0.1},
                    {"name": "Vision Center", "avg": 89.50, "freq": 0.1},
                    {"name": "CVS Health", "avg": 18.75, "freq": 0.4}
                ],
                "weight": 4
            },
            "Utilities": {
                "merchants": [
                    {"name": "PG&E Electric", "avg": 125.67, "freq": 0.1},
                    {"name": "Comcast Internet", "avg": 89.99, "freq": 0.1},
                    {"name": "Verizon Mobile", "avg": 78.50, "freq": 0.1},
                    {"name": "Water District", "avg": 45.25, "freq": 0.1}
                ],
                "weight": 3
            }
        }
        
        # Income patterns
        self.income_patterns = [
            {"name": "Salary Direct Deposit", "avg": 3500.00, "freq": 0.5},
            {"name": "Freelance Payment", "avg": 750.00, "freq": 0.3},
            {"name": "Investment Dividend", "avg": 125.50, "freq": 0.2},
            {"name": "Cash Back Reward", "avg": 45.75, "freq": 0.4}
        ]

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    def generate_ai_insights(self, amount: float, merchant: str, category: str) -> Dict[str, Any]:
        """Generate AI-enhanced insights for each transaction"""
        
        # Smart tags based on transaction characteristics
        tags = []
        if amount > 100:
            tags.append("high-value")
        if amount < 10:
            tags.append("micro-purchase")
        if "Online" in merchant or "Amazon" in merchant:
            tags.append("digital")
        if category == "Food & Dining":
            tags.append("dining-out" if amount > 30 else "quick-meal")
        elif category == "Groceries":
            tags.append("bulk-shopping" if amount > 100 else "essential")
        elif category == "Transportation":
            tags.append("mobility")
        elif category == "Entertainment":
            tags.append("leisure")
        
        # AI-generated insights based on spending patterns
        insights_templates = {
            "Food & Dining": [
                f"Dining frequency at {merchant} indicates regular dining preferences",
                f"${amount:.0f} spending aligns with typical {merchant} pricing",
                f"Meal expense suggests structured eating habits"
            ],
            "Groceries": [
                f"Essential spending of ${amount:.0f} shows planned grocery budgeting",
                f"Shopping at {merchant} indicates quality-conscious purchasing",
                f"Grocery amount suggests household size optimization"
            ],
            "Transportation": [
                f"Mobility expense of ${amount:.0f} reflects urban lifestyle needs",
                f"Regular {merchant} usage shows consistent transport patterns",
                f"Transportation costs are within normal city spending ranges"
            ],
            "Shopping": [
                f"Discretionary purchase of ${amount:.0f} at {merchant}",
                f"Shopping behavior indicates selective product choices",
                f"Retail spending pattern shows considered purchasing decisions"
            ],
            "Entertainment": [
                f"Entertainment spending of ${amount:.0f} reflects leisure priorities",
                f"Investment in entertainment shows work-life balance awareness",
                f"Leisure expenses within reasonable recreational budget"
            ],
            "Healthcare": [
                f"Health investment of ${amount:.0f} shows preventive care focus",
                f"Healthcare spending indicates proactive wellness management",
                f"Medical expenses demonstrate health-conscious financial planning"
            ],
            "Utilities": [
                f"Essential service payment of ${amount:.0f} to {merchant}",
                f"Utility expenses reflect consistent household management",
                f"Infrastructure costs are within standard residential range"
            ]
        }
        
        # Financial tips based on category
        tips_templates = {
            "Food & Dining": [
                "Consider setting a weekly dining budget for better expense tracking",
                "Look for loyalty programs at frequently visited restaurants",
                "Try meal planning to optimize dining and home cooking balance"
            ],
            "Groceries": [
                "Use store loyalty cards for additional grocery savings",
                "Plan weekly meals to reduce food waste and optimize spending",
                "Compare prices across stores for better budget management"
            ],
            "Transportation": [
                "Track fuel efficiency and compare transportation options",
                "Consider public transport for routine trips to reduce costs",
                "Combine errands to minimize overall transportation expenses"
            ],
            "Shopping": [
                "Wait 24 hours before non-essential purchases for better decisions",
                "Compare prices online before buying for best deals",
                "Set monthly discretionary spending limits for financial control"
            ],
            "Entertainment": [
                "Balance entertainment costs with savings goals",
                "Look for group discounts or membership benefits",
                "Track entertainment spending monthly to optimize leisure budget"
            ],
            "Healthcare": [
                "Maintain health savings for unexpected medical expenses",
                "Use preventive care to avoid larger healthcare costs",
                "Review insurance coverage to optimize healthcare spending"
            ],
            "Utilities": [
                "Monitor usage patterns to optimize utility costs",
                "Consider energy-efficient options to reduce monthly bills",
                "Set up autopay to avoid late fees on essential services"
            ]
        }
        
        insight = random.choice(insights_templates.get(category, ["Regular transaction observed"]))
        tip = random.choice(tips_templates.get(category, ["Track spending patterns for better financial planning"]))
        
        return {
            "tags": tags[:3],  # Limit to 3 most relevant tags
            "insight": insight,
            "tip": tip,
            "confidence_score": round(random.uniform(0.85, 0.98), 2),
            "spending_category": category,
            "risk_level": "low" if amount < 200 else "medium" if amount < 500 else "high"
        }

    def generate_transaction_dates(self, num_transactions: int) -> List[datetime]:
        """Generate realistic transaction timestamps over past 3 months"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)
        
        dates = []
        for i in range(num_transactions):
            # Weight towards recent dates using beta distribution
            days_back = int(random.betavariate(2, 5) * 90)
            transaction_date = end_date - timedelta(days=days_back)
            
            # Add realistic time patterns
            if random.random() < 0.7:  # 70% during business hours
                hour = random.randint(9, 18)
            else:  # 30% during off hours
                hour = random.randint(19, 23)
                
            minute = random.randint(0, 59)
            transaction_date = transaction_date.replace(hour=hour, minute=minute, second=0, microsecond=0)
            dates.append(transaction_date)
            
        return sorted(dates)

    async def generate_enhanced_transactions(self, num_transactions: int = 186) -> List[Dict[str, Any]]:
        """Generate enhanced synthetic transactions with AI insights"""
        logger.info(f"🎯 Generating {num_transactions} AI-enhanced transactions...")
        
        dates = self.generate_transaction_dates(num_transactions)
        transactions = []
        
        # Generate income transactions (~5% of total)
        income_count = max(3, num_transactions // 20)
        for i in range(income_count):
            income_data = random.choice(self.income_patterns)
            amount = income_data["avg"] * random.uniform(0.9, 1.1)
            date = random.choice(dates)
            
            ai_insights = self.generate_ai_insights(amount, income_data["name"], "Income")
            
            transaction = {
                "transaction_id": f"inc_{i+1:03d}_{date.strftime('%Y%m%d')}",
                "amount": round(amount, 2),
                "description": f"Income from {income_data['name']}",
                "merchant": income_data["name"],
                "category": "Income",
                "subcategory": "Salary" if "Salary" in income_data["name"] else "Other Income",
                "date": date.isoformat(),
                "transaction_type": "credit",
                "payment_method": "Direct Deposit",
                "location": "San Francisco, CA",
                "status": "completed",
                "ai_enhanced": True,
                "ai_insights": ai_insights,
                "metadata": {
                    "generated": True,
                    "synthetic": True,
                    "quality": "high"
                }
            }
            transactions.append(transaction)
        
        # Generate expense transactions
        remaining_transactions = num_transactions - len(transactions)
        expense_dates = [d for d in dates if d not in [t["date"] for t in transactions]]
        
        for i in range(remaining_transactions):
            # Select category based on weights
            categories = list(self.transaction_patterns.keys())
            weights = [self.transaction_patterns[cat]["weight"] for cat in categories]
            selected_category = random.choices(categories, weights=weights)[0]
            
            # Select merchant from category
            merchants = self.transaction_patterns[selected_category]["merchants"]
            merchant_data = random.choice(merchants)
            
            # Generate realistic amount with variation
            base_amount = merchant_data["avg"]
            variation = random.uniform(0.7, 1.4)  # ±40% variation
            amount = round(base_amount * variation, 2)
            
            # Occasional large purchases
            if random.random() < 0.05:  # 5% chance
                amount *= random.uniform(2, 3)
            
            date = expense_dates[i] if i < len(expense_dates) else random.choice(dates)
            
            ai_insights = self.generate_ai_insights(amount, merchant_data["name"], selected_category)
            
            # Payment method distribution
            payment_methods = ["Debit Card", "Credit Card", "Cash", "Mobile Payment"]
            payment_weights = [40, 35, 15, 10]
            payment_method = random.choices(payment_methods, weights=payment_weights)[0]
            
            transaction = {
                "transaction_id": f"exp_{i+1:03d}_{date.strftime('%Y%m%d')}",
                "amount": -round(amount, 2),  # Negative for expenses
                "description": f"Purchase at {merchant_data['name']}",
                "merchant": merchant_data["name"],
                "category": selected_category,
                "subcategory": self.get_subcategory(selected_category, merchant_data["name"]),
                "date": date.isoformat(),
                "transaction_type": "debit",
                "payment_method": payment_method,
                "location": "San Francisco, CA",
                "status": "completed",
                "ai_enhanced": True,
                "ai_insights": ai_insights,
                "metadata": {
                    "generated": True,
                    "synthetic": True,
                    "quality": "high",
                    "merchant_frequency": merchant_data["freq"]
                }
            }
            transactions.append(transaction)
        
        logger.info(f"✅ Generated {len(transactions)} transactions with AI insights")
        return transactions

    def get_subcategory(self, category: str, merchant: str) -> str:
        """Generate realistic subcategories"""
        subcategory_map = {
            "Food & Dining": {
                "Starbucks": "Coffee Shops",
                "McDonald": "Fast Food",
                "Olive Garden": "Restaurants",
                "Pizza": "Takeout",
                "Chipotle": "Fast Casual",
                "Bistro": "Fine Dining",
                "Subway": "Fast Food",
                "Thai": "Restaurants"
            },
            "Groceries": {
                "Whole Foods": "Organic Groceries",
                "Safeway": "Supermarkets",
                "Trader Joe": "Specialty Groceries",
                "Costco": "Warehouse Stores",
                "Target": "General Retail",
                "Farmers": "Local Markets"
            },
            "Transportation": {
                "Shell": "Gasoline",
                "Uber": "Rideshare",
                "Metro": "Public Transit",
                "Airport": "Parking",
                "Chevron": "Gasoline",
                "Lyft": "Rideshare",
                "Car Wash": "Vehicle Maintenance"
            }
        }
        
        subcategories = subcategory_map.get(category, {})
        for key, value in subcategories.items():
            if key.lower() in merchant.lower():
                return value
        
        return category  # Fallback to main category

    async def save_transactions_data(self, transactions: List[Dict[str, Any]]):
        """Save enhanced transactions data for insights dashboard"""
        
        # Create comprehensive data structure for insights
        enhanced_data = {
            "user": DEMO_USERNAME,
            "account_id": "1234567890",
            "data_version": "2.0",
            "generated_at": datetime.now().isoformat(),
            "transactions": transactions,
            "summary": {
                "total_transactions": len(transactions),
                "date_range": {
                    "start": min(t["date"] for t in transactions),
                    "end": max(t["date"] for t in transactions)
                },
                "categories": len(set(t["category"] for t in transactions)),
                "ai_enhanced_count": sum(1 for t in transactions if t.get("ai_enhanced")),
                "total_spending": sum(abs(t["amount"]) for t in transactions if t["amount"] < 0),
                "total_income": sum(t["amount"] for t in transactions if t["amount"] > 0),
                "net_flow": sum(t["amount"] for t in transactions)
            },
            "ai_analysis": {
                "spending_by_category": self.calculate_category_spending(transactions),
                "monthly_trends": self.calculate_monthly_trends(transactions),
                "merchant_frequency": self.calculate_merchant_frequency(transactions),
                "payment_method_distribution": self.calculate_payment_methods(transactions)
            }
        }
        
        # Save to file for inspection
        filename = f"enhanced_transaction_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump(enhanced_data, f, indent=2, default=str)
        
        logger.info(f"💾 Saved enhanced transaction data to {filename}")
        
        # Test AI agent integration
        await self.test_ai_integration(transactions[:10])  # Test with first 10 transactions
        
        return enhanced_data

    def calculate_category_spending(self, transactions: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate spending by category"""
        category_spending = {}
        for t in transactions:
            if t["amount"] < 0:  # Only expenses
                category = t["category"]
                category_spending[category] = category_spending.get(category, 0) + abs(t["amount"])
        return category_spending

    def calculate_monthly_trends(self, transactions: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
        """Calculate monthly spending trends"""
        monthly_data = {}
        for t in transactions:
            date = datetime.fromisoformat(t["date"])
            month_key = date.strftime("%Y-%m")
            
            if month_key not in monthly_data:
                monthly_data[month_key] = {"spending": 0, "income": 0, "transactions": 0}
            
            monthly_data[month_key]["transactions"] += 1
            if t["amount"] < 0:
                monthly_data[month_key]["spending"] += abs(t["amount"])
            else:
                monthly_data[month_key]["income"] += t["amount"]
                
        return monthly_data

    def calculate_merchant_frequency(self, transactions: List[Dict[str, Any]]) -> Dict[str, int]:
        """Calculate merchant transaction frequency"""
        merchant_freq = {}
        for t in transactions:
            merchant = t["merchant"]
            merchant_freq[merchant] = merchant_freq.get(merchant, 0) + 1
        return dict(sorted(merchant_freq.items(), key=lambda x: x[1], reverse=True)[:10])

    def calculate_payment_methods(self, transactions: List[Dict[str, Any]]) -> Dict[str, int]:
        """Calculate payment method distribution"""
        payment_methods = {}
        for t in transactions:
            method = t["payment_method"]
            payment_methods[method] = payment_methods.get(method, 0) + 1
        return payment_methods

    async def test_ai_integration(self, sample_transactions: List[Dict[str, Any]]):
        """Test AI agent integration with sample transactions"""
        logger.info("🤖 Testing AI agent integration...")
        
        try:
            # Test AI analysis endpoint
            test_payload = {
                "username": DEMO_USERNAME,
                "transactions": sample_transactions,
                "analysis_type": "enhanced_synthetic"
            }
            
            async with self.session.post(
                f"{AI_AGENT_URL}/agent/analyze",
                json=test_payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(f"✅ AI integration successful: {len(result.get('insights', []))} insights generated")
                else:
                    logger.warning(f"⚠️  AI integration test failed: HTTP {response.status}")
                    
        except Exception as e:
            logger.warning(f"⚠️  AI integration test error: {e}")

async def main():
    """Main function to generate enhanced synthetic data"""
    logger.info("🚀 Starting Direct Enhanced Synthetic Data Generation")
    
    async with DirectSyntheticDataGenerator() as generator:
        try:
            # Generate enhanced transactions
            num_transactions = random.randint(175, 200)
            logger.info(f"🎯 Target: {num_transactions} transactions")
            
            transactions = await generator.generate_enhanced_transactions(num_transactions)
            
            # Save and analyze data
            enhanced_data = await generator.save_transactions_data(transactions)
            
            # Display summary
            summary = enhanced_data["summary"]
            logger.info("🎯 Enhanced Synthetic Data Generation Complete!")
            logger.info("📊 Final Statistics:")
            logger.info(f"   - Total transactions: {summary['total_transactions']}")
            logger.info(f"   - AI-enhanced transactions: {summary['ai_enhanced_count']}")
            logger.info(f"   - Categories covered: {summary['categories']}")
            logger.info(f"   - Total spending: ${summary['total_spending']:.2f}")
            logger.info(f"   - Total income: ${summary['total_income']:.2f}")
            logger.info(f"   - Net cash flow: ${summary['net_flow']:.2f}")
            logger.info(f"   - Date range: {summary['date_range']['start'][:10]} to {summary['date_range']['end'][:10]}")
            
            logger.info("💡 Next Steps:")
            logger.info("   1. Review the generated JSON file for data quality")
            logger.info("   2. Test insights dashboard at http://34.63.229.205/insights")
            logger.info("   3. The AI agents will use this rich data for analysis")
            
        except Exception as e:
            logger.error(f"❌ Generation failed: {e}")
            raise

if __name__ == "__main__":
    asyncio.run(main())