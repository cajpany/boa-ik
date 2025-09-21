#!/usr/bin/env python3
"""
Transaction Data Population Script for Bank of Anthos
Generates realistic transaction data to showcase the AI-powered insights dashboard
"""
import asyncio
import aiohttp
import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
import uuid

# Configuration
MCP_SERVER_URL = "http://34.29.142.69"
DEMO_USERNAME = "demo"
DEMO_ACCOUNT_ID = "1234567890"

# Realistic transaction categories and merchants
TRANSACTION_CATEGORIES = {
    "Food & Dining": [
        {"merchant": "Starbucks", "amount_range": (4.50, 12.00)},
        {"merchant": "McDonald's", "amount_range": (8.00, 15.00)},
        {"merchant": "Pizza Palace", "amount_range": (15.00, 45.00)},
        {"merchant": "Thai Garden Restaurant", "amount_range": (25.00, 65.00)},
        {"merchant": "Local Diner", "amount_range": (12.00, 28.00)},
        {"merchant": "Subway", "amount_range": (6.00, 12.00)},
        {"merchant": "Fine Dining Bistro", "amount_range": (45.00, 120.00)},
    ],
    "Groceries": [
        {"merchant": "Whole Foods Market", "amount_range": (35.00, 150.00)},
        {"merchant": "Target", "amount_range": (25.00, 200.00)},
        {"merchant": "Safeway", "amount_range": (40.00, 120.00)},
        {"merchant": "Costco", "amount_range": (80.00, 300.00)},
        {"merchant": "Local Market", "amount_range": (15.00, 80.00)},
    ],
    "Transportation": [
        {"merchant": "Uber", "amount_range": (8.00, 35.00)},
        {"merchant": "Shell Gas Station", "amount_range": (30.00, 75.00)},
        {"merchant": "Metro Transit", "amount_range": (2.50, 15.00)},
        {"merchant": "Airport Parking", "amount_range": (15.00, 45.00)},
        {"merchant": "Car Rental", "amount_range": (50.00, 200.00)},
    ],
    "Shopping": [
        {"merchant": "Amazon", "amount_range": (15.00, 150.00)},
        {"merchant": "Best Buy", "amount_range": (50.00, 800.00)},
        {"merchant": "Clothing Store", "amount_range": (25.00, 200.00)},
        {"merchant": "Home Depot", "amount_range": (30.00, 300.00)},
        {"merchant": "Pharmacy", "amount_range": (8.00, 50.00)},
    ],
    "Entertainment": [
        {"merchant": "Netflix", "amount_range": (9.99, 15.99)},
        {"merchant": "Movie Theater", "amount_range": (12.00, 45.00)},
        {"merchant": "Spotify", "amount_range": (9.99, 14.99)},
        {"merchant": "Concert Venue", "amount_range": (35.00, 150.00)},
        {"merchant": "Sports Event", "amount_range": (25.00, 200.00)},
    ],
    "Utilities": [
        {"merchant": "Electric Company", "amount_range": (80.00, 200.00)},
        {"merchant": "Water & Sewer", "amount_range": (35.00, 85.00)},
        {"merchant": "Internet Provider", "amount_range": (45.00, 120.00)},
        {"merchant": "Phone Service", "amount_range": (30.00, 80.00)},
    ],
    "Healthcare": [
        {"merchant": "Doctor Visit", "amount_range": (150.00, 300.00)},
        {"merchant": "Dentist", "amount_range": (100.00, 400.00)},
        {"merchant": "Pharmacy", "amount_range": (10.00, 75.00)},
    ],
    "Other": [
        {"merchant": "Bank Fee", "amount_range": (5.00, 25.00)},
        {"merchant": "ATM Withdrawal", "amount_range": (20.00, 200.00)},
        {"merchant": "Miscellaneous", "amount_range": (10.00, 100.00)},
    ]
}

class TransactionGenerator:
    def __init__(self):
        self.base_url = MCP_SERVER_URL
        
    async def create_session(self):
        """Create HTTP session"""
        self.session = aiohttp.ClientSession()
    
    async def close_session(self):
        """Close HTTP session"""
        if hasattr(self, 'session'):
            await self.session.close()
    
    def generate_realistic_transactions(self, num_transactions: int = 100, days_back: int = 30) -> List[Dict]:
        """Generate realistic transaction data"""
        transactions = []
        current_date = datetime.now()
        
        for _ in range(num_transactions):
            # Random date within the last N days
            days_ago = random.randint(0, days_back)
            transaction_date = current_date - timedelta(days=days_ago)
            
            # Choose random category
            category = random.choice(list(TRANSACTION_CATEGORIES.keys()))
            merchant_info = random.choice(TRANSACTION_CATEGORIES[category])
            
            # Generate amount within realistic range
            min_amount, max_amount = merchant_info["amount_range"]
            amount = round(random.uniform(min_amount, max_amount), 2)
            
            # Weekend spending tends to be higher for entertainment and dining
            if transaction_date.weekday() >= 5:  # Weekend
                if category in ["Food & Dining", "Entertainment", "Shopping"]:
                    amount *= random.uniform(1.1, 1.4)
            
            transaction = {
                "transaction_id": str(uuid.uuid4()),
                "account_id": DEMO_ACCOUNT_ID,
                "username": DEMO_USERNAME,
                "merchant": merchant_info["merchant"],
                "category": category,
                "amount": -round(amount, 2),  # Negative for spending
                "date": transaction_date.strftime("%Y-%m-%d"),
                "time": transaction_date.strftime("%H:%M:%S"),
                "description": f"{merchant_info['merchant']} - {category}",
                "type": "debit"
            }
            
            transactions.append(transaction)
        
        # Add some income transactions
        for _ in range(3):  # 3 salary/income transactions
            salary_date = current_date - timedelta(days=random.randint(0, 30))
            income_transaction = {
                "transaction_id": str(uuid.uuid4()),
                "account_id": DEMO_ACCOUNT_ID,
                "username": DEMO_USERNAME,
                "merchant": "Employer Inc",
                "category": "Income",
                "amount": round(random.uniform(2500, 4000), 2),  # Positive for income
                "date": salary_date.strftime("%Y-%m-%d"),
                "time": "09:00:00",
                "description": "Salary Deposit",
                "type": "credit"
            }
            transactions.append(income_transaction)
        
        # Sort by date
        transactions.sort(key=lambda x: x["date"], reverse=True)
        return transactions
    
    async def populate_via_ledgerwriter(self, transactions: List[Dict]):
        """Populate transactions via Bank of Anthos ledgerwriter service"""
        success_count = 0
        
        # Port forward to ledgerwriter
        print("Setting up port forward to ledgerwriter...")
        
        for i, transaction in enumerate(transactions):
            try:
                # Create transaction via MCP server
                payload = {
                    "from_username": DEMO_USERNAME if transaction["amount"] < 0 else "system",
                    "to_username": "system" if transaction["amount"] < 0 else DEMO_USERNAME,
                    "amount": abs(transaction["amount"]),
                    "description": transaction["description"]
                }
                
                async with self.session.post(
                    f"{self.base_url}/mcp/payments/create-transaction",
                    json=payload,
                    timeout=10
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        if result.get("success"):
                            success_count += 1
                            print(f"✅ Created transaction {i+1}/{len(transactions)}: {transaction['merchant']} ${abs(transaction['amount']):.2f}")
                        else:
                            print(f"❌ Failed to create transaction {i+1}: {result.get('error', 'Unknown error')}")
                    else:
                        print(f"❌ HTTP {response.status} for transaction {i+1}")
                        
            except Exception as e:
                print(f"❌ Error creating transaction {i+1}: {str(e)}")
            
            # Small delay to avoid overwhelming the system
            await asyncio.sleep(0.1)
        
        print(f"\n✅ Successfully created {success_count}/{len(transactions)} transactions!")
        return success_count
    
    async def create_demo_user_account(self):
        """Create demo user and account"""
        try:
            # Create user account via MCP
            user_payload = {
                "username": DEMO_USERNAME,
                "account_id": DEMO_ACCOUNT_ID,
                "initial_balance": 5000.00
            }
            
            async with self.session.post(
                f"{self.base_url}/mcp/banking/create-user",
                json=user_payload,
                timeout=10
            ) as response:
                result = await response.json()
                print(f"Demo user creation result: {result}")
                return result.get("success", False)
                
        except Exception as e:
            print(f"Error creating demo user: {str(e)}")
            return False
    
    async def verify_data_population(self):
        """Verify that the data was populated successfully"""
        try:
            # Check user data
            async with self.session.post(
                f"{self.base_url}/mcp/banking/user-data",
                json={"username": DEMO_USERNAME, "account_id": DEMO_ACCOUNT_ID},
                timeout=10
            ) as response:
                user_data = await response.json()
                print(f"User data after population: {json.dumps(user_data, indent=2)}")
            
            # Check transaction analysis
            async with self.session.post(
                f"{self.base_url}/mcp/banking/transaction-analysis",
                json={"account_id": DEMO_ACCOUNT_ID, "limit": 10},
                timeout=10
            ) as response:
                transaction_data = await response.json()
                print(f"Transaction analysis: {json.dumps(transaction_data, indent=2)}")
                
        except Exception as e:
            print(f"Error verifying data: {str(e)}")

async def main():
    """Main function to populate transaction data"""
    print("🏦 Bank of Anthos Transaction Data Population Script")
    print("=" * 60)
    
    generator = TransactionGenerator()
    await generator.create_session()
    
    try:
        # Step 1: Create demo user account
        print("\n1️⃣  Creating demo user account...")
        await generator.create_demo_user_account()
        
        # Step 2: Generate realistic transactions
        print("\n2️⃣  Generating realistic transaction data...")
        transactions = generator.generate_realistic_transactions(
            num_transactions=150,  # 150 transactions over last 30 days
            days_back=30
        )
        
        print(f"Generated {len(transactions)} transactions across {len(TRANSACTION_CATEGORIES)} categories")
        
        # Show summary
        category_counts = {}
        total_spending = 0
        for txn in transactions:
            if txn["amount"] < 0:  # Spending
                category = txn["category"]
                category_counts[category] = category_counts.get(category, 0) + 1
                total_spending += abs(txn["amount"])
        
        print(f"\nTransaction Summary:")
        print(f"  Total Spending: ${total_spending:,.2f}")
        for category, count in sorted(category_counts.items()):
            print(f"  {category}: {count} transactions")
        
        # Step 3: Populate via Bank of Anthos APIs
        print(f"\n3️⃣  Populating Bank of Anthos database...")
        success_count = await generator.populate_via_ledgerwriter(transactions)
        
        # Step 4: Verify data population
        print(f"\n4️⃣  Verifying data population...")
        await generator.verify_data_population()
        
        print(f"\n🎉 Data population complete!")
        print(f"   Successfully created: {success_count} transactions")
        print(f"   Visit your insights dashboard at: http://34.63.229.205/insights")
        print(f"   Login with username: {DEMO_USERNAME} (any password)")
        
    finally:
        await generator.close_session()

if __name__ == "__main__":
    asyncio.run(main())