"""
Pydantic schemas for data validation and serialization
"""
from .mcp_schemas import (
    MCPHealthResponse,
    MCPStatusResponse,
    UserProfileResponse,
    AccountBalance,
    Transaction,
    UserDataResponse,
    TransactionAnalysisResponse,
    ContactInfo
)

from .auth_schemas import (
    LoginRequest,
    SessionStatus,
    ProfileUpdate
)

from .ai_schemas import (
    SpendingAnalysisResponse,
    TransactionCategorizationResponse,
    TrendAnalysisResponse,
    RecommendationsResponse,
    AIHealthResponse,
    AIErrorResponse,
    AnalysisType,
    ConfidenceLevel,
    TransactionCategory,
    SpendingPattern,
    BudgetRecommendation,
    FinancialInsight,
    RiskAssessment,
    PersonalizedRecommendation
)

__all__ = [
    # MCP schemas
    "MCPHealthResponse",
    "MCPStatusResponse", 
    "UserProfileResponse",
    "AccountBalance",
    "Transaction",
    "UserDataResponse",
    "TransactionAnalysisResponse",
    "ContactInfo",
    
    # Auth schemas
    "LoginRequest",
    "SessionStatus",
    "ProfileUpdate",
    
    # AI schemas
    "SpendingAnalysisResponse",
    "TransactionCategorizationResponse",
    "TrendAnalysisResponse",
    "RecommendationsResponse",
    "AIHealthResponse",
    "AIErrorResponse",
    "AnalysisType",
    "ConfidenceLevel",
    "TransactionCategory",
    "SpendingPattern",
    "BudgetRecommendation",
    "FinancialInsight",
    "RiskAssessment",
    "PersonalizedRecommendation"
]
