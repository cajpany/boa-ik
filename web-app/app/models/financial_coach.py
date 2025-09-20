"""
AI Financial Coach Database Models
Comprehensive data models for financial coaching, chat sessions, and goal tracking
"""

import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional
from decimal import Decimal
from dataclasses import dataclass, field
from enum import Enum

# SQLAlchemy imports (placeholder - adapt to your ORM)
from sqlalchemy import Column, String, Integer, Float, DateTime, Text, JSON, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class CoachingSessionStatus(str, Enum):
    """Status of coaching sessions"""
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"


class MessageRole(str, Enum):
    """Role of message sender"""
    USER = "USER"
    COACH = "COACH"
    SYSTEM = "SYSTEM"


class GoalStatus(str, Enum):
    """Financial goal status"""
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    ON_TRACK = "ON_TRACK"
    BEHIND = "BEHIND"
    COMPLETED = "COMPLETED"
    PAUSED = "PAUSED"
    CANCELLED = "CANCELLED"


class GoalCategory(str, Enum):
    """Financial goal categories"""
    SAVINGS = "SAVINGS"
    DEBT_PAYOFF = "DEBT_PAYOFF"
    EMERGENCY_FUND = "EMERGENCY_FUND"
    INVESTMENT = "INVESTMENT"
    RETIREMENT = "RETIREMENT"
    MAJOR_PURCHASE = "MAJOR_PURCHASE"
    BUDGETING = "BUDGETING"
    INCOME_INCREASE = "INCOME_INCREASE"
    EXPENSE_REDUCTION = "EXPENSE_REDUCTION"
    FINANCIAL_EDUCATION = "FINANCIAL_EDUCATION"


class CoachingStyle(str, Enum):
    """AI coach personality styles"""
    SUPPORTIVE = "SUPPORTIVE"      # Encouraging and empathetic
    ANALYTICAL = "ANALYTICAL"      # Data-driven and detailed
    MOTIVATIONAL = "MOTIVATIONAL"  # High-energy and goal-focused
    CONSERVATIVE = "CONSERVATIVE"  # Risk-averse and cautious
    GROWTH_ORIENTED = "GROWTH_ORIENTED"  # Investment and growth focused


class CoachingSession(Base):
    """
    Financial coaching chat sessions
    Each user can have multiple coaching sessions for different topics
    """
    __tablename__ = "coaching_sessions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False, index=True)
    
    # Session metadata
    title = Column(String, nullable=False)
    description = Column(Text)
    status = Column(String, default=CoachingSessionStatus.ACTIVE)
    coaching_style = Column(String, default=CoachingStyle.SUPPORTIVE)
    
    # Session context
    session_context = Column(JSON)  # User's financial context for this session
    coaching_focus = Column(JSON)   # Areas of focus (budgeting, savings, etc.)
    user_preferences = Column(JSON) # Communication preferences, risk tolerance
    
    # Tracking
    message_count = Column(Integer, default=0)
    last_activity = Column(DateTime, default=datetime.utcnow)
    session_duration_minutes = Column(Integer, default=0)
    satisfaction_rating = Column(Float)  # 1-5 rating from user
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime)
    
    # Relationships
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")
    goals = relationship("FinancialGoal", back_populates="session", cascade="all, delete-orphan")
    recommendations = relationship("CoachingRecommendation", back_populates="session")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'coaching_style': self.coaching_style,
            'session_context': self.session_context or {},
            'coaching_focus': self.coaching_focus or [],
            'user_preferences': self.user_preferences or {},
            'message_count': self.message_count,
            'last_activity': self.last_activity.isoformat() if self.last_activity else None,
            'session_duration_minutes': self.session_duration_minutes,
            'satisfaction_rating': self.satisfaction_rating,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }


class ChatMessage(Base):
    """
    Individual chat messages in coaching sessions
    Stores conversation history with AI coach
    """
    __tablename__ = "chat_messages"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey('coaching_sessions.id'), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    
    # Message content
    role = Column(String, nullable=False)  # USER, COACH, SYSTEM
    message = Column(Text, nullable=False)
    message_type = Column(String, default="TEXT")  # TEXT, ACTION, RECOMMENDATION, GOAL_UPDATE
    
    # AI response metadata
    ai_reasoning = Column(Text)  # AI's reasoning process
    confidence_score = Column(Float)  # AI confidence in response
    response_time_ms = Column(Integer)  # AI response generation time
    
    # Context and attachments
    context_data = Column(JSON)  # Additional context used for this message
    attachments = Column(JSON)   # File attachments, charts, links
    action_items = Column(JSON)  # Generated action items from message
    
    # Feedback
    user_feedback = Column(String)  # thumbs up/down, helpful/not helpful
    feedback_reason = Column(Text)  # Why user provided feedback
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    session = relationship("CoachingSession", back_populates="messages")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'user_id': self.user_id,
            'role': self.role,
            'message': self.message,
            'message_type': self.message_type,
            'ai_reasoning': self.ai_reasoning,
            'confidence_score': self.confidence_score,
            'response_time_ms': self.response_time_ms,
            'context_data': self.context_data or {},
            'attachments': self.attachments or [],
            'action_items': self.action_items or [],
            'user_feedback': self.user_feedback,
            'feedback_reason': self.feedback_reason,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class FinancialGoal(Base):
    """
    User financial goals tracked by the AI coach
    Goals are created and managed through coaching conversations
    """
    __tablename__ = "financial_goals"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey('coaching_sessions.id'), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    
    # Goal definition
    title = Column(String, nullable=False)
    description = Column(Text)
    category = Column(String, nullable=False)  # GoalCategory enum
    status = Column(String, default=GoalStatus.NOT_STARTED)
    
    # Financial targets
    target_amount = Column(Float)  # Target dollar amount
    current_amount = Column(Float, default=0.0)  # Current progress
    target_date = Column(DateTime)  # Goal deadline
    
    # Progress tracking
    progress_percentage = Column(Float, default=0.0)
    milestones = Column(JSON)  # List of milestone achievements
    last_progress_update = Column(DateTime)
    
    # AI coaching context
    coaching_strategy = Column(JSON)  # AI-recommended strategy
    recommended_actions = Column(JSON)  # Current action recommendations
    success_factors = Column(JSON)  # Factors for success
    potential_obstacles = Column(JSON)  # Identified challenges
    
    # Tracking metrics
    priority_level = Column(Integer, default=3)  # 1-5 priority scale
    difficulty_level = Column(Integer, default=3)  # 1-5 difficulty scale
    motivation_level = Column(Integer, default=3)  # 1-5 user motivation
    
    # Automation settings
    auto_tracking = Column(Boolean, default=False)
    tracking_rules = Column(JSON)  # Rules for automatic progress updates
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime)
    target_review_date = Column(DateTime)
    
    # Relationships
    session = relationship("CoachingSession", back_populates="goals")
    progress_logs = relationship("GoalProgressLog", back_populates="goal", cascade="all, delete-orphan")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'user_id': self.user_id,
            'title': self.title,
            'description': self.description,
            'category': self.category,
            'status': self.status,
            'target_amount': self.target_amount,
            'current_amount': self.current_amount,
            'target_date': self.target_date.isoformat() if self.target_date else None,
            'progress_percentage': self.progress_percentage,
            'milestones': self.milestones or [],
            'last_progress_update': self.last_progress_update.isoformat() if self.last_progress_update else None,
            'coaching_strategy': self.coaching_strategy or {},
            'recommended_actions': self.recommended_actions or [],
            'success_factors': self.success_factors or [],
            'potential_obstacles': self.potential_obstacles or [],
            'priority_level': self.priority_level,
            'difficulty_level': self.difficulty_level,
            'motivation_level': self.motivation_level,
            'auto_tracking': self.auto_tracking,
            'tracking_rules': self.tracking_rules or {},
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'target_review_date': self.target_review_date.isoformat() if self.target_review_date else None
        }


class GoalProgressLog(Base):
    """
    Progress tracking for financial goals
    Records updates and milestones achieved
    """
    __tablename__ = "goal_progress_logs"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    goal_id = Column(String, ForeignKey('financial_goals.id'), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    
    # Progress data
    previous_amount = Column(Float)
    new_amount = Column(Float)
    change_amount = Column(Float)
    progress_percentage = Column(Float)
    
    # Update context
    update_type = Column(String, default="MANUAL")  # MANUAL, AUTOMATIC, TRANSACTION
    update_source = Column(String)  # Source of the update
    notes = Column(Text)
    
    # Milestone tracking
    milestone_achieved = Column(String)  # Milestone name if achieved
    celebration_triggered = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    progress_date = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    goal = relationship("FinancialGoal", back_populates="progress_logs")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'goal_id': self.goal_id,
            'user_id': self.user_id,
            'previous_amount': self.previous_amount,
            'new_amount': self.new_amount,
            'change_amount': self.change_amount,
            'progress_percentage': self.progress_percentage,
            'update_type': self.update_type,
            'update_source': self.update_source,
            'notes': self.notes,
            'milestone_achieved': self.milestone_achieved,
            'celebration_triggered': self.celebration_triggered,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'progress_date': self.progress_date.isoformat() if self.progress_date else None
        }


class CoachingRecommendation(Base):
    """
    AI-generated coaching recommendations
    Personalized financial advice and action items
    """
    __tablename__ = "coaching_recommendations"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, ForeignKey('coaching_sessions.id'), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    
    # Recommendation details
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String)  # BUDGETING, SAVINGS, INVESTMENT, etc.
    priority = Column(Integer, default=3)  # 1-5 priority scale
    
    # Implementation
    action_items = Column(JSON)  # Specific steps to take
    expected_impact = Column(Text)  # Expected financial impact
    timeline = Column(String)  # Suggested timeline
    difficulty_level = Column(Integer, default=3)  # 1-5 difficulty
    
    # AI context
    ai_reasoning = Column(Text)  # Why AI made this recommendation
    confidence_score = Column(Float)  # AI confidence in recommendation
    data_sources = Column(JSON)  # What data influenced this recommendation
    
    # User interaction
    user_status = Column(String, default="PENDING")  # PENDING, ACCEPTED, REJECTED, IN_PROGRESS, COMPLETED
    user_feedback = Column(Text)
    user_notes = Column(Text)
    
    # Tracking
    implementation_date = Column(DateTime)
    completion_date = Column(DateTime)
    follow_up_date = Column(DateTime)
    
    # Results tracking
    actual_impact = Column(Text)
    success_rating = Column(Integer)  # 1-5 rating of success
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    expires_at = Column(DateTime)
    
    # Relationships
    session = relationship("CoachingSession", back_populates="recommendations")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'user_id': self.user_id,
            'title': self.title,
            'description': self.description,
            'category': self.category,
            'priority': self.priority,
            'action_items': self.action_items or [],
            'expected_impact': self.expected_impact,
            'timeline': self.timeline,
            'difficulty_level': self.difficulty_level,
            'ai_reasoning': self.ai_reasoning,
            'confidence_score': self.confidence_score,
            'data_sources': self.data_sources or [],
            'user_status': self.user_status,
            'user_feedback': self.user_feedback,
            'user_notes': self.user_notes,
            'implementation_date': self.implementation_date.isoformat() if self.implementation_date else None,
            'completion_date': self.completion_date.isoformat() if self.completion_date else None,
            'follow_up_date': self.follow_up_date.isoformat() if self.follow_up_date else None,
            'actual_impact': self.actual_impact,
            'success_rating': self.success_rating,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None
        }


class UserCoachingProfile(Base):
    """
    User's coaching profile and preferences
    Stores personalization data for the AI coach
    """
    __tablename__ = "user_coaching_profiles"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, unique=True, nullable=False, index=True)
    
    # User preferences
    preferred_coaching_style = Column(String, default=CoachingStyle.SUPPORTIVE)
    communication_frequency = Column(String, default="WEEKLY")  # DAILY, WEEKLY, MONTHLY
    notification_preferences = Column(JSON)
    
    # Financial profile
    financial_experience_level = Column(String, default="BEGINNER")  # BEGINNER, INTERMEDIATE, ADVANCED
    risk_tolerance = Column(String, default="MODERATE")  # CONSERVATIVE, MODERATE, AGGRESSIVE
    income_range = Column(String)
    primary_financial_concerns = Column(JSON)
    
    # Goals and priorities
    life_goals = Column(JSON)  # Long-term life goals
    financial_priorities = Column(JSON)  # Current financial priorities
    values_and_motivations = Column(JSON)  # What motivates the user
    
    # Learning preferences
    learning_style = Column(String, default="MIXED")  # VISUAL, AUDITORY, MIXED
    content_preferences = Column(JSON)  # Types of content user prefers
    complexity_preference = Column(String, default="SIMPLE")  # SIMPLE, DETAILED, TECHNICAL
    
    # Coaching history
    total_sessions = Column(Integer, default=0)
    total_messages = Column(Integer, default=0)
    goals_achieved = Column(Integer, default=0)
    recommendations_implemented = Column(Integer, default=0)
    
    # Engagement metrics
    average_session_rating = Column(Float)
    last_active = Column(DateTime)
    engagement_score = Column(Float, default=0.5)  # 0-1 engagement score
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'preferred_coaching_style': self.preferred_coaching_style,
            'communication_frequency': self.communication_frequency,
            'notification_preferences': self.notification_preferences or {},
            'financial_experience_level': self.financial_experience_level,
            'risk_tolerance': self.risk_tolerance,
            'income_range': self.income_range,
            'primary_financial_concerns': self.primary_financial_concerns or [],
            'life_goals': self.life_goals or [],
            'financial_priorities': self.financial_priorities or [],
            'values_and_motivations': self.values_and_motivations or [],
            'learning_style': self.learning_style,
            'content_preferences': self.content_preferences or [],
            'complexity_preference': self.complexity_preference,
            'total_sessions': self.total_sessions,
            'total_messages': self.total_messages,
            'goals_achieved': self.goals_achieved,
            'recommendations_implemented': self.recommendations_implemented,
            'average_session_rating': self.average_session_rating,
            'last_active': self.last_active.isoformat() if self.last_active else None,
            'engagement_score': self.engagement_score,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


# Helper functions for database operations
async def create_coaching_session(
    user_id: str,
    title: str,
    description: str = "",
    coaching_style: str = CoachingStyle.SUPPORTIVE,
    session_context: Optional[Dict[str, Any]] = None,
    coaching_focus: Optional[List[str]] = None
) -> CoachingSession:
    """Create a new coaching session"""
    session = CoachingSession(
        user_id=user_id,
        title=title,
        description=description,
        coaching_style=coaching_style,
        session_context=session_context or {},
        coaching_focus=coaching_focus or []
    )
    
    # Database save operation would go here
    # await db.save(session)
    
    return session


async def add_chat_message(
    session_id: str,
    user_id: str,
    role: str,
    message: str,
    message_type: str = "TEXT",
    ai_reasoning: Optional[str] = None,
    confidence_score: Optional[float] = None,
    context_data: Optional[Dict[str, Any]] = None
) -> ChatMessage:
    """Add a chat message to a session"""
    chat_message = ChatMessage(
        session_id=session_id,
        user_id=user_id,
        role=role,
        message=message,
        message_type=message_type,
        ai_reasoning=ai_reasoning,
        confidence_score=confidence_score,
        context_data=context_data or {}
    )
    
    # Database save operation would go here
    # await db.save(chat_message)
    
    return chat_message


async def create_financial_goal(
    session_id: str,
    user_id: str,
    title: str,
    category: str,
    target_amount: Optional[float] = None,
    target_date: Optional[datetime] = None,
    description: str = "",
    coaching_strategy: Optional[Dict[str, Any]] = None
) -> FinancialGoal:
    """Create a new financial goal"""
    goal = FinancialGoal(
        session_id=session_id,
        user_id=user_id,
        title=title,
        category=category,
        target_amount=target_amount,
        target_date=target_date,
        description=description,
        coaching_strategy=coaching_strategy or {}
    )
    
    # Database save operation would go here
    # await db.save(goal)
    
    return goal


async def add_coaching_recommendation(
    session_id: str,
    user_id: str,
    title: str,
    description: str,
    category: str,
    action_items: Optional[List[str]] = None,
    ai_reasoning: Optional[str] = None,
    confidence_score: Optional[float] = None,
    priority: int = 3
) -> CoachingRecommendation:
    """Add a coaching recommendation"""
    recommendation = CoachingRecommendation(
        session_id=session_id,
        user_id=user_id,
        title=title,
        description=description,
        category=category,
        action_items=action_items or [],
        ai_reasoning=ai_reasoning,
        confidence_score=confidence_score,
        priority=priority
    )
    
    # Database save operation would go here
    # await db.save(recommendation)
    
    return recommendation


async def get_user_coaching_profile(user_id: str) -> Optional[UserCoachingProfile]:
    """Get user's coaching profile"""
    # Database query would go here
    # return await db.query(UserCoachingProfile).filter_by(user_id=user_id).first()
    return None


async def get_active_coaching_sessions(user_id: str) -> List[CoachingSession]:
    """Get user's active coaching sessions"""
    # Database query would go here
    # return await db.query(CoachingSession).filter_by(
    #     user_id=user_id,
    #     status=CoachingSessionStatus.ACTIVE
    # ).all()
    return []


async def get_session_messages(session_id: str, limit: int = 50) -> List[ChatMessage]:
    """Get messages for a coaching session"""
    # Database query would go here
    # return await db.query(ChatMessage).filter_by(
    #     session_id=session_id
    # ).order_by(ChatMessage.created_at.desc()).limit(limit).all()
    return []


async def get_user_financial_goals(
    user_id: str,
    status: Optional[str] = None
) -> List[FinancialGoal]:
    """Get user's financial goals with optional status filter"""
    # Database query would go here
    # query = db.query(FinancialGoal).filter_by(user_id=user_id)
    # if status:
    #     query = query.filter_by(status=status)
    # return await query.all()
    return []


async def update_goal_progress(
    goal_id: str,
    new_amount: float,
    notes: Optional[str] = None,
    update_source: str = "MANUAL"
) -> GoalProgressLog:
    """Update progress for a financial goal"""
    # This would:
    # 1. Get current goal
    # 2. Calculate progress
    # 3. Create progress log entry
    # 4. Update goal with new amounts
    # 5. Check for milestone achievements
    
    # Placeholder implementation
    progress_log = GoalProgressLog(
        goal_id=goal_id,
        user_id="",  # Would get from goal
        new_amount=new_amount,
        notes=notes,
        update_source=update_source
    )
    
    return progress_log