"""
AI Response Schemas
Pydantic models for AI analysis and insights responses
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from decimal import Decimal
from enum import Enum

class AnalysisType(str, Enum):
    """Types of AI analysis available"""
    SPENDING = "spending"
    TRENDS = "trends"
    RECOMMENDATIONS = "recommendations"
    BUDGET = "budget"
    RISK = "risk"
    CATEGORIZATION = "categorization"

class ConfidenceLevel(str, Enum):
    """Confidence levels for AI predictions"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class TransactionCategory(BaseModel):
    """AI-determined transaction category"""
    category: str = Field(..., description="Category name")
    subcategory: Optional[str] = None
    confidence: ConfidenceLevel = Field(..., description="Confidence level")
    reasoning: Optional[str] = Field(description="Why this category was chosen")
    tags: List[str] = Field(default_factory=list, description="Additional tags")

class SpendingPattern(BaseModel):
    """Spending pattern analysis"""
    category: str = Field(..., description="Spending category")
    total_amount: Decimal = Field(..., description="Total spent in category")
    transaction_count: int = Field(..., description="Number of transactions")
    average_amount: Decimal = Field(..., description="Average transaction amount")
    percentage_of_total: float = Field(..., description="Percentage of total spending")
    trend: str = Field(..., description="Increasing, decreasing, or stable")
    trend_percentage: Optional[float] = None
    
    @validator('total_amount', 'average_amount', pre=True)
    def parse_decimal(cls, v):
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0.00')

class BudgetRecommendation(BaseModel):
    """Budget recommendation from AI"""
    category: str = Field(..., description="Budget category")
    recommended_amount: Decimal = Field(..., description="Recommended monthly budget")
    current_spending: Decimal = Field(..., description="Current monthly spending")
    variance: Decimal = Field(..., description="Difference from recommendation")
    priority: str = Field(..., description="High, medium, or low priority")
    reasoning: str = Field(..., description="Why this budget is recommended")
    tips: List[str] = Field(default_factory=list, description="Money-saving tips")
    
    @validator('recommended_amount', 'current_spending', 'variance', pre=True)
    def parse_decimal(cls, v):
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0.00')

class FinancialInsight(BaseModel):
    """Individual financial insight"""
    title: str = Field(..., description="Insight title")
    description: str = Field(..., description="Detailed insight description")
    impact: str = Field(..., description="Positive, negative, or neutral")
    importance: str = Field(..., description="High, medium, or low")
    action_items: List[str] = Field(default_factory=list, description="Suggested actions")
    related_transactions: List[str] = Field(default_factory=list, description="Related transaction IDs")
    confidence: ConfidenceLevel = Field(..., description="AI confidence level")

class RiskAssessment(BaseModel):
    """Financial risk assessment"""
    risk_level: str = Field(..., description="Low, medium, or high risk")
    risk_score: float = Field(..., ge=0, le=100, description="Risk score 0-100")
    risk_factors: List[str] = Field(..., description="Identified risk factors")
    recommendations: List[str] = Field(..., description="Risk mitigation recommendations")
    affected_categories: List[str] = Field(default_factory=list)
    trend_analysis: Optional[str] = None
    
class SpendingAnalysisResponse(BaseModel):
    """Complete spending analysis response"""
    username: str
    analysis_period_days: int = Field(default=30)
    total_spending: Decimal = Field(..., description="Total spending in period")
    total_transactions: int = Field(..., description="Number of transactions analyzed")
    
    # Spending breakdown
    spending_patterns: List[SpendingPattern] = Field(default_factory=list)
    top_categories: List[Dict[str, Any]] = Field(default_factory=list)
    top_merchants: List[Dict[str, Any]] = Field(default_factory=list)
    
    # AI insights
    key_insights: List[FinancialInsight] = Field(default_factory=list)
    budget_recommendations: List[BudgetRecommendation] = Field(default_factory=list)
    risk_assessment: Optional[RiskAssessment] = None
    
    # Metadata
    analysis_timestamp: datetime = Field(default_factory=datetime.now)
    confidence_score: float = Field(default=0.0, ge=0, le=1.0)
    
    @validator('total_spending', pre=True)
    def parse_total_spending(cls, v):
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0.00')

class TransactionCategorizationResponse(BaseModel):
    """Response for transaction categorization requests"""
    request_id: str = Field(..., description="Unique request identifier")
    processed_count: int = Field(..., description="Number of transactions processed")
    successful_count: int = Field(..., description="Successfully categorized transactions")
    failed_count: int = Field(..., description="Failed categorizations")
    
    categorized_transactions: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Categorized transaction details"
    )
    
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    confidence_summary: Dict[str, int] = Field(
        default_factory=dict,
        description="Count by confidence level"
    )

class TrendAnalysisResponse(BaseModel):
    """Trend analysis response"""
    username: str
    analysis_period_days: int = Field(default=30)
    comparison_period_days: int = Field(default=30)
    
    # Spending trends
    spending_trend: str = Field(..., description="Overall trend: increasing/decreasing/stable")
    spending_change_percentage: float = Field(..., description="Percentage change in spending")
    spending_velocity: str = Field(..., description="Rate of change: accelerating/decelerating/steady")
    
    # Category trends
    category_trends: List[Dict[str, Any]] = Field(default_factory=list)
    emerging_categories: List[str] = Field(default_factory=list)
    declining_categories: List[str] = Field(default_factory=list)
    
    # Behavioral patterns
    spending_days_analysis: Dict[str, Any] = Field(default_factory=dict)
    seasonal_patterns: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Predictions
    predicted_monthly_spending: Decimal = Field(default=Decimal('0.00'))
    spending_forecast_confidence: float = Field(default=0.0, ge=0, le=1.0)
    
    analysis_timestamp: datetime = Field(default_factory=datetime.now)
    
    @validator('predicted_monthly_spending', pre=True)
    def parse_predicted_spending(cls, v):
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0.00')

class PersonalizedRecommendation(BaseModel):
    """Personalized financial recommendation"""
    recommendation_id: str = Field(..., description="Unique recommendation ID")
    title: str = Field(..., description="Recommendation title")
    description: str = Field(..., description="Detailed recommendation")
    category: str = Field(..., description="Recommendation category")
    priority: str = Field(..., description="High, medium, or low priority")
    
    # Impact estimation
    estimated_savings: Optional[Decimal] = None
    time_to_implement: str = Field(..., description="Immediate, short-term, long-term")
    difficulty: str = Field(..., description="Easy, moderate, difficult")
    
    # Supporting data
    supporting_data: Dict[str, Any] = Field(default_factory=dict)
    related_insights: List[str] = Field(default_factory=list)
    
    # Tracking
    is_actionable: bool = Field(default=True)
    expires_at: Optional[datetime] = None
    
    @validator('estimated_savings', pre=True)
    def parse_estimated_savings(cls, v):
        if v is None:
            return None
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return None

class RecommendationsResponse(BaseModel):
    """Complete recommendations response"""
    username: str
    recommendations: List[PersonalizedRecommendation] = Field(default_factory=list)
    total_potential_savings: Decimal = Field(default=Decimal('0.00'))
    recommendation_categories: List[str] = Field(default_factory=list)
    personalization_score: float = Field(default=0.0, ge=0, le=1.0)
    analysis_timestamp: datetime = Field(default_factory=datetime.now)
    
    @validator('total_potential_savings', pre=True)
    def parse_total_savings(cls, v):
        try:
            return Decimal(str(v))
        except (ValueError, TypeError):
            return Decimal('0.00')

# Error response schemas
class AIErrorResponse(BaseModel):
    """AI service error response"""
    error_type: str = Field(..., description="Type of error")
    error_message: str = Field(..., description="Human-readable error message")
    error_code: Optional[str] = None
    request_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    retry_suggested: bool = Field(default=False)
    retry_after_seconds: Optional[int] = None

class AIHealthResponse(BaseModel):
    """AI service health response"""
    status: str = Field(..., description="Health status")
    model_available: bool = Field(..., description="Whether AI model is available")
    api_quota_remaining: Optional[int] = None
    response_time_ms: Optional[int] = None
    last_successful_analysis: Optional[datetime] = None
    error_rate: Optional[float] = None
    
    @validator('status')
    def validate_status(cls, v):
        if v not in ['healthy', 'degraded', 'unhealthy']:
            return 'unknown'
        return v