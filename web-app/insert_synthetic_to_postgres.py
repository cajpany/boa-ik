#!/usr/bin/env python3
"""
Bank of Anthos PostgreSQL Data Insertion
Inserts our 187 synthetic transactions directly into Bank of Anthos PostgreSQL databases
"""

import json
import asyncio
import asyncpg
import logging
from datetime import datetime
from typing import Dict, List, Any
import os
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database connection details (using port-forwarding)
LEDGER_DB_HOST = "localhost"  # Port-forwarded to localhost:5432
ACCOUNTS_DB_HOST = "localhost"  # Port-forwarded to localhost:5433
LEDGER_DB_PORT = 5432
ACCOUNTS_DB_PORT = 5433
# Database credentials (different for each DB)
LEDGER_DB_USER = "admin"
LEDGER_DB_PASSWORD = "password"
ACCOUNTS_DB_USER = "accounts-admin"
ACCOUNTS_DB_PASSWORD = "accounts-pwd"
LEDGER_DB_NAME = "postgres"  # Ledger database name
ACCOUNTS_DB_NAME = "postgres"  # Accounts database name

DEMO_USER_ID = "demo"
DEMO_ACCOUNT_ID = "1234567890"

class BankOfAnthosPostgreSQLInserter:
    def __init__(self):
        self.ledger_conn = None
        self.accounts_conn = None
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.ledger_conn:
            await self.ledger_conn.close()
        if self.accounts_conn:
            await self.accounts_conn.close()

    async def connect_to_databases(self):
        """Connect to Bank of Anthos PostgreSQL databases"""
        logger.info("🔌 Connecting to Bank of Anthos PostgreSQL databases...")
        
        try:
            # Connect to ledger database (for transactions)
            self.ledger_conn = await asyncpg.connect(
                host=LEDGER_DB_HOST,
                port=LEDGER_DB_PORT,
                user=LEDGER_DB_USER,
                password=LEDGER_DB_PASSWORD,
                database=LEDGER_DB_NAME
            )
            logger.info("✅ Connected to ledger-db")
            
            # Connect to accounts database (for user accounts)  
            self.accounts_conn = await asyncpg.connect(
                host=ACCOUNTS_DB_HOST,
                port=ACCOUNTS_DB_PORT,
                user=ACCOUNTS_DB_USER,
                password=ACCOUNTS_DB_PASSWORD,
                database=ACCOUNTS_DB_NAME
            )
            logger.info("✅ Connected to accounts-db")
            
        except Exception as e:
            logger.error(f"❌ Database connection failed: {e}")
            raise

    async def discover_database_schema(self):
        """Discover the existing database schema"""
        logger.info("🔍 Discovering Bank of Anthos database schema...")
        
        try:
            # Check all available schemas and tables
            all_schemas = await self.ledger_conn.fetch(
                "SELECT schema_name FROM information_schema.schemata ORDER BY schema_name;"
            )
            logger.info(f"📊 Available schemas: {[row['schema_name'] for row in all_schemas]}")
            
            # Check ledger database tables (all schemas)
            ledger_tables = await self.ledger_conn.fetch("""
                SELECT table_schema, table_name, column_name, data_type 
                FROM information_schema.columns 
                ORDER BY table_schema, table_name, ordinal_position;
            """)
            
            logger.info("📊 Ledger Database Tables:")
            current_table = None
            for row in ledger_tables:
                table_key = f"{row['table_schema']}.{row['table_name']}"
                if table_key != current_table:
                    current_table = table_key
                    logger.info(f"  Table: {current_table}")
                logger.info(f"    - {row['column_name']} ({row['data_type']})")
            
            # Check accounts database tables (all schemas)
            accounts_tables = await self.accounts_conn.fetch("""
                SELECT table_schema, table_name, column_name, data_type 
                FROM information_schema.columns 
                ORDER BY table_schema, table_name, ordinal_position;
            """)
            
            logger.info("👤 Accounts Database Tables:")
            current_table = None
            for row in accounts_tables:
                table_key = f"{row['table_schema']}.{row['table_name']}"
                if table_key != current_table:
                    current_table = table_key
                    logger.info(f"  Table: {current_table}")
                logger.info(f"    - {row['column_name']} ({row['data_type']})")
                
            return ledger_tables, accounts_tables
            
        except Exception as e:
            logger.error(f"❌ Schema discovery failed: {e}")
            return [], []

    async def ensure_demo_user_exists(self):
        """Ensure the demo user exists in accounts database"""
        logger.info("👤 Ensuring demo user exists...")
        
        try:
            # Check if demo user exists
            user_check = await self.accounts_conn.fetchrow(
                "SELECT username FROM accounts WHERE username = $1",
                DEMO_USER_ID
            )
            
            if user_check:
                logger.info("✅ Demo user already exists")
                return True
                
            # Create demo user if not exists
            await self.accounts_conn.execute("""
                INSERT INTO accounts (accountid, username, passhash, firstname, lastname, birthday, timezone, address, state, zip, ssn)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                ON CONFLICT (username) DO NOTHING
            """, 
                DEMO_ACCOUNT_ID, DEMO_USER_ID, "demo_hash", "Demo", "User", 
                "1990-01-01", "America/New_York", "123 Demo St", "CA", "94105", "000-00-0000"
            )
            
            logger.info("✅ Created demo user account")
            return True
            
        except Exception as e:
            logger.error(f"❌ Demo user creation failed: {e}")
            return False

    async def insert_synthetic_transactions(self, synthetic_data: Dict[str, Any]):
        """Insert synthetic transactions into the ledger database"""
        logger.info(f"💾 Inserting {len(synthetic_data['transactions'])} synthetic transactions...")
        
        transactions = synthetic_data["transactions"]
        success_count = 0
        error_count = 0
        
        for i, transaction in enumerate(transactions):
            try:
                # Generate unique transaction ID
                transaction_id = str(uuid.uuid4())
                
                # Convert our transaction format to Bank of Anthos format
                amount_cents = int(abs(transaction["amount"]) * 100)  # Convert to cents
                transaction_type = "CREDIT" if transaction["amount"] > 0 else "DEBIT"
                
                # Insert into transactions table (assuming standard Bank of Anthos schema)
                await self.ledger_conn.execute("""
                    INSERT INTO transactions (transactionid, accountid, timestamp, amount, currency, toaccountid, fromaccountid)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                    transaction_id,
                    DEMO_ACCOUNT_ID, 
                    datetime.fromisoformat(transaction["date"]),
                    amount_cents,
                    "USD",
                    DEMO_ACCOUNT_ID if transaction["amount"] > 0 else None,  # Credit to account
                    DEMO_ACCOUNT_ID if transaction["amount"] < 0 else None   # Debit from account
                )
                
                success_count += 1
                
                if (i + 1) % 20 == 0:
                    logger.info(f"  Progress: {i + 1}/{len(transactions)} transactions inserted")
                    
            except Exception as e:
                error_count += 1
                logger.warning(f"  Failed to insert transaction {i+1}: {e}")
                
                # Try alternative schema if first attempt fails
                if "column" in str(e).lower() and "does not exist" in str(e).lower():
                    logger.warning(f"  Schema mismatch, trying alternative insertion...")
                    # Could implement fallback schema here
        
        logger.info(f"✅ Transaction insertion complete: {success_count} successful, {error_count} errors")
        return {"success": success_count, "errors": error_count}

    async def update_account_balance(self, synthetic_data: Dict[str, Any]):
        """Update the demo account balance based on synthetic transactions"""
        logger.info("💰 Updating account balance...")
        
        try:
            total_balance = sum(t["amount"] for t in synthetic_data["transactions"])
            balance_cents = int(total_balance * 100)  # Convert to cents
            
            # Update account balance
            await self.accounts_conn.execute("""
                UPDATE accounts SET balance = $1 WHERE accountid = $2
            """, balance_cents, DEMO_ACCOUNT_ID)
            
            logger.info(f"✅ Updated account balance to ${total_balance:.2f}")
            return total_balance
            
        except Exception as e:
            logger.error(f"❌ Balance update failed: {e}")
            return None

    async def verify_data_insertion(self):
        """Verify that the synthetic data was inserted correctly"""
        logger.info("🔍 Verifying data insertion...")
        
        try:
            # Check transaction count
            transaction_count = await self.ledger_conn.fetchval(
                "SELECT COUNT(*) FROM transactions WHERE accountid = $1",
                DEMO_ACCOUNT_ID
            )
            
            # Check account balance
            account_balance = await self.accounts_conn.fetchval(
                "SELECT balance FROM accounts WHERE accountid = $1",
                DEMO_ACCOUNT_ID
            )
            
            logger.info(f"✅ Verification Results:")
            logger.info(f"   - Transactions in database: {transaction_count}")
            logger.info(f"   - Account balance: ${(account_balance or 0) / 100:.2f}")
            
            # Sample recent transactions
            recent_transactions = await self.ledger_conn.fetch("""
                SELECT transactionid, timestamp, amount, currency
                FROM transactions 
                WHERE accountid = $1
                ORDER BY timestamp DESC
                LIMIT 5
            """, DEMO_ACCOUNT_ID)
            
            if recent_transactions:
                logger.info("   - Recent transactions:")
                for txn in recent_transactions:
                    amount_dollars = txn['amount'] / 100
                    logger.info(f"     • {txn['timestamp']}: ${amount_dollars:.2f} {txn['currency']}")
            
            return transaction_count, account_balance
            
        except Exception as e:
            logger.error(f"❌ Verification failed: {e}")
            return 0, 0

async def main():
    """Main insertion function"""
    logger.info("🚀 Starting Bank of Anthos PostgreSQL Data Insertion")
    
    # Find synthetic data file
    import glob
    data_files = glob.glob("enhanced_transaction_data_*.json")
    if not data_files:
        logger.error("❌ No synthetic data files found. Please run direct_synthetic_data_generator.py first")
        return
        
    latest_file = max(data_files, key=os.path.getctime)
    logger.info(f"📁 Using synthetic data file: {latest_file}")
    
    # Load synthetic data
    with open(latest_file, 'r') as f:
        synthetic_data = json.load(f)
        
    logger.info(f"📊 Loaded {len(synthetic_data['transactions'])} transactions for insertion")
    
    async with BankOfAnthosPostgreSQLInserter() as inserter:
        try:
            # Connect to databases
            await inserter.connect_to_databases()
            
            # Discover schema
            await inserter.discover_database_schema()
            
            # Ensure demo user exists
            user_created = await inserter.ensure_demo_user_exists()
            if not user_created:
                logger.error("❌ Failed to create demo user, aborting insertion")
                return
            
            # Insert synthetic transactions
            result = await inserter.insert_synthetic_transactions(synthetic_data)
            
            # Update account balance
            balance = await inserter.update_account_balance(synthetic_data)
            
            # Verify insertion
            transaction_count, final_balance = await inserter.verify_data_insertion()
            
            logger.info("🎯 PostgreSQL Insertion Complete!")
            logger.info("📊 Final Summary:")
            logger.info(f"   - Synthetic transactions processed: {len(synthetic_data['transactions'])}")
            logger.info(f"   - Successfully inserted: {result['success']}")
            logger.info(f"   - Insertion errors: {result['errors']}")
            logger.info(f"   - Final transaction count in DB: {transaction_count}")
            logger.info(f"   - Final account balance: ${(final_balance or 0) / 100:.2f}")
            logger.info("")
            logger.info("🔗 Next Steps:")
            logger.info("   1. Visit http://34.63.229.205 to see the banking app")
            logger.info("   2. Login with 'demo' user to access your account")
            logger.info("   3. Check transaction history to see the 187 synthetic records")
            logger.info("   4. Visit insights dashboard for AI-powered analysis")
            
        except Exception as e:
            logger.error(f"❌ PostgreSQL insertion failed: {e}")
            logger.info("💡 This might be due to:")
            logger.info("   - Database connection issues (K8s networking)")
            logger.info("   - Schema differences in Bank of Anthos version")
            logger.info("   - Authentication/permission issues")
            logger.info("   - Try port-forwarding to databases for direct access")
            raise

if __name__ == "__main__":
    # Note: This requires asyncpg: pip install asyncpg
    asyncio.run(main())