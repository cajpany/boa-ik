"""
Payment Pydantic Schemas for API Request/Response Validation
Handles validation for payment operations, transfers, and approvals
"""
from pydantic import BaseModel, Field, validator, root_validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime, date
from decimal import Decimal
import uuid
from enum import Enum

# Import enums from models for consistency
class PaymentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class PaymentType(str, Enum):
    INTERNAL_TRANSFER = "internal_transfer"
    EXTERNAL_PAYMENT = "external_payment"
    BILL_PAYMENT = "bill_payment"
    RECURRING_PAYMENT = "recurring_payment"

class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_APPROVED = "auto_approved"

class RecurringFrequency(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"

# Base Schemas
class PaymentMethodBase(BaseModel):
    """Base payment method schema"""
    account_number: str = Field(..., min_length=4, max_length=50, description="Account number")
    routing_number: str = Field(..., min_length=9, max_length=9, description="9-digit routing number")
    account_name: Optional[str] = Field(None, max_length=200, description="Human-readable account name")
    account_type: Optional[str] = Field("checking", description="Account type (checking, savings, etc.)")
    method_type: str = Field(..., description="Payment method type (internal, external)")
    is_primary: bool = Field(False, description="Whether this is the primary payment method")
    
    @validator('routing_number')
    def validate_routing_number(cls, v):
        if not v.isdigit():
            raise ValueError('Routing number must be numeric')
        if len(v) != 9:
            raise ValueError('Routing number must be exactly 9 digits')
        return v

class PaymentMethodCreate(PaymentMethodBase):
    """Schema for creating a new payment method"""
    pass

class PaymentMethodResponse(PaymentMethodBase):
    """Schema for payment method API response"""
    id: int
    user_id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True

# Transfer/Payment Request Schemas
class InternalTransferRequest(BaseModel):
    """Schema for internal money transfer request"""
    from_account_id: Optional[int] = Field(None, description="Source payment method ID (null = primary)")
    to_account_id: int = Field(..., description="Destination payment method ID")
    amount: float = Field(..., gt=0, le=10000, description="Transfer amount in USD")
    description: Optional[str] = Field(None, max_length=500, description="Transfer description")
    
    @validator('amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be greater than 0')
        if v > 10000:
            raise ValueError('Amount cannot exceed $10,000')
        # Ensure we can represent in cents
        cents = int(v * 100)
        if abs(cents / 100.0 - v) > 0.001:
            raise ValueError('Amount has too many decimal places')
        return round(v, 2)

class ExternalPaymentRequest(BaseModel):
    """Schema for external payment request"""
    from_account_id: Optional[int] = Field(None, description="Source payment method ID (null = primary)")
    recipient_name: str = Field(..., min_length=1, max_length=200, description="Recipient name")
    recipient_account: str = Field(..., min_length=4, max_length=50, description="Recipient account number")
    recipient_routing: str = Field(..., min_length=9, max_length=9, description="Recipient routing number")
    merchant_name: Optional[str] = Field(None, max_length=200, description="Merchant/company name")
    amount: float = Field(..., gt=0, le=50000, description="Payment amount in USD")
    description: Optional[str] = Field(None, max_length=500, description="Payment description")
    payment_type: PaymentType = Field(PaymentType.EXTERNAL_PAYMENT, description="Payment type")
    
    @validator('recipient_routing')
    def validate_recipient_routing(cls, v):
        if not v.isdigit():
            raise ValueError('Recipient routing number must be numeric')
        if len(v) != 9:
            raise ValueError('Recipient routing number must be exactly 9 digits')
        return v
    
    @validator('amount')
    def validate_payment_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be greater than 0')
        if v > 50000:
            raise ValueError('External payment amount cannot exceed $50,000')
        return round(v, 2)

class RecurringPaymentRequest(BaseModel):
    """Schema for setting up recurring payment"""
    name: str = Field(..., min_length=1, max_length=200, description="Payment name (e.g., 'Rent Payment')")
    description: Optional[str] = Field(None, max_length=500, description="Payment description")
    payment_method_id: int = Field(..., description="Source payment method ID")
    recipient_name: str = Field(..., min_length=1, max_length=200, description="Recipient name")
    recipient_account: Optional[str] = Field(None, max_length=50, description="Recipient account number")
    recipient_routing: Optional[str] = Field(None, max_length=9, description="Recipient routing number")
    merchant_name: Optional[str] = Field(None, max_length=200, description="Merchant/company name")
    amount: float = Field(..., gt=0, le=10000, description="Payment amount in USD")
    frequency: RecurringFrequency = Field(..., description="Payment frequency")
    start_date: date = Field(..., description="First payment date")
    end_date: Optional[date] = Field(None, description="Last payment date (null = indefinite)")
    auto_approve: bool = Field(False, description="Skip approval process for recurring payments")
    
    @validator('end_date')
    def validate_end_date(cls, v, values):
        if v and 'start_date' in values and v <= values['start_date']:
            raise ValueError('End date must be after start date')
        return v
    
    @validator('start_date')
    def validate_start_date(cls, v):
        if v < date.today():
            raise ValueError('Start date cannot be in the past')
        return v

# Payment Response Schemas
class PaymentResponse(BaseModel):
    """Schema for payment API response"""
    id: int
    user_id: str
    payment_uuid: str
    external_transaction_id: Optional[str]
    payment_type: str
    amount: float
    currency: str
    description: Optional[str]
    recipient_name: Optional[str]
    merchant_name: Optional[str]
    status: str
    requires_approval: bool
    ai_category: Optional[str]
    ai_confidence: Optional[float]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        orm_mode = True

class RecurringPaymentResponse(BaseModel):
    """Schema for recurring payment response"""
    id: int
    user_id: str
    name: str
    description: Optional[str]
    recipient_name: str
    merchant_name: Optional[str]
    amount: float
    frequency: str
    start_date: date
    end_date: Optional[date]
    next_payment_date: date
    last_payment_date: Optional[date]
    is_active: bool
    auto_approve: bool
    current_failures: int
    ai_category: Optional[str]
    created_at: datetime
    
    class Config:
        orm_mode = True

# Approval Schemas
class PaymentApprovalRequest(BaseModel):
    """Schema for payment approval decision"""
    approval_id: int = Field(..., description="Approval request ID")
    decision: ApprovalStatus = Field(..., description="Approval decision")
    reason: Optional[str] = Field(None, max_length=500, description="Reason for decision")

class PaymentApprovalResponse(BaseModel):
    """Schema for payment approval response"""
    id: int
    user_id: str
    approval_uuid: str
    payment_id: Optional[int]
    status: str
    approval_threshold: Optional[float]
    risk_score: Optional[float]
    approval_reason: Optional[str]
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    expires_at: datetime
    created_at: datetime
    
    class Config:
        orm_mode = True

# Payment History and Analytics Schemas
class PaymentHistoryFilter(BaseModel):
    """Schema for payment history filtering"""
    start_date: Optional[date] = Field(None, description="Filter payments from this date")
    end_date: Optional[date] = Field(None, description="Filter payments until this date")
    payment_type: Optional[PaymentType] = Field(None, description="Filter by payment type")
    status: Optional[PaymentStatus] = Field(None, description="Filter by payment status")
    min_amount: Optional[float] = Field(None, ge=0, description="Minimum payment amount")
    max_amount: Optional[float] = Field(None, ge=0, description="Maximum payment amount")
    merchant_name: Optional[str] = Field(None, description="Filter by merchant name")
    category: Optional[str] = Field(None, description="Filter by AI category")
    limit: Optional[int] = Field(50, ge=1, le=500, description="Maximum number of results")
    offset: Optional[int] = Field(0, ge=0, description="Results offset for pagination")
    
    @validator('end_date')
    def validate_date_range(cls, v, values):
        if v and 'start_date' in values and values['start_date'] and v < values['start_date']:
            raise ValueError('End date must be after start date')
        return v

class PaymentSummary(BaseModel):
    """Schema for payment summary statistics"""
    total_payments: int
    total_amount: float
    successful_payments: int
    failed_payments: int
    pending_payments: int
    average_amount: float
    categories: Dict[str, float]  # category -> total amount
    
class MerchantSuggestion(BaseModel):
    """Schema for merchant autocomplete suggestions"""
    id: int
    merchant_name: str
    merchant_category: Optional[str]
    default_account: Optional[str]
    default_routing: Optional[str]
    usage_count: int
    typical_amount_range: Optional[str]

# Bank of Anthos Integration Schemas
class BankTransactionRequest(BaseModel):
    """Schema for Bank of Anthos ledgerwriter API request"""
    fromAccountNum: str = Field(..., description="Source account number")
    fromRoutingNum: str = Field(..., description="Source routing number")
    toAccountNum: str = Field(..., description="Destination account number")
    toRoutingNum: str = Field(..., description="Destination routing number")
    amount: int = Field(..., description="Amount in cents")
    uuid: str = Field(..., description="Unique request ID for deduplication")
    
    @classmethod
    def from_payment_request(cls, payment_req: Union[InternalTransferRequest, ExternalPaymentRequest], 
                           from_method: PaymentMethodResponse, to_method: Optional[PaymentMethodResponse] = None):
        """Convert payment request to Bank of Anthos format"""
        # Generate unique UUID for this transaction
        transaction_uuid = str(uuid.uuid4())
        
        # Convert amount to cents
        amount_cents = int(payment_req.amount * 100)
        
        if isinstance(payment_req, InternalTransferRequest):
            if not to_method:
                raise ValueError("to_method required for internal transfer")
            return cls(
                fromAccountNum=from_method.account_number,
                fromRoutingNum=from_method.routing_number,
                toAccountNum=to_method.account_number,
                toRoutingNum=to_method.routing_number,
                amount=amount_cents,
                uuid=transaction_uuid
            )
        else:  # ExternalPaymentRequest
            return cls(
                fromAccountNum=from_method.account_number,
                fromRoutingNum=from_method.routing_number,
                toAccountNum=payment_req.recipient_account,
                toRoutingNum=payment_req.recipient_routing,
                amount=amount_cents,
                uuid=transaction_uuid
            )

class BankTransactionResponse(BaseModel):
    """Schema for Bank of Anthos API response"""
    success: bool
    transaction_id: Optional[str] = None
    status_code: int
    message: str
    timestamp: datetime

# Error Response Schemas
class PaymentError(BaseModel):
    """Schema for payment error responses"""
    error_code: str
    error_message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class ValidationError(BaseModel):
    """Schema for validation error responses"""
    field: str
    message: str
    invalid_value: Optional[str] = None

# Batch Operation Schemas
class BatchPaymentRequest(BaseModel):
    """Schema for batch payment processing"""
    payments: List[Union[InternalTransferRequest, ExternalPaymentRequest]] = Field(..., max_items=10)
    batch_name: Optional[str] = Field(None, description="Optional batch identifier")
    
class BatchPaymentResponse(BaseModel):
    """Schema for batch payment response"""
    batch_id: str
    total_payments: int
    successful_payments: int
    failed_payments: int
    results: List[Dict[str, Any]]
    
# Analytics Integration Schemas
class PaymentAnalyticsRequest(BaseModel):
    """Schema for requesting payment analytics from AI agent"""
    user_id: str
    include_predictions: bool = Field(True, description="Include AI spending predictions")
    include_categories: bool = Field(True, description="Include AI categorization")
    date_range_days: int = Field(90, ge=1, le=365, description="Days of history to analyze")

class PaymentAnalyticsResponse(BaseModel):
    """Schema for payment analytics response from AI agent"""
    user_id: str
    analysis_date: datetime
    total_payments: int
    spending_by_category: Dict[str, float]
    predicted_next_month: float
    budget_recommendations: List[Dict[str, Any]]
    unusual_patterns: List[str]
    ai_insights: List[str]