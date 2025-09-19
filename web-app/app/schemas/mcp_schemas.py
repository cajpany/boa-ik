"""
MCP Server Response Schemas
Pydantic models for validating and transforming MCP server responses
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from decimal import Decimal

class MCPHealthResponse(BaseModel):
    """MCP Server health check response"""
    status: str = Field(..., description="Health status")
    timestamp: Optional[datetime] = None
    version: Optional[str] = None
    uptime: Optional[int] = None
    dependencies: Optional[Dict[str, str]] = None
    
    @validator('status')
    def validate_status(cls, v):
        if v not in ['healthy', 'unhealthy', 'degraded']:
            return 'unknown'
        return v

class MCPStatusResponse(BaseModel):
    """MCP protocol status response"""
    mcp_version: Optional[str] = None
    connected_services: Optional[List[str]] = None
    active_connections: Optional[int] = None
    last_check: Optional[datetime] = None
    error_count: Optional[int] = 0

class AccountBalance(BaseModel):
    """Account balance information"""
    account_id: str = Field(..., description="Account identifier")
    account_type: Optional[str] = Field(default="checking", description="Type of account")
    balance: Decimal = Field(..., description="Account balance")
    currency: str = Field(default="USD", description="Currency code")
    available_balance: Optional[Decimal] = None
    pending_balance: Optional[Decimal] = None
    last_updated: Optional[datetime] = None
    
    @validator('balance', 'available_balance', 'pending_balance', pre=True)
    def parse_balance(cls, v):
        if v is None:
            return None
        # Handle string or float conversion to Decimal
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0.00')

class Transaction(BaseModel):
    """Transaction information"""
    transaction_id: str = Field(..., description="Transaction identifier")
    account_id: Optional[str] = None
    amount: Decimal = Field(..., description="Transaction amount")
    currency: str = Field(default="USD")
    description: str = Field(..., description="Transaction description")
    merchant: Optional[str] = None
    category: Optional[str] = None
    date: datetime = Field(..., description="Transaction date")
    transaction_type: Optional[str] = None  # credit, debit, transfer
    status: str = Field(default="completed")
    
    # AI-related fields
    ai_category: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_reasoning: Optional[str] = None
    
    @validator('amount', pre=True)
    def parse_amount(cls, v):
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0.00')
    
    @validator('date', pre=True)
    def parse_date(cls, v):
        if isinstance(v, str):
            # Try multiple date formats
            for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%Y-%m-%dT%H:%M:%S']:
                try:
                    return datetime.strptime(v, fmt)
                except ValueError:
                    continue
            # If parsing fails, return current time
            return datetime.now()
        return v

class UserProfileResponse(BaseModel):
    """User profile from Bank of Anthos"""
    user_id: str = Field(..., description="User identifier")
    username: str = Field(..., description="Username")
    email: Optional[str] = None
    full_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[Dict[str, str]] = None
    account_ids: Optional[List[str]] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    
    @validator('account_ids', pre=True)
    def ensure_list(cls, v):
        if v is None:
            return []
        if isinstance(v, str):
            return [v]
        return v

class ContactInfo(BaseModel):
    """Contact information"""
    contact_id: str = Field(..., description="Contact identifier")
    username: str = Field(..., description="Contact username")
    full_name: Optional[str] = None
    email: Optional[str] = None
    account_id: Optional[str] = None
    is_favorite: bool = Field(default=False)
    last_transaction_date: Optional[datetime] = None

class UserDataResponse(BaseModel):
    """Comprehensive user data from MCP"""
    user: UserProfileResponse
    accounts: List[AccountBalance] = Field(default_factory=list)
    recent_transactions: List[Transaction] = Field(default_factory=list)
    contacts: List[ContactInfo] = Field(default_factory=list)
    total_balance: Decimal = Field(default=Decimal('0.00'))
    
    @validator('total_balance', pre=True)
    def parse_total_balance(cls, v):
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0.00')

class TransactionAnalysisResponse(BaseModel):
    """Transaction analysis data optimized for AI"""
    username: str
    analysis_period_days: int = Field(default=30)
    transactions: List[Transaction] = Field(default_factory=list)
    total_transactions: int = Field(default=0)
    total_amount: Decimal = Field(default=Decimal('0.00'))
    categories: Dict[str, int] = Field(default_factory=dict)
    merchants: Dict[str, int] = Field(default_factory=dict)
    date_range: Dict[str, Optional[datetime]] = Field(default_factory=dict)
    
    @validator('total_amount', pre=True)
    def parse_total_amount(cls, v):
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0.00')

# Error response schemas
class MCPErrorResponse(BaseModel):
    """MCP server error response"""
    error: str = Field(..., description="Error message")
    code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    request_id: Optional[str] = None

class MCPTimeoutResponse(BaseModel):
    """MCP server timeout response"""
    error: str = Field(default="Request timeout")
    timeout_seconds: int = Field(..., description="Timeout duration")
    endpoint: str = Field(..., description="Endpoint that timed out")
    timestamp: datetime = Field(default_factory=datetime.now)