"""
Payment-related database models
Supports internal transfers, external payments, recurring payments, and approval workflows
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum
import json

Base = declarative_base()

class PaymentStatus(str, Enum):
    """Payment status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class PaymentType(str, Enum):
    """Payment type enumeration"""
    INTERNAL_TRANSFER = "internal_transfer"
    EXTERNAL_PAYMENT = "external_payment"
    BILL_PAYMENT = "bill_payment"
    RECURRING_PAYMENT = "recurring_payment"

class ApprovalStatus(str, Enum):
    """Approval status enumeration"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_APPROVED = "auto_approved"

class RecurringFrequency(str, Enum):
    """Recurring payment frequency"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"

class PaymentMethod(Base):
    """
    User payment methods and account information
    Stores account numbers, routing numbers, and method preferences
    """
    __tablename__ = "payment_methods"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    
    # Account information
    account_number = Column(String(50), nullable=False)
    routing_number = Column(String(20), nullable=False)
    account_name = Column(String(200))
    account_type = Column(String(50))  # checking, savings, etc.
    
    # Method details
    method_type = Column(String(50), nullable=False)  # internal, external
    is_primary = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    payments_from = relationship("Payment", back_populates="from_method", foreign_keys="Payment.from_method_id")
    payments_to = relationship("Payment", back_populates="to_method", foreign_keys="Payment.to_method_id")
    recurring_payments = relationship("RecurringPayment", back_populates="payment_method")

class Payment(Base):
    """
    Individual payment records
    Tracks all payment transactions with full audit trail
    """
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    
    # Payment identification
    payment_uuid = Column(String(100), unique=True, nullable=False, index=True)  # For Bank of Anthos
    external_transaction_id = Column(String(100))  # From Bank of Anthos response
    
    # Payment details
    payment_type = Column(String(50), nullable=False)  # PaymentType enum
    amount = Column(Float, nullable=False)  # In dollars (convert to cents for Bank of Anthos)
    currency = Column(String(3), default="USD")
    description = Column(Text)
    
    # From/To information
    from_method_id = Column(Integer, ForeignKey("payment_methods.id"))
    to_method_id = Column(Integer, ForeignKey("payment_methods.id"))
    
    # External recipient info (for non-internal transfers)
    recipient_name = Column(String(200))
    recipient_account = Column(String(50))
    recipient_routing = Column(String(20))
    merchant_name = Column(String(200))
    
    # Status and processing
    status = Column(String(50), default=PaymentStatus.PENDING)  # PaymentStatus enum
    processing_started_at = Column(DateTime)
    completed_at = Column(DateTime)
    failed_reason = Column(Text)
    
    # Approval workflow
    requires_approval = Column(Boolean, default=False)
    approval_id = Column(Integer, ForeignKey("payment_approvals.id"), nullable=True)
    
    # Recurring payment reference
    recurring_payment_id = Column(Integer, ForeignKey("recurring_payments.id"), nullable=True)
    
    # AI and analytics
    ai_category = Column(String(100))  # AI-assigned category
    ai_confidence = Column(Float)  # AI categorization confidence
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    from_method = relationship("PaymentMethod", back_populates="payments_from", foreign_keys=[from_method_id])
    to_method = relationship("PaymentMethod", back_populates="payments_to", foreign_keys=[to_method_id])
    approval = relationship("PaymentApproval", back_populates="payment")
    recurring_payment = relationship("RecurringPayment", back_populates="payments")

class RecurringPayment(Base):
    """
    Recurring payment schedules and templates
    Stores payment templates that execute automatically
    """
    __tablename__ = "recurring_payments"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    
    # Schedule information
    name = Column(String(200), nullable=False)  # User-defined name (e.g., "Rent Payment")
    description = Column(Text)
    
    # Payment template (JSON format)
    payment_method_id = Column(Integer, ForeignKey("payment_methods.id"), nullable=False)
    recipient_name = Column(String(200), nullable=False)
    recipient_account = Column(String(50))
    recipient_routing = Column(String(20))
    merchant_name = Column(String(200))
    
    # Amount and frequency
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    frequency = Column(String(20), nullable=False)  # RecurringFrequency enum
    
    # Scheduling
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=True)  # Null = indefinite
    next_payment_date = Column(DateTime, nullable=False, index=True)
    last_payment_date = Column(DateTime, nullable=True)
    
    # Execution settings
    is_active = Column(Boolean, default=True)
    auto_approve = Column(Boolean, default=False)  # Skip approval for recurring
    max_failures = Column(Integer, default=3)
    current_failures = Column(Integer, default=0)
    
    # AI insights
    ai_suggested_amount = Column(Float)  # AI-predicted optimal amount
    ai_category = Column(String(100))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    payment_method = relationship("PaymentMethod", back_populates="recurring_payments")
    payments = relationship("Payment", back_populates="recurring_payment")
    approvals = relationship("PaymentApproval", back_populates="recurring_payment")

class PaymentApproval(Base):
    """
    Payment approval workflow
    Manages approval processes for large or unusual payments
    """
    __tablename__ = "payment_approvals"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    
    # Approval identification
    approval_uuid = Column(String(100), unique=True, nullable=False)
    
    # Payment reference
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=True)
    recurring_payment_id = Column(Integer, ForeignKey("recurring_payments.id"), nullable=True)
    
    # Approval details
    status = Column(String(50), default=ApprovalStatus.PENDING)  # ApprovalStatus enum
    approval_threshold = Column(Float)  # Amount that triggered approval
    risk_score = Column(Float)  # AI-calculated risk score
    
    # Approval reasoning
    approval_reason = Column(Text)  # Why approval is required
    ai_risk_factors = Column(Text)  # JSON list of AI-identified risks
    
    # Approval decision
    approved_by = Column(String(100))  # User ID who approved/rejected
    approved_at = Column(DateTime)
    rejection_reason = Column(Text)
    
    # Expiration
    expires_at = Column(DateTime, nullable=False)  # Auto-reject after this time
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    payment = relationship("Payment", back_populates="approval")
    recurring_payment = relationship("RecurringPayment", back_populates="approvals")

class MerchantDirectory(Base):
    """
    Directory of known merchants and payees
    Helps with autocomplete and payment categorization
    """
    __tablename__ = "merchant_directory"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Merchant information
    merchant_name = Column(String(200), nullable=False, index=True)
    merchant_category = Column(String(100))  # utilities, groceries, etc.
    
    # Payment details
    default_account = Column(String(50))
    default_routing = Column(String(20))
    website = Column(String(200))
    
    # Usage statistics
    usage_count = Column(Integer, default=0)
    last_used = Column(DateTime)
    
    # AI insights
    ai_category = Column(String(100))
    typical_amount_range = Column(String(50))  # "50-200" for amounts
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class PaymentNotification(Base):
    """
    Payment-related notifications and alerts
    Tracks user notifications for payment events
    """
    __tablename__ = "payment_notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    
    # Notification details
    notification_type = Column(String(50), nullable=False)  # payment_completed, approval_required, etc.
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    
    # Associated records
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=True)
    recurring_payment_id = Column(Integer, ForeignKey("recurring_payments.id"), nullable=True)
    approval_id = Column(Integer, ForeignKey("payment_approvals.id"), nullable=True)
    
    # Notification status
    is_read = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)
    sent_at = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    read_at = Column(DateTime)

# Utility functions for model management
def get_payment_models():
    """Return all payment-related model classes"""
    return [
        PaymentMethod,
        Payment,
        RecurringPayment,
        PaymentApproval,
        MerchantDirectory,
        PaymentNotification
    ]

def create_payment_tables(engine):
    """Create all payment tables in the database"""
    Base.metadata.create_all(bind=engine)
    
def drop_payment_tables(engine):
    """Drop all payment tables from the database"""
    Base.metadata.drop_all(bind=engine)