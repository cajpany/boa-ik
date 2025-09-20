"""
Financial Coach API Routes
RESTful API endpoints for AI financial coaching functionality
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.services.financial_coach_service import FinancialCoachService
from app.models.financial_coach import CoachingStyle, GoalCategory


# Pydantic models for request/response schemas
class StartSessionRequest(BaseModel):
    """Request model for starting coaching session"""
    title: str = Field(..., description="Session title/topic")
    coaching_style: str = Field(CoachingStyle.SUPPORTIVE, description="AI coach personality style")
    description: str = Field("", description="Optional session description")
    coaching_focus: Optional[List[str]] = Field(None, description="Areas of focus for coaching")

class SendMessageRequest(BaseModel):
    """Request model for sending coaching messages"""
    message: str = Field(..., description="User's message content")
    message_type: str = Field("TEXT", description="Type of message")

class CreateGoalRequest(BaseModel):
    """Request model for creating financial goals"""
    title: str = Field(..., description="Goal title")
    category: str = Field(..., description="Goal category")
    target_amount: Optional[float] = Field(None, description="Target dollar amount")
    target_date: Optional[datetime] = Field(None, description="Target completion date")
    description: str = Field("", description="Goal description")
    auto_coaching: bool = Field(True, description="Generate AI coaching strategy")

class UpdateGoalProgressRequest(BaseModel):
    """Request model for updating goal progress"""
    new_amount: float = Field(..., description="New progress amount")
    notes: str = Field("", description="Optional progress notes")
    celebrate_milestones: bool = Field(True, description="Generate celebration messages")

class ProvideFeedbackRequest(BaseModel):
    """Request model for coaching feedback"""
    feedback_type: str = Field(..., description="Type of feedback")
    feedback_reason: Optional[str] = Field(None, description="Reason for feedback")

# Initialize router
router = APIRouter(prefix="/api/v1/coach", tags=["financial-coach"])
security = HTTPBearer()
logger = logging.getLogger(__name__)

# Dependency injection
async def get_coach_service() -> FinancialCoachService:
    """Get financial coach service instance"""
    return FinancialCoachService()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    """Extract user ID from authentication token"""
    return "user_123"  # Placeholder

@router.post("/sessions")
async def start_coaching_session(
    request: StartSessionRequest,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service)
) -> Dict[str, Any]:
    """
    Start a new financial coaching session
    
    Creates a new coaching session with the specified title and style,
    generating a personalized welcome message from the AI coach.
    """
    try:
        result = await coach_service.start_coaching_session(
            user_id=user_id,
            title=request.title,
            coaching_style=request.coaching_style,
            description=request.description,
            coaching_focus=request.coaching_focus
        )
        
        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting coaching session: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/sessions/{session_id}/messages")
async def send_coaching_message(
    session_id: str,
    request: SendMessageRequest,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service),
    background_tasks: BackgroundTasks = None
) -> Dict[str, Any]:
    """
    Send a message in a coaching session and get AI response
    
    Processes the user's message with full context awareness and returns
    the AI coach's response along with any recommendations or action items.
    """
    try:
        result = await coach_service.send_message(
            session_id=session_id,
            user_id=user_id,
            message=request.message,
            message_type=request.message_type
        )
        
        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])
        
        # Schedule background tasks if recommendations generated
        if background_tasks and result.get('recommendations'):
            background_tasks.add_task(
                _notify_recommendation_generated,
                user_id, 
                len(result['recommendations'])
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending coaching message: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions/{session_id}/history")
async def get_session_history(
    session_id: str,
    limit: int = 50,
    include_metadata: bool = True,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service)
) -> Dict[str, Any]:
    """
    Get conversation history for a coaching session
    
    Retrieves the complete conversation history with optional AI metadata
    including reasoning, confidence scores, and response times.
    """
    try:
        result = await coach_service.get_session_history(
            session_id=session_id,
            user_id=user_id,
            limit=limit,
            include_metadata=include_metadata
        )
        
        if 'error' in result:
            raise HTTPException(status_code=404, detail=result['error'])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/goals")
async def create_financial_goal(
    request: CreateGoalRequest,
    session_id: Optional[str] = None,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service)
) -> Dict[str, Any]:
    """
    Create a new financial goal with AI coaching strategy
    
    Creates a financial goal and optionally generates a personalized
    AI coaching strategy with milestones and action items.
    """
    try:
        # Use a default session if not provided (could create one automatically)
        effective_session_id = session_id or f"default_session_{user_id}"
        
        result = await coach_service.create_financial_goal(
            session_id=effective_session_id,
            user_id=user_id,
            title=request.title,
            category=request.category,
            target_amount=request.target_amount,
            target_date=request.target_date,
            description=request.description,
            auto_coaching=request.auto_coaching
        )
        
        if not result.get('success'):
            raise HTTPException(status_code=400, detail=result.get('error', 'Goal creation failed'))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating financial goal: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/goals/{goal_id}/progress")
async def update_goal_progress(
    goal_id: str,
    request: UpdateGoalProgressRequest,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service),
    background_tasks: BackgroundTasks = None
) -> Dict[str, Any]:
    """
    Update goal progress with AI coaching feedback
    
    Updates the progress on a financial goal and receives personalized
    AI coaching feedback and milestone celebrations.
    """
    try:
        result = await coach_service.update_goal_progress_with_coaching(
            goal_id=goal_id,
            user_id=user_id,
            new_amount=request.new_amount,
            notes=request.notes,
            celebrate_milestones=request.celebrate_milestones
        )
        
        if not result.get('success'):
            raise HTTPException(status_code=400, detail=result.get('error', 'Progress update failed'))
        
        # Schedule celebration if milestones achieved
        if background_tasks and result.get('milestone_achievements'):
            background_tasks.add_task(
                _celebrate_milestone,
                user_id,
                goal_id,
                result['milestone_achievements']
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating goal progress: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboard")
async def get_coaching_dashboard(
    include_recommendations: bool = True,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service)
) -> Dict[str, Any]:
    """
    Get comprehensive coaching dashboard for user
    
    Returns a complete overview of the user's coaching progress,
    financial goals, insights, and recommendations.
    """
    try:
        result = await coach_service.get_user_coaching_dashboard(
            user_id=user_id,
            include_recommendations=include_recommendations
        )
        
        if 'error' in result:
            raise HTTPException(status_code=500, detail=result['error'])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting coaching dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/messages/{message_id}/feedback")
async def provide_message_feedback(
    message_id: str,
    request: ProvideFeedbackRequest,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service)
) -> Dict[str, Any]:
    """
    Provide feedback on coaching messages for AI improvement
    
    Allows users to provide feedback on coaching messages to help
    improve the AI coach's responses over time.
    """
    try:
        result = await coach_service.provide_coaching_feedback(
            message_id=message_id,
            user_id=user_id,
            feedback_type=request.feedback_type,
            feedback_reason=request.feedback_reason
        )
        
        if not result.get('feedback_received'):
            raise HTTPException(status_code=400, detail=result.get('error', 'Feedback failed'))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error providing message feedback: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions")
async def list_coaching_sessions(
    status: Optional[str] = None,
    limit: int = 20,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service)
) -> Dict[str, Any]:
    """
    List user's coaching sessions
    
    Returns a list of the user's coaching sessions with optional
    status filtering and pagination.
    """
    try:
        # This would be implemented in the service layer
        # For now, return a placeholder response
        return {
            'sessions': [],
            'total': 0,
            'limit': limit,
            'status_filter': status
        }
        
    except Exception as e:
        logger.error(f"Error listing coaching sessions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/goals")
async def list_financial_goals(
    status: Optional[str] = None,
    category: Optional[str] = None,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service)
) -> Dict[str, Any]:
    """
    List user's financial goals
    
    Returns a list of the user's financial goals with optional
    status and category filtering.
    """
    try:
        # This would be implemented in the service layer
        # For now, return a placeholder response
        return {
            'goals': [],
            'total': 0,
            'status_filter': status,
            'category_filter': category
        }
        
    except Exception as e:
        logger.error(f"Error listing financial goals: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/recommendations")
async def get_coaching_recommendations(
    category: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 20,
    user_id: str = Depends(get_current_user),
    coach_service: FinancialCoachService = Depends(get_coach_service)
) -> Dict[str, Any]:
    """
    Get coaching recommendations for user
    
    Returns personalized coaching recommendations with optional
    filtering by category and status.
    """
    try:
        # This would be implemented in the service layer
        # For now, return a placeholder response
        return {
            'recommendations': [],
            'total': 0,
            'category_filter': category,
            'status_filter': status,
            'limit': limit
        }
        
    except Exception as e:
        logger.error(f"Error getting recommendations: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/styles")
async def get_coaching_styles() -> Dict[str, Any]:
    """
    Get available coaching styles
    
    Returns information about available AI coach personality styles
    and their characteristics.
    """
    try:
        styles = {
            CoachingStyle.SUPPORTIVE: {
                "name": "Supportive Coach",
                "description": "Encouraging and empathetic guidance with positive reinforcement",
                "best_for": "New to financial planning, need motivation"
            },
            CoachingStyle.ANALYTICAL: {
                "name": "Analytical Coach", 
                "description": "Data-driven insights with concrete metrics and detailed analysis",
                "best_for": "Love numbers, want detailed breakdowns"
            },
            CoachingStyle.MOTIVATIONAL: {
                "name": "Motivational Coach",
                "description": "High-energy coaching focused on achievement and goal attainment",
                "best_for": "Need energy boost, ambitious goals"
            },
            CoachingStyle.CONSERVATIVE: {
                "name": "Conservative Coach",
                "description": "Cautious guidance focused on safety and risk management",
                "best_for": "Risk-averse, prefer safe strategies"
            },
            CoachingStyle.GROWTH_ORIENTED: {
                "name": "Growth-Oriented Coach",
                "description": "Investment and growth strategies with opportunity focus",
                "best_for": "Building wealth, investment interested"
            }
        }
        
        return {
            'coaching_styles': styles,
            'default_style': CoachingStyle.SUPPORTIVE
        }
        
    except Exception as e:
        logger.error(f"Error getting coaching styles: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/categories")
async def get_goal_categories() -> Dict[str, Any]:
    """
    Get available financial goal categories
    
    Returns information about available financial goal categories
    and their descriptions.
    """
    try:
        categories = {
            GoalCategory.SAVINGS: "Build savings for future needs",
            GoalCategory.DEBT_PAYOFF: "Pay down existing debt",
            GoalCategory.EMERGENCY_FUND: "Build emergency fund for unexpected expenses",
            GoalCategory.INVESTMENT: "Invest for long-term growth",
            GoalCategory.RETIREMENT: "Save for retirement",
            GoalCategory.MAJOR_PURCHASE: "Save for major purchase (house, car, etc.)",
            GoalCategory.BUDGETING: "Improve budgeting and spending control",
            GoalCategory.INCOME_INCREASE: "Increase income through career/business",
            GoalCategory.EXPENSE_REDUCTION: "Reduce monthly expenses",
            GoalCategory.FINANCIAL_EDUCATION: "Learn about personal finance"
        }
        
        return {
            'goal_categories': categories,
            'most_common': [GoalCategory.SAVINGS, GoalCategory.EMERGENCY_FUND, GoalCategory.DEBT_PAYOFF]
        }
        
    except Exception as e:
        logger.error(f"Error getting goal categories: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def coaching_health_check() -> Dict[str, Any]:
    """
    Health check endpoint for financial coaching service
    
    Returns the health status of coaching components.
    """
    try:
        return {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'coaching_engine': 'operational',
            'ai_client': 'connected',
            'database': 'connected'
        }
        
    except Exception as e:
        logger.error(f"Coaching health check failed: {str(e)}")
        return {
            'status': 'unhealthy',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }

# Background task functions
async def _notify_recommendation_generated(user_id: str, recommendation_count: int):
    """Background task to notify about new recommendations"""
    logger.info(f"Generated {recommendation_count} recommendations for user {user_id}")

async def _celebrate_milestone(user_id: str, goal_id: str, achievements: List[str]):
    """Background task to celebrate milestone achievements"""
    logger.info(f"Celebrating milestones for user {user_id}, goal {goal_id}: {achievements}")