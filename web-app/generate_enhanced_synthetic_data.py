#!/usr/bin/env python3
"""
Enhanced Synthetic Data Generator for Bank of Anthos
Generates 150-200 realistic transactions with Gemini AI integration
"""

import asyncio
import aiohttp
import json
import random
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://34.29.142.69")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "your-gemini-api-key")  # Set this environment variable
AI_AGENT_URL = os.getenv("AI_AGENT_URL", "http://34.46.157.136")
DEMO_USERNAME = "demo"
DEMO_ACCOUNT_ID = "1234567890"

@dataclass
class TransactionData:
    amount: float
    description: str
    merchant: str
    category: str
    date: datetime
    location: str
    payment_method: str
    ai_tags: List[str]
    ai_insights: str
    transaction_type: str  # debit/credit

class EnhancedSyntheticDataGenerator:
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Enhanced merchant data with realistic patterns
        self.merchants_data = {
            "Food & Dining": [
                {"name": "Starbucks", "location": "Downtown", "avg_amount": 8.50, "frequency": "high"},
                {"name": "McDonald's", "location": "Main St", "avg_amount": 12.75, "frequency": "high"},
                {"name": "Olive Garden", "location": "Mall District", "avg_amount": 45.00, "frequency": "medium"},
                {"name": "Local Pizza Co", "location": "University Ave", "avg_amount": 23.50, "frequency": "medium"},
                {"name": "Chipotle", "location": "Downtown", "avg_amount": 14.25, "frequency": "high"},
                {"name": "The Cheesecake Factory", "location": "Uptown", "avg_amount": 67.80, "frequency": "low"},
                {"name": "Subway", "location": "Office Building", "avg_amount": 9.75, "frequency": "high"},
                {"name": "Fine Dining Bistro", "location": "Historic District", "avg_amount": 125.00, "frequency": "low"}
            ],
            "Groceries": [
                {"name": "Whole Foods Market", "location": "Organic Plaza", "avg_amount": 87.50, "frequency": "medium"},
                {"name": "Safeway", "location": "Neighborhood Center", "avg_amount": 65.25, "frequency": "high"},
                {"name": "Trader Joe's", "location": "Shopping Center", "avg_amount": 42.75, "frequency": "medium"},
                {"name": "Costco Wholesale", "location": "Warehouse District", "avg_amount": 156.80, "frequency": "low"},
                {"name": "Target Grocery", "location": "Retail Park", "avg_amount": 73.40, "frequency": "medium"},
                {"name": "Local Market", "location": "Farmers Market", "avg_amount": 34.60, "frequency": "medium"}
            ],
            "Transportation": [
                {"name": "Shell Gas Station", "location": "Highway 101", "avg_amount": 52.00, "frequency": "medium"},
                {"name": "Uber", "location": "City Wide", "avg_amount": 18.75, "frequency": "high"},
                {"name": "Metro Transit", "location": "Public Transport", "avg_amount": 3.25, "frequency": "high"},
                {"name": "Airport Parking", "location": "SFO", "avg_amount": 45.00, "frequency": "low"},
                {"name": "Chevron", "location": "Downtown", "avg_amount": 48.50, "frequency": "medium"},
                {"name": "Car Wash Express", "location": "Service Center", "avg_amount": 15.00, "frequency": "low"}
            ],
            "Shopping": [
                {"name": "Amazon", "location": "Online", "avg_amount": 67.30, "frequency": "high"},
                {"name": "Target", "location": "Shopping Mall", "avg_amount": 84.25, "frequency": "medium"},
                {"name": "Best Buy", "location": "Electronics Store", "avg_amount": 234.00, "frequency": "low"},
                {"name": "Macy's", "location": "Department Store", "avg_amount": 95.60, "frequency": "medium"},
                {"name": "Home Depot", "location": "Hardware Store", "avg_amount": 127.80, "frequency": "low"},
                {"name": "CVS Pharmacy", "location": "Convenience", "avg_amount": 24.50, "frequency": "medium"}
            ],
            "Entertainment": [
                {"name": "Netflix", "location": "Streaming Service", "avg_amount": 15.99, "frequency": "low"},
                {"name": "AMC Theaters", "location": "Cinema Complex", "avg_amount": 28.50, "frequency": "medium"},
                {"name": "Spotify Premium", "location": "Music Streaming", "avg_amount": 9.99, "frequency": "low"},
                {"name": "Concert Hall", "location": "Downtown Venue", "avg_amount": 125.00, "frequency": "low"},
                {"name": "Bowling Alley", "location": "Family Entertainment", "avg_amount": 45.75, "frequency": "low"}
            ],
            "Healthcare": [
                {"name": "Dr. Smith's Office", "location": "Medical Center", "avg_amount": 75.00, "frequency": "low"},
                {"name": "Walgreens Pharmacy", "location": "Pharmacy", "avg_amount": 28.40, "frequency": "medium"},
                {"name": "Dental Care Plus", "location": "Dental Clinic", "avg_amount": 150.00, "frequency": "low"},
                {"name": "Vision Center", "location": "Eye Care", "avg_amount": 89.50, "frequency": "low"}
            ],
            "Utilities": [
                {"name": "PG&E Electric", "location": "Utility Company", "avg_amount": 125.67, "frequency": "low"},
                {"name": "Comcast Internet", "location": "ISP", "avg_amount": 89.99, "frequency": "low"},
                {"name": "Verizon Mobile", "location": "Cell Service", "avg_amount": 78.50, "frequency": "low"},
                {"name": "Water District", "location": "Municipal", "avg_amount": 45.25, "frequency": "low"}
            ],
            "Income": [
                {"name": "Salary Deposit", "location": "Company Direct Deposit", "avg_amount": 3500.00, "frequency": "low"},
                {"name": "Freelance Payment", "location": "Client Transfer", "avg_amount": 750.00, "frequency": "low"},
                {"name": "Investment Dividend", "location": "Brokerage", "avg_amount": 125.50, "frequency": "low"},
                {"name": "Cash Back Reward", "location": "Credit Card", "avg_amount": 45.75, "frequency": "medium"}
            ]
        }
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def call_gemini_api(self, transaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Call Gemini API to enhance transaction with AI insights
        """
        if GEMINI_API_KEY == "your-gemini-api-key":
            # Fallback to local AI processing if no API key
            return await self.generate_local_ai_insights(transaction_data)
            
        try:
            # Gemini API call (placeholder - implement based on actual API)
            # For now, we'll use local generation with AI-like insights
            return await self.generate_local_ai_insights(transaction_data)
            
        except Exception as e:
            logger.warning(f"Gemini API call failed: {e}, using local AI")
            return await self.generate_local_ai_insights(transaction_data)

    async def generate_local_ai_insights(self, transaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate AI-like insights locally based on transaction patterns
        """
        amount = transaction_data['amount']
        category = transaction_data['category']
        merchant = transaction_data['merchant']
        
        # Smart tag generation
        tags = []
        if amount > 100:
            tags.append("high-value")
        if amount < 10:
            tags.append("micro-purchase")
        if "Online" in transaction_data['location']:
            tags.append("digital")
        if category == "Food & Dining":
            if amount > 50:
                tags.append("dining-out")
            else:
                tags.append("quick-meal")
        elif category == "Groceries":
            if amount > 100:
                tags.append("bulk-shopping")
            tags.append("essential")
        elif category == "Transportation":
            tags.append("mobility")
        elif category == "Entertainment":
            tags.append("leisure")
            
        # Generate insights based on category and amount
        insights = {
            "Food & Dining": [
                f"Regular dining pattern observed at {merchant}",
                f"${amount:.0f} spending aligns with typical restaurant visits",
                f"Frequent visits to {merchant} suggest it's a preferred location"
            ],
            "Groceries": [
                f"Essential spending of ${amount:.0f} at {merchant}",
                f"Grocery shopping frequency indicates planned budgeting",
                f"${amount:.0f} at {merchant} suggests household restocking"
            ],
            "Transportation": [
                f"Mobility expense of ${amount:.0f} for {merchant}",
                f"Transportation costs are consistent with urban lifestyle",
                f"Regular transport spending pattern observed"
            ],
            "Shopping": [
                f"Discretionary purchase of ${amount:.0f} at {merchant}",
                f"Shopping behavior shows selective purchasing",
                f"${amount:.0f} expense fits typical retail spending pattern"
            ]
        }
        
        # Generate tips based on category
        tips = {
            "Food & Dining": [
                "Consider setting a weekly dining budget to track restaurant expenses",
                "Look for loyalty programs at frequently visited restaurants",
                "Try meal planning to balance dining out with home cooking"
            ],
            "Groceries": [
                "Use store loyalty cards for additional savings on groceries",
                "Plan weekly meals to optimize grocery spending efficiency",
                "Compare prices across stores for better grocery budget management"
            ],
            "Transportation": [
                "Track fuel efficiency to optimize transportation costs",
                "Consider public transport for routine trips to save money",
                "Combine errands to reduce overall transportation expenses"
            ],
            "Shopping": [
                "Wait 24 hours before making non-essential purchases",
                "Compare prices online before buying to ensure best deals",
                "Set monthly discretionary spending limits for better control"
            ]
        }
        
        selected_insight = random.choice(insights.get(category, ["Regular transaction observed"]))
        selected_tip = random.choice(tips.get(category, ["Track spending patterns for better financial planning"]))
        
        return {
            "tags": tags[:3],  # Limit to 3 tags
            "insight": selected_insight,
            "tip": selected_tip
        }

    def generate_transaction_schedule(self, num_transactions: int) -> List[datetime]:
        """
        Generate realistic transaction timestamps over past 3 months
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)  # 3 months
        
        dates = []
        
        # Generate more transactions in recent weeks (realistic pattern)
        for i in range(num_transactions):
            # Weight towards recent dates
            days_back = int(random.betavariate(2, 5) * 90)  # Beta distribution for recency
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

    async def generate_synthetic_transactions(self, num_transactions: int = 200) -> List[TransactionData]:
        """
        Generate enhanced synthetic transactions with AI insights
        """
        logger.info(f"Generating {num_transactions} enhanced synthetic transactions...")
        
        dates = self.generate_transaction_schedule(num_transactions)
        transactions = []
        
        # Generate income transactions (salary, freelance, etc.)
        income_count = max(3, num_transactions // 20)  # ~5% income transactions
        for i in range(income_count):
            date = random.choice(dates)
            category = "Income"
            merchant_data = random.choice(self.merchants_data[category])
            
            # Income amounts
            if "Salary" in merchant_data["name"]:
                amount = random.uniform(3000, 4500)
            elif "Freelance" in merchant_data["name"]:
                amount = random.uniform(500, 1200)
            else:
                amount = random.uniform(50, 300)
            
            transaction_data = {
                "amount": amount,
                "merchant": merchant_data["name"],
                "category": category,
                "date": date,
                "location": merchant_data["location"]
            }
            
            ai_insights = await self.call_gemini_api(transaction_data)
            
            transactions.append(TransactionData(
                amount=amount,
                description=f"Income from {merchant_data['name']}",
                merchant=merchant_data["name"],
                category=category,
                date=date,
                location=merchant_data["location"],
                payment_method="Direct Deposit",
                ai_tags=ai_insights["tags"],
                ai_insights=ai_insights["insight"],
                transaction_type="credit"
            ))
        
        # Generate expense transactions
        expense_categories = [k for k in self.merchants_data.keys() if k != "Income"]
        remaining_transactions = num_transactions - len(transactions)
        
        for i in range(remaining_transactions):
            date = dates[i + len(transactions)] if i + len(transactions) < len(dates) else random.choice(dates)
            
            # Weight categories realistically
            category_weights = {
                "Food & Dining": 30,  # Most frequent
                "Groceries": 20,
                "Transportation": 15,
                "Shopping": 20,
                "Entertainment": 8,
                "Healthcare": 4,
                "Utilities": 3
            }
            
            category = random.choices(
                expense_categories,
                weights=[category_weights.get(cat, 5) for cat in expense_categories]
            )[0]
            
            merchant_data = random.choice(self.merchants_data[category])
            
            # Generate realistic amounts with variation
            base_amount = merchant_data["avg_amount"]
            variation = random.uniform(0.7, 1.4)  # ±40% variation
            amount = round(base_amount * variation, 2)
            
            # Add occasional larger purchases
            if random.random() < 0.05:  # 5% chance of large purchase
                amount *= random.uniform(2, 4)
            
            transaction_data = {
                "amount": amount,
                "merchant": merchant_data["name"],
                "category": category,
                "date": date,
                "location": merchant_data["location"]
            }
            
            ai_insights = await self.call_gemini_api(transaction_data)
            
            payment_methods = ["Debit Card", "Credit Card", "Cash", "Online Transfer"]
            payment_method = random.choices(
                payment_methods,
                weights=[40, 35, 15, 10]  # Realistic distribution
            )[0]
            
            transactions.append(TransactionData(
                amount=amount,
                description=f"Purchase at {merchant_data['name']}",
                merchant=merchant_data["name"],
                category=category,
                date=date,
                location=merchant_data["location"],
                payment_method=payment_method,
                ai_tags=ai_insights["tags"],
                ai_insights=ai_insights["insight"],
                transaction_type="debit"
            ))
        
        logger.info(f"Generated {len(transactions)} transactions with AI insights")
        return transactions

    async def populate_bank_of_anthos(self, transactions: List[TransactionData]):
        """
        Populate Bank of Anthos backend via MCP server with enhanced transaction data
        """
        logger.info(f"Populating Bank of Anthos with {len(transactions)} enhanced transactions...")
        
        success_count = 0
        error_count = 0
        
        for i, transaction in enumerate(transactions):
            try:
                # Format transaction for MCP server
                transaction_payload = {
                    "username": DEMO_USERNAME,
                    "account_id": DEMO_ACCOUNT_ID,
                    "amount": transaction.amount if transaction.transaction_type == "credit" else -transaction.amount,
                    "description": transaction.description,
                    "merchant": transaction.merchant,
                    "category": transaction.category,
                    "date": transaction.date.isoformat(),
                    "location": transaction.location,
                    "payment_method": transaction.payment_method,
                    "transaction_type": transaction.transaction_type,
                    "ai_enhanced": True,
                    "ai_tags": transaction.ai_tags,
                    "ai_insights": transaction.ai_insights
                }
                
                # Send to MCP server
                async with self.session.post(
                    f"{MCP_SERVER_URL}/mcp/banking/add-transaction",
                    json=transaction_payload,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    result = await response.json()
                    
                    if response.status == 200 and result.get("success"):
                        success_count += 1
                        if (i + 1) % 20 == 0:
                            logger.info(f"Progress: {i + 1}/{len(transactions)} transactions processed")
                    else:
                        error_count += 1
                        logger.warning(f"Failed to add transaction {i+1}: {result}")
                        
            except Exception as e:
                error_count += 1
                logger.error(f"Error processing transaction {i+1}: {e}")
                
            # Small delay to avoid overwhelming the server
            await asyncio.sleep(0.1)
        
        logger.info(f"Population complete: {success_count} successful, {error_count} errors")
        return {"success": success_count, "errors": error_count}

    async def verify_data_integration(self):
        """
        Verify that synthetic data appears correctly in the insights dashboard
        """
        logger.info("Verifying data integration...")
        
        try:
            # Check user data
            user_data_payload = {
                "username": DEMO_USERNAME,
                "account_id": DEMO_ACCOUNT_ID
            }
            
            async with self.session.post(
                f"{MCP_SERVER_URL}/mcp/banking/user-data",
                json=user_data_payload,
                timeout=aiohttp.ClientTimeout(total=10)
            ) as response:
                user_result = await response.json()
                
                if response.status == 200:
                    transactions = user_result.get("data", {}).get("transactions", [])
                    balance = user_result.get("data", {}).get("balance", 0)
                    
                    logger.info(f"✅ User data verification:")
                    logger.info(f"   - Found {len(transactions)} transactions")
                    logger.info(f"   - Account balance: ${balance:.2f}")
                    
                    # Check for AI-enhanced transactions
                    ai_enhanced_count = sum(1 for t in transactions if t.get("ai_enhanced"))
                    logger.info(f"   - AI-enhanced transactions: {ai_enhanced_count}")
                    
                else:
                    logger.error(f"❌ User data check failed: {user_result}")
                    
            # Test AI analysis
            ai_payload = {
                "username": DEMO_USERNAME,
                "limit": 50
            }
            
            async with self.session.post(
                f"{AI_AGENT_URL}/agent/full-analysis",
                json=ai_payload,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                ai_result = await response.json()
                
                if response.status == 200:
                    analysis = ai_result.get("analysis", {})
                    insights = analysis.get("spending_insights", [])
                    categories = analysis.get("categorized_transactions", [])
                    
                    logger.info(f"✅ AI Analysis verification:")
                    logger.info(f"   - Generated {len(insights)} spending insights")
                    logger.info(f"   - Categorized {len(categories)} transactions")
                    
                    if insights:
                        logger.info(f"   - Sample insight: {insights[0][:100]}...")
                        
                else:
                    logger.warning(f"⚠️  AI analysis check: {ai_result}")
                    
        except Exception as e:
            logger.error(f"❌ Verification error: {e}")

async def main():
    """
    Main function to generate and populate enhanced synthetic data
    """
    logger.info("🚀 Starting Enhanced Synthetic Data Generation with Gemini AI")
    
    async with EnhancedSyntheticDataGenerator() as generator:
        try:
            # Generate synthetic transactions with AI insights
            num_transactions = random.randint(175, 200)
            logger.info(f"Target: {num_transactions} transactions")
            
            transactions = await generator.generate_synthetic_transactions(num_transactions)
            
            # Populate Bank of Anthos backend
            result = await generator.populate_bank_of_anthos(transactions)
            
            # Verify integration
            await generator.verify_data_integration()
            
            logger.info("🎯 Enhanced synthetic data generation completed successfully!")
            logger.info(f"📊 Final Statistics:")
            logger.info(f"   - Total transactions generated: {len(transactions)}")
            logger.info(f"   - Successfully populated: {result['success']}")
            logger.info(f"   - Errors encountered: {result['errors']}")
            logger.info(f"   - Success rate: {result['success']/len(transactions)*100:.1f}%")
            
        except Exception as e:
            logger.error(f"❌ Generation failed: {e}")
            raise

if __name__ == "__main__":
    asyncio.run(main())