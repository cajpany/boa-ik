"""
AI Results model for storing AI categorization and analysis
"""
from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base

class AITransactionResult(Base):
    """Store AI categorization results for transactions"""
    __tablename__ = "ai_transaction_results"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # User reference
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Transaction reference (from Bank of Anthos)
    transaction_id = Column(String(100), nullable=False, index=True)
    account_id = Column(String(100))
    
    # AI Results
    category = Column(String(100), nullable=False)
    confidence = Column(Float, default=0.0)  # 0.0 to 1.0
    reasoning = Column(Text)  # AI explanation
    
    # Source and override tracking
    source = Column(String(20), default="ai")  # 'ai' or 'manual'
    is_overridden = Column(Boolean, default=False)
    original_category = Column(String(100))  # If manually overridden
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationship
    user = relationship("User", backref="ai_results")
    
    def __repr__(self):
        return f"<AITransactionResult {self.transaction_id}: {self.category}>"

class AIInsight(Base):
    """Store AI-generated insights and recommendations"""
    __tablename__ = "ai_insights"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # User reference
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Insight details
    insight_type = Column(String(50), nullable=False)  # 'spending', 'budget', 'pattern'
    title = Column(String(255))
    description = Column(Text)
    
    # Analysis period
    analysis_period_days = Column(Integer, default=30)
    
    # Data and recommendations
    data = Column(Text)  # JSON string with analysis data
    recommendations = Column(Text)  # JSON string with recommendations
    
    # Metadata
    confidence = Column(Float)
    is_actionable = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True))  # When insight becomes stale
    
    # Relationship
    user = relationship("User", backref="ai_insights")
    
    def __repr__(self):
        return f"<AIInsight {self.insight_type}: {self.title}>"