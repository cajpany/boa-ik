"""
Fraud Detection Database Models
Models for storing fraud detection results, risk scores, and anomaly detection data
"""

from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, JSON
from sqlalchemy import ForeignKey, Index, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import uuid
from datetime import datetime
from typing import Dict, Any, Optional


class FraudScore(Base):
    """
    Real-time fraud scores for transactions
    Stores AI-generated risk scores and analysis
    """
    __tablename__ = "fraud_scores"
    
    # Primary identifiers
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transaction_id = Column(String(255), unique=True, nullable=False, index=True)
    payment_id = Column(UUID(as_uuid=True), ForeignKey('payments.id'), nullable=True)
    user_id = Column(String(255), nullable=False, index=True)
    
    # Fraud scoring
    fraud_score = Column(Float, nullable=False)  # 0.0 to 1.0 (1.0 = highest fraud risk)
    risk_level = Column(String(20), nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    confidence_score = Column(Float, nullable=False, default=0.0)  # AI confidence 0.0-1.0
    
    # Risk factors
    risk_factors = Column(JSON, nullable=True)  # List of detected risk factors
    risk_reasons = Column(JSON, nullable=True)  # Detailed explanations
    anomaly_flags = Column(JSON, nullable=True)  # Specific anomaly indicators
    
    # Transaction context
    transaction_amount = Column(Float, nullable=False)
    transaction_type = Column(String(50), nullable=False)
    merchant_name = Column(String(255), nullable=True)
    transaction_location = Column(String(255), nullable=True)
    
    # Behavioral analysis
    velocity_score = Column(Float, nullable=True)  # Transaction velocity risk
    pattern_score = Column(Float, nullable=True)  # Pattern deviation risk
    historical_score = Column(Float, nullable=True)  # Historical behavior comparison
    location_score = Column(Float, nullable=True)  # Location-based risk
    
    # AI analysis details
    ai_model_version = Column(String(50), nullable=False, default='gemini-1.5')
    analysis_time_ms = Column(Integer, nullable=False, default=0)
    ai_reasoning = Column(Text, nullable=True)
    
    # Decision and actions
    recommended_action = Column(String(20), nullable=False)  # ALLOW, REVIEW, BLOCK
    auto_blocked = Column(Boolean, default=False)
    requires_approval = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    expires_at = Column(DateTime, nullable=True)  # TTL for fraud scores
    
    # Constraints
    __table_args__ = (
        CheckConstraint('fraud_score >= 0.0 AND fraud_score <= 1.0', 
                       name='fraud_score_range'),
        CheckConstraint('confidence_score >= 0.0 AND confidence_score <= 1.0', 
                       name='confidence_score_range'),
        CheckConstraint('risk_level IN (\'LOW\', \'MEDIUM\', \'HIGH\', \'CRITICAL\')', 
                       name='valid_risk_level'),
        CheckConstraint('recommended_action IN (\'ALLOW\', \'REVIEW\', \'BLOCK\')', 
                       name='valid_recommended_action'),
        Index('idx_fraud_scores_user_created', user_id, created_at.desc()),
        Index('idx_fraud_scores_risk_level', risk_level),
        Index('idx_fraud_scores_auto_blocked', auto_blocked),
    )


class BehavioralProfile(Base):
    """
    User behavioral profiles for anomaly detection
    Stores learned patterns and baselines for each user
    """
    __tablename__ = "behavioral_profiles"
    
    # Primary identifiers
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String(255), unique=True, nullable=False, index=True)
    
    # Spending patterns baseline
    avg_transaction_amount = Column(Float, nullable=True)
    typical_transaction_count_daily = Column(Integer, nullable=True)
    typical_transaction_count_weekly = Column(Integer, nullable=True)
    common_merchants = Column(JSON, nullable=True)  # Frequently used merchants
    common_categories = Column(JSON, nullable=True)  # Spending categories
    
    # Temporal patterns
    active_hours = Column(JSON, nullable=True)  # Typical transaction hours
    active_days = Column(JSON, nullable=True)  # Typical transaction days
    seasonal_patterns = Column(JSON, nullable=True)  # Seasonal spending patterns
    
    # Geographic patterns
    common_locations = Column(JSON, nullable=True)  # Frequently used locations
    home_location = Column(String(255), nullable=True)
    travel_frequency = Column(Float, nullable=True)
    
    # Risk indicators
    historical_fraud_attempts = Column(Integer, default=0)
    account_age_days = Column(Integer, nullable=True)
    trust_score = Column(Float, nullable=True, default=0.5)  # 0.0-1.0
    
    # Learning metadata
    profile_completeness = Column(Float, default=0.0)  # How complete the profile is
    last_learned_from_transactions = Column(Integer, default=0)  # Number of transactions learned from
    learning_confidence = Column(Float, default=0.0)  # Confidence in learned patterns
    
    # Update tracking
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_transaction_date = Column(DateTime, nullable=True)
    
    # Constraints
    __table_args__ = (
        CheckConstraint('trust_score >= 0.0 AND trust_score <= 1.0', 
                       name='trust_score_range'),
        CheckConstraint('profile_completeness >= 0.0 AND profile_completeness <= 1.0', 
                       name='profile_completeness_range'),
        CheckConstraint('learning_confidence >= 0.0 AND learning_confidence <= 1.0', 
                       name='learning_confidence_range'),
        Index('idx_behavioral_profiles_updated', updated_at.desc()),
        Index('idx_behavioral_profiles_trust_score', trust_score),
    )


class FraudAlert(Base):
    """
    Fraud detection alerts and notifications
    Stores alerts generated by the fraud detection system
    """
    __tablename__ = "fraud_alerts"
    
    # Primary identifiers
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id = Column(String(100), unique=True, nullable=False)  # Human-readable alert ID
    user_id = Column(String(255), nullable=False, index=True)
    fraud_score_id = Column(UUID(as_uuid=True), ForeignKey('fraud_scores.id'), nullable=True)
    
    # Alert details
    alert_type = Column(String(50), nullable=False)  # SUSPICIOUS_TRANSACTION, VELOCITY_EXCEEDED, etc.
    severity = Column(String(20), nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Context
    trigger_conditions = Column(JSON, nullable=True)  # What triggered this alert
    affected_transactions = Column(JSON, nullable=True)  # Related transaction IDs
    risk_factors = Column(JSON, nullable=True)  # Risk factors that contributed
    
    # Response tracking
    status = Column(String(20), default='OPEN')  # OPEN, INVESTIGATING, RESOLVED, FALSE_POSITIVE
    assigned_to = Column(String(255), nullable=True)  # User/system handling the alert
    resolution_notes = Column(Text, nullable=True)
    auto_resolved = Column(Boolean, default=False)
    
    # Actions taken
    actions_taken = Column(JSON, nullable=True)  # List of actions (block, notify, etc.)
    user_notified = Column(Boolean, default=False)
    admin_notified = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    resolved_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    
    # Relationships
    fraud_score = relationship("FraudScore", backref="alerts")
    
    # Constraints
    __table_args__ = (
        CheckConstraint('severity IN (\'LOW\', \'MEDIUM\', \'HIGH\', \'CRITICAL\')', 
                       name='valid_severity'),
        CheckConstraint('status IN (\'OPEN\', \'INVESTIGATING\', \'RESOLVED\', \'FALSE_POSITIVE\')', 
                       name='valid_status'),
        Index('idx_fraud_alerts_user_created', user_id, created_at.desc()),
        Index('idx_fraud_alerts_severity_status', severity, status),
        Index('idx_fraud_alerts_type', alert_type),
    )


class FraudRule(Base):
    """
    Configurable fraud detection rules
    Allows for dynamic fraud detection rule management
    """
    __tablename__ = "fraud_rules"
    
    # Primary identifiers
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_name = Column(String(100), unique=True, nullable=False)
    rule_type = Column(String(50), nullable=False)  # AMOUNT_THRESHOLD, VELOCITY, LOCATION, etc.
    
    # Rule configuration
    conditions = Column(JSON, nullable=False)  # Rule conditions as JSON
    thresholds = Column(JSON, nullable=False)  # Threshold values
    risk_weight = Column(Float, default=1.0)  # Weight in overall risk calculation
    
    # Actions
    triggered_action = Column(String(20), nullable=False)  # ALERT, BLOCK, REVIEW
    alert_severity = Column(String(20), default='MEDIUM')
    auto_block_threshold = Column(Float, nullable=True)  # Auto-block above this score
    
    # Rule metadata
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=True)  # Rule category for organization
    tags = Column(JSON, nullable=True)  # Tags for rule management
    
    # Status and control
    is_active = Column(Boolean, default=True)
    is_machine_generated = Column(Boolean, default=False)  # AI-generated rule
    priority = Column(Integer, default=100)  # Execution priority (lower = higher priority)
    
    # Performance tracking
    times_triggered = Column(Integer, default=0)
    false_positive_rate = Column(Float, nullable=True)
    effectiveness_score = Column(Float, nullable=True)
    
    # Metadata
    created_by = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_triggered_at = Column(DateTime, nullable=True)
    
    # Constraints
    __table_args__ = (
        CheckConstraint('risk_weight >= 0.0 AND risk_weight <= 10.0', 
                       name='risk_weight_range'),
        CheckConstraint('triggered_action IN (\'ALERT\', \'BLOCK\', \'REVIEW\')', 
                       name='valid_triggered_action'),
        CheckConstraint('alert_severity IN (\'LOW\', \'MEDIUM\', \'HIGH\', \'CRITICAL\')', 
                       name='valid_alert_severity'),
        Index('idx_fraud_rules_active_priority', is_active, priority),
        Index('idx_fraud_rules_type_category', rule_type, category),
    )


class FraudAuditLog(Base):
    """
    Audit log for fraud detection activities
    Tracks all fraud detection decisions and actions for compliance
    """
    __tablename__ = "fraud_audit_log"
    
    # Primary identifiers
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(String(100), unique=True, nullable=False)
    
    # Event details
    event_type = Column(String(50), nullable=False)  # TRANSACTION_SCORED, RULE_TRIGGERED, etc.
    event_source = Column(String(50), nullable=False)  # AI_AGENT, FRAUD_ENGINE, MANUAL, etc.
    
    # Context
    user_id = Column(String(255), nullable=True, index=True)
    transaction_id = Column(String(255), nullable=True, index=True)
    fraud_score_id = Column(UUID(as_uuid=True), nullable=True)
    rule_id = Column(UUID(as_uuid=True), nullable=True)
    
    # Event data
    event_data = Column(JSON, nullable=False)  # Full event details
    before_state = Column(JSON, nullable=True)  # State before the event
    after_state = Column(JSON, nullable=True)  # State after the event
    
    # Decision tracking
    decision_made = Column(String(100), nullable=True)  # Decision that was made
    decision_reason = Column(Text, nullable=True)  # Reason for the decision
    confidence_level = Column(Float, nullable=True)
    
    # Compliance
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(Text, nullable=True)
    session_id = Column(String(255), nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Constraints
    __table_args__ = (
        CheckConstraint('confidence_level IS NULL OR (confidence_level >= 0.0 AND confidence_level <= 1.0)', 
                       name='confidence_level_range'),
        Index('idx_fraud_audit_log_created', created_at.desc()),
        Index('idx_fraud_audit_log_event_type', event_type),
        Index('idx_fraud_audit_log_user_transaction', user_id, transaction_id),
    )


# Utility functions for fraud detection models

def create_fraud_score_entry(
    transaction_id: str,
    user_id: str,
    fraud_score: float,
    risk_level: str,
    transaction_amount: float,
    transaction_type: str,
    risk_factors: Optional[Dict[str, Any]] = None,
    **kwargs
) -> FraudScore:
    """
    Helper function to create a fraud score entry
    """
    return FraudScore(
        transaction_id=transaction_id,
        user_id=user_id,
        fraud_score=fraud_score,
        risk_level=risk_level,
        transaction_amount=transaction_amount,
        transaction_type=transaction_type,
        risk_factors=risk_factors or {},
        **kwargs
    )


def create_fraud_alert(
    alert_type: str,
    severity: str,
    user_id: str,
    title: str,
    description: str,
    **kwargs
) -> FraudAlert:
    """
    Helper function to create a fraud alert
    """
    alert_id = f"FRAUD-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    
    return FraudAlert(
        alert_id=alert_id,
        alert_type=alert_type,
        severity=severity,
        user_id=user_id,
        title=title,
        description=description,
        **kwargs
    )


def log_fraud_event(
    event_type: str,
    event_source: str,
    event_data: Dict[str, Any],
    user_id: Optional[str] = None,
    transaction_id: Optional[str] = None,
    **kwargs
) -> FraudAuditLog:
    """
    Helper function to log fraud detection events
    """
    event_id = f"EVT-{datetime.now().strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:8]}"
    
    return FraudAuditLog(
        event_id=event_id,
        event_type=event_type,
        event_source=event_source,
        user_id=user_id,
        transaction_id=transaction_id,
        event_data=event_data,
        **kwargs
    )