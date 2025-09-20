"""
Migration: Add Payment Tables
Created: 2024-12-20
Description: Create comprehensive payment system tables for internal transfers, external payments, and bill pay
"""

from sqlalchemy import text
from app.database import engine
import logging

logger = logging.getLogger(__name__)

def upgrade():
    """Apply the migration - create payment tables"""
    
    migration_sql = """
    -- Payment Methods Table
    CREATE TABLE IF NOT EXISTS payment_methods (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id VARCHAR(255) NOT NULL,
        account_name VARCHAR(255) NOT NULL,
        account_number VARCHAR(255) NOT NULL,
        routing_number VARCHAR(9),
        account_type VARCHAR(50) NOT NULL DEFAULT 'checking',
        is_primary BOOLEAN DEFAULT FALSE,
        is_active BOOLEAN DEFAULT TRUE,
        balance DECIMAL(15,2) DEFAULT 0.00,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        
        CONSTRAINT payment_methods_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(user_id),
        CONSTRAINT payment_methods_account_type_check CHECK (account_type IN ('checking', 'savings', 'credit', 'external'))
    );
    
    -- Payments Table (main transaction record)
    CREATE TABLE IF NOT EXISTS payments (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id VARCHAR(255) NOT NULL,
        transaction_id VARCHAR(255) UNIQUE NOT NULL,
        payment_type VARCHAR(50) NOT NULL,
        amount DECIMAL(15,2) NOT NULL,
        currency VARCHAR(3) DEFAULT 'USD',
        
        -- Recipient information
        recipient_id UUID,
        recipient_name VARCHAR(255),
        recipient_account_number VARCHAR(255),
        recipient_routing_number VARCHAR(9),
        
        -- External payee information
        payee_name VARCHAR(255),
        payee_account_number VARCHAR(255),
        payee_routing_number VARCHAR(9),
        merchant_id VARCHAR(255),
        
        -- Payment details
        memo TEXT,
        reference_number VARCHAR(255),
        payment_method_id UUID,
        
        -- Status and timing
        status VARCHAR(50) DEFAULT 'pending',
        scheduled_date TIMESTAMP,
        processed_date TIMESTAMP,
        completed_date TIMESTAMP,
        
        -- Processing information
        processing_time VARCHAR(50),
        fee_amount DECIMAL(15,2) DEFAULT 0.00,
        exchange_rate DECIMAL(10,4),
        
        -- Recurring payment info
        is_recurring BOOLEAN DEFAULT FALSE,
        recurring_payment_id UUID,
        
        -- AI categorization
        ai_category VARCHAR(100),
        ai_confidence INTEGER,
        ai_insights TEXT,
        ai_analysis JSONB,
        
        -- Audit fields
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        created_by VARCHAR(255),
        
        CONSTRAINT payments_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(user_id),
        CONSTRAINT payments_payment_method_id_fkey FOREIGN KEY (payment_method_id) REFERENCES payment_methods(id),
        CONSTRAINT payments_recipient_id_fkey FOREIGN KEY (recipient_id) REFERENCES payment_methods(id),
        CONSTRAINT payments_payment_type_check CHECK (payment_type IN (
            'internal_transfer', 'external_payment', 'bill_payment', 'p2p_transfer', 'wire_transfer'
        )),
        CONSTRAINT payments_status_check CHECK (status IN (
            'pending', 'processing', 'completed', 'failed', 'cancelled', 'scheduled', 'declined'
        )),
        CONSTRAINT payments_amount_positive CHECK (amount > 0),
        CONSTRAINT payments_fee_non_negative CHECK (fee_amount >= 0),
        CONSTRAINT payments_ai_confidence_range CHECK (ai_confidence IS NULL OR (ai_confidence >= 0 AND ai_confidence <= 100))
    );
    
    -- Recurring Payments Table
    CREATE TABLE IF NOT EXISTS recurring_payments (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id VARCHAR(255) NOT NULL,
        name VARCHAR(255) NOT NULL,
        description TEXT,
        
        -- Payment template information
        payment_type VARCHAR(50) NOT NULL,
        amount DECIMAL(15,2) NOT NULL,
        currency VARCHAR(3) DEFAULT 'USD',
        
        -- Recipient/Payee information (same as payments table)
        recipient_id UUID,
        recipient_name VARCHAR(255),
        recipient_account_number VARCHAR(255),
        payee_name VARCHAR(255),
        payee_account_number VARCHAR(255),
        merchant_id VARCHAR(255),
        
        memo TEXT,
        payment_method_id UUID,
        
        -- Recurring schedule
        frequency VARCHAR(20) NOT NULL,
        interval_count INTEGER DEFAULT 1,
        start_date DATE NOT NULL,
        end_date DATE,
        next_payment_date DATE,
        max_payments INTEGER,
        payments_made INTEGER DEFAULT 0,
        
        -- Status and control
        is_active BOOLEAN DEFAULT TRUE,
        is_paused BOOLEAN DEFAULT FALSE,
        auto_approve BOOLEAN DEFAULT FALSE,
        
        -- Failure handling
        retry_attempts INTEGER DEFAULT 0,
        max_retry_attempts INTEGER DEFAULT 3,
        last_failure_reason TEXT,
        
        -- AI optimization
        ai_optimized BOOLEAN DEFAULT FALSE,
        ai_recommendations JSONB,
        
        -- Audit fields
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        created_by VARCHAR(255),
        
        CONSTRAINT recurring_payments_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(user_id),
        CONSTRAINT recurring_payments_payment_method_id_fkey FOREIGN KEY (payment_method_id) REFERENCES payment_methods(id),
        CONSTRAINT recurring_payments_recipient_id_fkey FOREIGN KEY (recipient_id) REFERENCES payment_methods(id),
        CONSTRAINT recurring_payments_frequency_check CHECK (frequency IN (
            'daily', 'weekly', 'bi_weekly', 'monthly', 'quarterly', 'semi_annual', 'annual'
        )),
        CONSTRAINT recurring_payments_interval_positive CHECK (interval_count > 0),
        CONSTRAINT recurring_payments_amount_positive CHECK (amount > 0),
        CONSTRAINT recurring_payments_max_payments_positive CHECK (max_payments IS NULL OR max_payments > 0),
        CONSTRAINT recurring_payments_end_after_start CHECK (end_date IS NULL OR end_date > start_date)
    );
    
    -- Payment Approvals Table (for approval workflows)
    CREATE TABLE IF NOT EXISTS payment_approvals (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        payment_id UUID NOT NULL,
        user_id VARCHAR(255) NOT NULL,
        
        -- Approval details
        approval_type VARCHAR(50) NOT NULL,
        status VARCHAR(50) DEFAULT 'pending',
        required BOOLEAN DEFAULT TRUE,
        
        -- Approval criteria
        min_amount DECIMAL(15,2),
        max_amount DECIMAL(15,2),
        payment_types TEXT[], -- Array of payment types requiring this approval
        
        -- Approval action
        approved_by VARCHAR(255),
        approved_at TIMESTAMP,
        rejection_reason TEXT,
        approval_method VARCHAR(50), -- 'manual', 'biometric', 'sms', 'email'
        
        -- Security
        approval_token VARCHAR(255),
        token_expires_at TIMESTAMP,
        ip_address INET,
        user_agent TEXT,
        
        -- Audit fields
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        
        CONSTRAINT payment_approvals_payment_id_fkey FOREIGN KEY (payment_id) REFERENCES payments(id),
        CONSTRAINT payment_approvals_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(user_id),
        CONSTRAINT payment_approvals_approval_type_check CHECK (approval_type IN (
            'amount_threshold', 'external_payee', 'recurring_setup', 'high_risk', 'manual_review'
        )),
        CONSTRAINT payment_approvals_status_check CHECK (status IN (
            'pending', 'approved', 'rejected', 'expired', 'cancelled'
        )),
        CONSTRAINT payment_approvals_amount_range CHECK (
            (min_amount IS NULL OR max_amount IS NULL) OR min_amount <= max_amount
        )
    );
    
    -- Merchant Directory Table (for bill pay and external payments)
    CREATE TABLE IF NOT EXISTS merchant_directory (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        merchant_code VARCHAR(50) UNIQUE NOT NULL,
        name VARCHAR(255) NOT NULL,
        display_name VARCHAR(255),
        description TEXT,
        
        -- Merchant classification
        category VARCHAR(100) NOT NULL,
        subcategory VARCHAR(100),
        industry_code VARCHAR(20),
        mcc_code VARCHAR(4), -- Merchant Category Code
        
        -- Contact and billing information
        website VARCHAR(255),
        customer_service_phone VARCHAR(20),
        billing_address JSONB,
        
        -- Payment processing details
        processing_time VARCHAR(50),
        cut_off_time TIME,
        processing_days TEXT[], -- Array of processing days
        fees JSONB, -- Flexible fee structure
        
        -- Account information requirements
        account_number_required BOOLEAN DEFAULT TRUE,
        account_number_format VARCHAR(100),
        routing_number_required BOOLEAN DEFAULT FALSE,
        additional_fields JSONB, -- Additional required fields
        
        -- Service availability
        is_active BOOLEAN DEFAULT TRUE,
        supports_instant_payment BOOLEAN DEFAULT FALSE,
        supports_scheduled_payment BOOLEAN DEFAULT TRUE,
        supports_recurring_payment BOOLEAN DEFAULT TRUE,
        
        -- AI and automation features
        ai_category_hints JSONB,
        auto_categorization_enabled BOOLEAN DEFAULT TRUE,
        
        -- Audit fields
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        
        CONSTRAINT merchant_directory_category_not_empty CHECK (LENGTH(category) > 0)
    );
    
    -- Payment Notifications Table
    CREATE TABLE IF NOT EXISTS payment_notifications (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        payment_id UUID NOT NULL,
        user_id VARCHAR(255) NOT NULL,
        
        -- Notification details
        notification_type VARCHAR(50) NOT NULL,
        channel VARCHAR(20) NOT NULL,
        status VARCHAR(20) DEFAULT 'pending',
        
        -- Message content
        subject VARCHAR(255),
        message TEXT NOT NULL,
        template_id VARCHAR(100),
        variables JSONB,
        
        -- Delivery details
        recipient_address VARCHAR(255), -- email, phone, device_token
        sent_at TIMESTAMP,
        delivered_at TIMESTAMP,
        read_at TIMESTAMP,
        
        -- Response tracking
        clicked BOOLEAN DEFAULT FALSE,
        clicked_at TIMESTAMP,
        response_action VARCHAR(50),
        
        -- Error handling
        error_code VARCHAR(50),
        error_message TEXT,
        retry_count INTEGER DEFAULT 0,
        max_retries INTEGER DEFAULT 3,
        
        -- Audit fields
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        
        CONSTRAINT payment_notifications_payment_id_fkey FOREIGN KEY (payment_id) REFERENCES payments(id),
        CONSTRAINT payment_notifications_user_id_fkey FOREIGN KEY (user_id) REFERENCES users(user_id),
        CONSTRAINT payment_notifications_notification_type_check CHECK (notification_type IN (
            'payment_initiated', 'payment_completed', 'payment_failed', 'payment_scheduled', 
            'payment_cancelled', 'approval_required', 'recurring_payment_reminder', 
            'balance_low', 'fraud_alert'
        )),
        CONSTRAINT payment_notifications_channel_check CHECK (channel IN (
            'email', 'sms', 'push', 'in_app', 'webhook'
        )),
        CONSTRAINT payment_notifications_status_check CHECK (status IN (
            'pending', 'sent', 'delivered', 'failed', 'cancelled'
        ))
    );
    
    -- Create indexes for performance optimization
    
    -- Payment Methods indexes
    CREATE INDEX IF NOT EXISTS idx_payment_methods_user_id ON payment_methods(user_id);
    CREATE INDEX IF NOT EXISTS idx_payment_methods_account_number ON payment_methods(account_number);
    CREATE INDEX IF NOT EXISTS idx_payment_methods_is_primary ON payment_methods(user_id, is_primary) WHERE is_primary = TRUE;
    
    -- Payments indexes  
    CREATE INDEX IF NOT EXISTS idx_payments_user_id ON payments(user_id);
    CREATE INDEX IF NOT EXISTS idx_payments_transaction_id ON payments(transaction_id);
    CREATE INDEX IF NOT EXISTS idx_payments_status ON payments(status);
    CREATE INDEX IF NOT EXISTS idx_payments_payment_type ON payments(payment_type);
    CREATE INDEX IF NOT EXISTS idx_payments_created_at ON payments(created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_payments_scheduled_date ON payments(scheduled_date) WHERE scheduled_date IS NOT NULL;
    CREATE INDEX IF NOT EXISTS idx_payments_user_status_date ON payments(user_id, status, created_at DESC);
    CREATE INDEX IF NOT EXISTS idx_payments_amount ON payments(amount);
    CREATE INDEX IF NOT EXISTS idx_payments_ai_category ON payments(ai_category) WHERE ai_category IS NOT NULL;
    
    -- Recurring Payments indexes
    CREATE INDEX IF NOT EXISTS idx_recurring_payments_user_id ON recurring_payments(user_id);
    CREATE INDEX IF NOT EXISTS idx_recurring_payments_next_payment ON recurring_payments(next_payment_date) WHERE is_active = TRUE;
    CREATE INDEX IF NOT EXISTS idx_recurring_payments_frequency ON recurring_payments(frequency);
    CREATE INDEX IF NOT EXISTS idx_recurring_payments_is_active ON recurring_payments(is_active);
    
    -- Payment Approvals indexes
    CREATE INDEX IF NOT EXISTS idx_payment_approvals_payment_id ON payment_approvals(payment_id);
    CREATE INDEX IF NOT EXISTS idx_payment_approvals_user_id ON payment_approvals(user_id);
    CREATE INDEX IF NOT EXISTS idx_payment_approvals_status ON payment_approvals(status);
    CREATE INDEX IF NOT EXISTS idx_payment_approvals_pending ON payment_approvals(user_id, status) WHERE status = 'pending';
    
    -- Merchant Directory indexes
    CREATE INDEX IF NOT EXISTS idx_merchant_directory_merchant_code ON merchant_directory(merchant_code);
    CREATE INDEX IF NOT EXISTS idx_merchant_directory_name ON merchant_directory(name);
    CREATE INDEX IF NOT EXISTS idx_merchant_directory_category ON merchant_directory(category);
    CREATE INDEX IF NOT EXISTS idx_merchant_directory_is_active ON merchant_directory(is_active) WHERE is_active = TRUE;
    
    -- Payment Notifications indexes
    CREATE INDEX IF NOT EXISTS idx_payment_notifications_payment_id ON payment_notifications(payment_id);
    CREATE INDEX IF NOT EXISTS idx_payment_notifications_user_id ON payment_notifications(user_id);
    CREATE INDEX IF NOT EXISTS idx_payment_notifications_status ON payment_notifications(status);
    CREATE INDEX IF NOT EXISTS idx_payment_notifications_created_at ON payment_notifications(created_at DESC);
    
    -- Create triggers for updated_at columns
    CREATE OR REPLACE FUNCTION update_updated_at_column()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = CURRENT_TIMESTAMP;
        RETURN NEW;
    END;
    $$ language 'plpgsql';
    
    -- Apply updated_at triggers to all tables
    CREATE TRIGGER update_payment_methods_updated_at BEFORE UPDATE ON payment_methods 
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
        
    CREATE TRIGGER update_payments_updated_at BEFORE UPDATE ON payments 
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
        
    CREATE TRIGGER update_recurring_payments_updated_at BEFORE UPDATE ON recurring_payments 
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
        
    CREATE TRIGGER update_payment_approvals_updated_at BEFORE UPDATE ON payment_approvals 
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
        
    CREATE TRIGGER update_merchant_directory_updated_at BEFORE UPDATE ON merchant_directory 
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
        
    CREATE TRIGGER update_payment_notifications_updated_at BEFORE UPDATE ON payment_notifications 
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    
    -- Insert sample merchant data
    INSERT INTO merchant_directory (merchant_code, name, display_name, category, subcategory, processing_time, supports_instant_payment) VALUES
    ('PGE', 'Pacific Gas and Electric Company', 'PG&E', 'Utilities', 'Gas & Electric', '1-2 business days', FALSE),
    ('ATT', 'AT&T Inc.', 'AT&T', 'Utilities', 'Telecommunications', '1-2 business days', TRUE),
    ('COMCAST', 'Comcast Corporation', 'Comcast Xfinity', 'Utilities', 'Internet & Cable', '1-2 business days', FALSE),
    ('CHASE_CC', 'JPMorgan Chase Bank', 'Chase Credit Card', 'Credit Cards', 'Bank Credit Card', 'Same day', TRUE),
    ('BOFA_CC', 'Bank of America', 'Bank of America Credit Card', 'Credit Cards', 'Bank Credit Card', 'Same day', TRUE),
    ('AMEX', 'American Express Company', 'American Express', 'Credit Cards', 'Charge Card', 'Same day', TRUE),
    ('WELLS_MORTGAGE', 'Wells Fargo Bank', 'Wells Fargo Mortgage', 'Mortgage', 'Home Loan', '1-2 business days', FALSE),
    ('STATE_FARM', 'State Farm Insurance', 'State Farm', 'Insurance', 'Auto Insurance', '1-2 business days', FALSE),
    ('GEICO', 'Government Employees Insurance Company', 'GEICO', 'Insurance', 'Auto Insurance', '1-2 business days', FALSE)
    ON CONFLICT (merchant_code) DO NOTHING;
    """
    
    try:
        with engine.begin() as conn:
            # Execute the migration SQL
            conn.execute(text(migration_sql))
            
            # Log success
            logger.info("Successfully created payment system tables and indexes")
            logger.info("Migration 001_add_payment_tables completed successfully")
            
    except Exception as e:
        logger.error(f"Error executing payment tables migration: {str(e)}")
        raise e

def downgrade():
    """Rollback the migration - drop payment tables"""
    
    rollback_sql = """
    -- Drop triggers first
    DROP TRIGGER IF EXISTS update_payment_methods_updated_at ON payment_methods;
    DROP TRIGGER IF EXISTS update_payments_updated_at ON payments;
    DROP TRIGGER IF EXISTS update_recurring_payments_updated_at ON recurring_payments;
    DROP TRIGGER IF EXISTS update_payment_approvals_updated_at ON payment_approvals;
    DROP TRIGGER IF EXISTS update_merchant_directory_updated_at ON merchant_directory;
    DROP TRIGGER IF EXISTS update_payment_notifications_updated_at ON payment_notifications;
    
    -- Drop function
    DROP FUNCTION IF EXISTS update_updated_at_column();
    
    -- Drop tables in reverse dependency order
    DROP TABLE IF EXISTS payment_notifications;
    DROP TABLE IF EXISTS payment_approvals;
    DROP TABLE IF EXISTS recurring_payments;
    DROP TABLE IF EXISTS payments;
    DROP TABLE IF EXISTS merchant_directory;
    DROP TABLE IF EXISTS payment_methods;
    """
    
    try:
        with engine.begin() as conn:
            conn.execute(text(rollback_sql))
            logger.info("Successfully rolled back payment system tables")
            logger.info("Migration 001_add_payment_tables rollback completed successfully")
            
    except Exception as e:
        logger.error(f"Error rolling back payment tables migration: {str(e)}")
        raise e

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        print("Rolling back payment tables migration...")
        downgrade()
        print("Rollback completed successfully")
    else:
        print("Applying payment tables migration...")
        upgrade()
        print("Migration completed successfully")