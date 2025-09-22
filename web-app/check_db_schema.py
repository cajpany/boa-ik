#!/usr/bin/env python3
"""
Simple Bank of Anthos Database Schema Checker
Focused check to see what tables exist in the public schema
"""

import psycopg2
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_database_schema():
    """Check what tables exist in both databases"""
    
    # Database connection details
    databases = {
        "ledger-db": {
            "host": "localhost",
            "port": 5432,
            "user": "admin",
            "password": "password",
            "database": "postgres"
        },
        "accounts-db": {
            "host": "localhost", 
            "port": 5433,
            "user": "accounts-admin",
            "password": "accounts-pwd",
            "database": "postgres"
        }
    }
    
    for db_name, config in databases.items():
        logger.info(f"\n🔍 Checking {db_name} schema...")
        
        try:
            # Connect to database
            conn = psycopg2.connect(**config)
            cursor = conn.cursor()
            
            # Check for public schema tables only
            cursor.execute("""
                SELECT tablename 
                FROM pg_tables 
                WHERE schemaname = 'public'
                ORDER BY tablename
            """)
            
            public_tables = cursor.fetchall()
            
            if public_tables:
                logger.info(f"✅ Found {len(public_tables)} tables in public schema:")
                for table in public_tables:
                    table_name = table[0]
                    
                    # Get column info for each table
                    cursor.execute("""
                        SELECT column_name, data_type, is_nullable
                        FROM information_schema.columns 
                        WHERE table_schema = 'public' AND table_name = %s
                        ORDER BY ordinal_position
                    """, (table_name,))
                    
                    columns = cursor.fetchall()
                    logger.info(f"  📋 {table_name}:")
                    for col_name, col_type, nullable in columns:
                        null_info = "NULL" if nullable == "YES" else "NOT NULL"
                        logger.info(f"    - {col_name} ({col_type}) {null_info}")
            else:
                logger.info("❌ No tables found in public schema")
                
                # Check if there are any user tables in other schemas
                cursor.execute("""
                    SELECT schemaname, tablename 
                    FROM pg_tables 
                    WHERE schemaname NOT IN ('information_schema', 'pg_catalog')
                    ORDER BY schemaname, tablename
                """)
                
                other_tables = cursor.fetchall()
                if other_tables:
                    logger.info("📊 Found tables in other schemas:")
                    for schema, table in other_tables:
                        logger.info(f"  {schema}.{table}")
                else:
                    logger.info("💡 Database appears to be empty - Bank of Anthos likely using mock data")
            
            conn.close()
            
        except Exception as e:
            logger.error(f"❌ Failed to check {db_name}: {e}")

if __name__ == "__main__":
    logger.info("🚀 Bank of Anthos Database Schema Check")
    logger.info("Checking for actual database tables vs mock data...")
    check_database_schema()
    logger.info("\n✅ Schema check complete!")