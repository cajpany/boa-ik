"""
Financial Coach Service
Service orchestration layer for AI financial coaching functionality
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta

from app.ai.financial_coach_engine import (
    FinancialCoachEngine, CoachingContext, CoachingResponse
)
from app.models.financial_coach import (
    CoachingSession, ChatMessage, FinancialGoal, UserCoachingProfile,
    CoachingRecommendation, GoalProgressLog, CoachingStyle, GoalCategory,
    MessageRole, CoachingSessionStatus, GoalStatus,
    create_coaching_session, add_chat_message, create_financial_goal,
    add_coaching_recommendation, get_user_coaching_profile,
    get_active_coaching_sessions, get_session_messages,
    get_user_financial_goals, update_goal_progress
)
from app.clients.ai_client import AIClient
from app.clients.bank_client import BankClient


class FinancialCoachService:
    """
    Service for managing AI financial coaching operations
    Orchestrates coaching engine with database and external services
    """
    
    def __init__(
        self,
        ai_client: Optional[AIClient] = None,
        bank_client: Optional[BankClient] = None
    ):
        self.coach_engine = FinancialCoachEngine(ai_client, bank_client)
        self.bank_client = bank_client or BankClient()
        self.ai_client = ai_client or AIClient()
        self.logger = logging.getLogger(__name__)
        
        self.logger.info("Initialized Financial Coach Service")
    
    async def start_coaching_session(
        self,
        user_id: str,
        title: str,
        coaching_style: str = CoachingStyle.SUPPORTIVE,
        description: str = "",
        coaching_focus: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Start a new financial coaching session
        
        Args:
            user_id: User starting the session
            title: Session title/topic
            coaching_style: AI coach personality style
            description: Optional session description
            coaching_focus: Areas of focus for coaching
            
        Returns:
            Dictionary with session details and initial greeting
        """
        try:
            self.logger.info(f"Starting coaching session for user {user_id}")
            
            # Get user's coaching profile
            user_profile = await get_user_coaching_profile(user_id)
            
            # Create financial context
            financial_context = await self._gather_financial_context(user_id)
            
            # Create coaching session
            session = await create_coaching_session(
                user_id=user_id,
                title=title,
                description=description,
                coaching_style=coaching_style,
                session_context=financial_context,
                coaching_focus=coaching_focus or []
            )
            
            # Generate welcome message
            welcome_message = await self._generate_welcome_message(
                user_id, session, user_profile, financial_context
            )
            
            # Save welcome message
            await add_chat_message(
                session_id=session.id,
                user_id=user_id,
                role=MessageRole.COACH,
                message=welcome_message['message'],
                message_type="TEXT",
                ai_reasoning=welcome_message.get('reasoning', ''),
                confidence_score=welcome_message.get('confidence', 0.9),
                context_data={'session_start': True}
            )
            
            # Update user profile
            await self._update_user_coaching_stats(user_id, 'session_started')
            
            return {
                'session_id': session.id,
                'title': title,
                'coaching_style': coaching_style,
                'status': CoachingSessionStatus.ACTIVE,
                'welcome_message': welcome_message['message'],
                'coaching_focus': coaching_focus or [],
                'financial_summary': financial_context.get('financial_summary', {}),
                'active_goals': len(financial_context.get('financial_goals', [])),
                'created_at': session.created_at.isoformat() if session.created_at else None
            }
            
        except Exception as e:
            self.logger.error(f"Error starting coaching session: {str(e)}")
            return {
                'error': str(e),
                'session_id': None,
                'message': 'Failed to start coaching session. Please try again.'
            }
    
    async def send_message(
        self,
        session_id: str,
        user_id: str,
        message: str,
        message_type: str = "TEXT"
    ) -> Dict[str, Any]:
        """
        Send a message in a coaching session and get AI response
        
        Args:
            session_id: Coaching session ID
            user_id: User sending the message
            message: User's message content
            message_type: Type of message (TEXT, QUESTION, UPDATE)
            
        Returns:
            Dictionary with user message, AI response, and recommendations
        """
        try:
            self.logger.info(f"Processing message in session {session_id}")
            
            # Save user message
            user_message_entry = await add_chat_message(
                session_id=session_id,
                user_id=user_id,
                role=MessageRole.USER,
                message=message,
                message_type=message_type
            )
            
            # Gather coaching context
            coaching_context = await self._build_coaching_context(session_id, user_id)
            
            # Process message with AI coach
            coach_response = await self.coach_engine.process_message(
                user_message=message,
                coaching_context=coaching_context
            )
            
            # Save AI response
            ai_message_entry = await add_chat_message(
                session_id=session_id,
                user_id=user_id,
                role=MessageRole.COACH,
                message=coach_response.message,
                message_type=coach_response.message_type,
                ai_reasoning=coach_response.ai_reasoning,
                confidence_score=coach_response.confidence_score,
                context_data={
                    'insights': coach_response.coaching_insights,
                    'action_items': coach_response.action_items,
                    'follow_up_questions': coach_response.follow_up_questions
                }
            )
            
            # Process recommendations
            saved_recommendations = []
            for rec in coach_response.recommendations:
                recommendation = await add_coaching_recommendation(
                    session_id=session_id,
                    user_id=user_id,
                    title=rec.get('title', ''),
                    description=rec.get('description', ''),
                    category=rec.get('category', 'GENERAL'),
                    action_items=rec.get('action_items', []),
                    ai_reasoning=rec.get('ai_reasoning', ''),
                    confidence_score=rec.get('confidence', 0.8),
                    priority=rec.get('priority', 3)
                )
                saved_recommendations.append(recommendation.to_dict())
            
            # Process goal updates
            goal_updates_processed = []
            for goal_update in coach_response.goal_updates:
                try:
                    # Update goal progress if applicable
                    if 'goal_id' in goal_update and 'new_amount' in goal_update:
                        progress_log = await update_goal_progress(
                            goal_id=goal_update['goal_id'],
                            new_amount=goal_update['new_amount'],
                            notes=goal_update.get('reason', ''),
                            update_source='AI_COACHING'
                        )
                        goal_updates_processed.append({
                            'goal_id': goal_update['goal_id'],
                            'action': goal_update.get('suggested_action', ''),
                            'processed': True
                        })
                except Exception as e:
                    self.logger.error(f"Error processing goal update: {str(e)}")
                    goal_updates_processed.append({
                        'goal_id': goal_update.get('goal_id', 'unknown'),
                        'action': goal_update.get('suggested_action', ''),
                        'processed': False,
                        'error': str(e)
                    })
            
            # Update session statistics
            await self._update_session_stats(session_id)
            await self._update_user_coaching_stats(user_id, 'message_sent')
            
            return {
                'user_message': {
                    'id': user_message_entry.id,
                    'message': message,
                    'timestamp': user_message_entry.created_at.isoformat()
                },
                'coach_response': {
                    'id': ai_message_entry.id,
                    'message': coach_response.message,
                    'message_type': coach_response.message_type,
                    'confidence_score': coach_response.confidence_score,
                    'response_time_ms': coach_response.response_time_ms,
                    'timestamp': ai_message_entry.created_at.isoformat()
                },
                'coaching_insights': coach_response.coaching_insights,
                'action_items': coach_response.action_items,
                'follow_up_questions': coach_response.follow_up_questions,
                'recommendations': saved_recommendations,
                'goal_updates': goal_updates_processed
            }
            
        except Exception as e:
            self.logger.error(f"Error processing message: {str(e)}")
            return {
                'error': str(e),
                'user_message': {'message': message},
                'coach_response': {
                    'message': 'I apologize, but I encountered an error processing your message. Please try again.',
                    'message_type': 'TEXT',
                    'confidence_score': 0.1
                },
                'coaching_insights': {},
                'action_items': [],
                'follow_up_questions': [],
                'recommendations': [],
                'goal_updates': []
            }
    
    async def get_session_history(
        self,
        session_id: str,
        user_id: str,
        limit: int = 50,
        include_metadata: bool = True
    ) -> Dict[str, Any]:
        """
        Get conversation history for a coaching session
        
        Args:
            session_id: Coaching session ID
            user_id: User requesting history
            limit: Maximum number of messages to return
            include_metadata: Whether to include AI reasoning and metadata
            
        Returns:
            Dictionary with session info and message history
        """
        try:
            # Get session info (placeholder - implement database query)
            session_info = {
                'session_id': session_id,
                'user_id': user_id,
                'status': 'ACTIVE',
                'title': 'Financial Coaching Session',
                'created_at': datetime.now().isoformat()
            }
            
            # Get messages
            messages = await get_session_messages(session_id, limit)
            
            # Format messages
            formatted_messages = []
            for msg in messages:
                message_data = {
                    'id': msg.id,
                    'role': msg.role,
                    'message': msg.message,
                    'message_type': msg.message_type,
                    'timestamp': msg.created_at.isoformat(),
                    'user_feedback': msg.user_feedback
                }
                
                if include_metadata and msg.role == MessageRole.COACH:
                    message_data.update({
                        'ai_reasoning': msg.ai_reasoning,
                        'confidence_score': msg.confidence_score,
                        'response_time_ms': msg.response_time_ms,
                        'context_data': msg.context_data or {},
                        'attachments': msg.attachments or [],
                        'action_items': msg.action_items or []
                    })
                
                formatted_messages.append(message_data)
            
            return {
                'session': session_info,
                'messages': formatted_messages,
                'total_messages': len(formatted_messages),
                'has_more': len(formatted_messages) == limit
            }
            
        except Exception as e:
            self.logger.error(f"Error getting session history: {str(e)}")
            return {
                'error': str(e),
                'session': None,
                'messages': [],
                'total_messages': 0,
                'has_more': False
            }
    
    async def create_financial_goal(
        self,
        session_id: str,
        user_id: str,
        title: str,
        category: str,
        target_amount: Optional[float] = None,
        target_date: Optional[datetime] = None,
        description: str = "",
        auto_coaching: bool = True
    ) -> Dict[str, Any]:
        """
        Create a new financial goal with AI coaching strategy
        
        Args:
            session_id: Associated coaching session
            user_id: User creating the goal
            title: Goal title
            category: Goal category (SAVINGS, DEBT_PAYOFF, etc.)
            target_amount: Target dollar amount
            target_date: Target completion date
            description: Goal description
            auto_coaching: Whether to generate AI coaching strategy
            
        Returns:
            Dictionary with goal details and coaching strategy
        """
        try:
            self.logger.info(f"Creating financial goal for user {user_id}")
            
            # Create goal
            goal = await create_financial_goal(
                session_id=session_id,
                user_id=user_id,
                title=title,
                category=category,
                target_amount=target_amount,
                target_date=target_date,
                description=description
            )
            
            # Generate coaching strategy if requested
            coaching_strategy = {}
            if auto_coaching:
                user_context = await self._gather_financial_context(user_id)
                coaching_strategy = await self.coach_engine.create_goal_coaching_strategy(
                    goal=goal.to_dict(),
                    user_context=user_context
                )
                
                # Update goal with strategy
                goal.coaching_strategy = coaching_strategy
                # Database update would go here
                # await db.save(goal)
            
            # Create initial progress log
            initial_progress = await update_goal_progress(
                goal_id=goal.id,
                new_amount=0.0,
                notes=f"Goal created: {title}",
                update_source="GOAL_CREATION"
            )
            
            # Update user stats
            await self._update_user_coaching_stats(user_id, 'goal_created')
            
            return {
                'goal': goal.to_dict(),
                'coaching_strategy': coaching_strategy,
                'initial_progress': initial_progress.to_dict(),
                'success': True
            }
            
        except Exception as e:
            self.logger.error(f"Error creating financial goal: {str(e)}")
            return {
                'error': str(e),
                'goal': None,
                'coaching_strategy': {},
                'success': False
            }
    
    async def update_goal_progress_with_coaching(
        self,
        goal_id: str,
        user_id: str,
        new_amount: float,
        notes: str = "",
        celebrate_milestones: bool = True
    ) -> Dict[str, Any]:
        """
        Update goal progress with AI coaching feedback
        
        Args:
            goal_id: Financial goal ID
            user_id: User updating progress
            new_amount: New progress amount
            notes: Optional progress notes
            celebrate_milestones: Whether to generate celebration messages
            
        Returns:
            Dictionary with progress update and coaching feedback
        """
        try:
            self.logger.info(f"Updating goal progress for goal {goal_id}")
            
            # Update progress
            progress_log = await update_goal_progress(
                goal_id=goal_id,
                new_amount=new_amount,
                notes=notes,
                update_source="USER_UPDATE"
            )
            
            # Get goal details (placeholder implementation)
            # goal = await get_goal_by_id(goal_id)
            goal = {'title': 'Financial Goal', 'progress_percentage': 50}  # Placeholder
            
            # Generate coaching feedback
            coaching_feedback = await self._generate_progress_feedback(
                goal, progress_log, user_id
            )
            
            # Check for milestone achievements
            milestone_messages = []
            if celebrate_milestones:
                milestone_messages = await self._check_milestone_achievements(
                    goal, progress_log
                )
            
            # Update user stats if milestone achieved
            if milestone_messages:
                await self._update_user_coaching_stats(user_id, 'milestone_achieved')
            
            return {
                'progress_update': progress_log.to_dict(),
                'coaching_feedback': coaching_feedback,
                'milestone_achievements': milestone_messages,
                'goal_status': goal.get('status', 'IN_PROGRESS'),
                'success': True
            }
            
        except Exception as e:
            self.logger.error(f"Error updating goal progress: {str(e)}")
            return {
                'error': str(e),
                'progress_update': None,
                'coaching_feedback': {},
                'milestone_achievements': [],
                'success': False
            }
    
    async def get_user_coaching_dashboard(
        self,
        user_id: str,
        include_recommendations: bool = True
    ) -> Dict[str, Any]:
        """
        Get comprehensive coaching dashboard for user
        
        Args:
            user_id: User requesting dashboard
            include_recommendations: Whether to include active recommendations
            
        Returns:
            Dictionary with coaching overview and insights
        """
        try:
            self.logger.info(f"Building coaching dashboard for user {user_id}")
            
            # Get user coaching profile
            coaching_profile = await get_user_coaching_profile(user_id)
            
            # Get active sessions
            active_sessions = await get_active_coaching_sessions(user_id)
            
            # Get financial goals
            financial_goals = await get_user_financial_goals(user_id)
            
            # Get financial context
            financial_context = await self._gather_financial_context(user_id)
            
            # Generate insights
            coaching_insights = await self._generate_dashboard_insights(
                user_id, coaching_profile, financial_goals, financial_context
            )
            
            # Get recommendations if requested
            recommendations = []
            if include_recommendations:
                recommendations = await self._get_active_recommendations(user_id)
            
            # Calculate progress metrics
            goal_metrics = self._calculate_goal_metrics(financial_goals)
            
            return {
                'user_profile': coaching_profile.to_dict() if coaching_profile else None,
                'active_sessions': [session.to_dict() for session in active_sessions],
                'financial_goals': [goal.to_dict() for goal in financial_goals],
                'goal_metrics': goal_metrics,
                'financial_summary': financial_context.get('financial_summary', {}),
                'coaching_insights': coaching_insights,
                'recommendations': recommendations,
                'next_actions': await self._suggest_next_actions(user_id, financial_goals),
                'engagement_score': coaching_profile.engagement_score if coaching_profile else 0.5
            }
            
        except Exception as e:
            self.logger.error(f"Error building coaching dashboard: {str(e)}")
            return {
                'error': str(e),
                'user_profile': None,
                'active_sessions': [],
                'financial_goals': [],
                'coaching_insights': {},
                'recommendations': []
            }
    
    async def provide_coaching_feedback(
        self,
        message_id: str,
        user_id: str,
        feedback_type: str,  # 'helpful', 'not_helpful', 'thumbs_up', 'thumbs_down'
        feedback_reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Provide feedback on coaching messages for AI improvement
        
        Args:
            message_id: ID of the coaching message
            user_id: User providing feedback
            feedback_type: Type of feedback
            feedback_reason: Optional reason for feedback
            
        Returns:
            Dictionary with feedback acknowledgment
        """
        try:
            self.logger.info(f"Processing coaching feedback for message {message_id}")
            
            # Update message with feedback (placeholder implementation)
            # message = await get_message_by_id(message_id)
            # message.user_feedback = feedback_type
            # message.feedback_reason = feedback_reason
            # await db.save(message)
            
            # Generate response based on feedback
            if feedback_type in ['helpful', 'thumbs_up']:
                response_message = "Thank you for the positive feedback! I'm glad I could help."
            else:
                response_message = "Thank you for the feedback. I'll use this to improve my coaching."
                
                # If negative feedback, generate improvement suggestion
                if feedback_reason:
                    improvement_suggestion = await self._generate_improvement_suggestion(
                        user_id, feedback_reason
                    )
                    response_message += f" {improvement_suggestion}"
            
            return {
                'feedback_received': True,
                'message_id': message_id,
                'feedback_type': feedback_type,
                'response': response_message,
                'thank_you': 'Your feedback helps me become a better financial coach!'
            }
            
        except Exception as e:
            self.logger.error(f"Error processing coaching feedback: {str(e)}")
            return {
                'error': str(e),
                'feedback_received': False,
                'response': 'Thank you for the feedback!'
            }
    
    # Helper methods
    
    async def _gather_financial_context(self, user_id: str) -> Dict[str, Any]:
        """Gather comprehensive financial context for user"""
        try:
            # Get financial data from bank client
            financial_data = await self._get_user_financial_data(user_id)
            
            # Get recent transactions
            recent_transactions = await self._get_recent_transactions(user_id)
            
            # Get financial goals
            financial_goals = await get_user_financial_goals(user_id)
            
            return {
                'financial_data': financial_data,
                'recent_transactions': recent_transactions,
                'financial_goals': [goal.to_dict() for goal in financial_goals],
                'financial_summary': self._create_financial_summary(financial_data, recent_transactions)
            }
        except Exception as e:
            self.logger.error(f"Error gathering financial context: {str(e)}")
            return {}
    
    async def _build_coaching_context(self, session_id: str, user_id: str) -> CoachingContext:
        """Build coaching context for message processing"""
        try:
            # Get session info (placeholder)
            coaching_style = CoachingStyle.SUPPORTIVE  # Would get from session
            
            # Get financial context
            financial_context = await self._gather_financial_context(user_id)
            
            # Get user profile
            user_profile = await get_user_coaching_profile(user_id)
            
            # Get conversation history
            recent_messages = await get_session_messages(session_id, limit=10)
            conversation_history = [msg.to_dict() for msg in recent_messages]
            
            return CoachingContext(
                user_id=user_id,
                session_id=session_id,
                financial_data=financial_context.get('financial_data'),
                recent_transactions=financial_context.get('recent_transactions'),
                financial_goals=financial_context.get('financial_goals'),
                user_profile=user_profile.to_dict() if user_profile else None,
                conversation_history=conversation_history,
                coaching_style=coaching_style
            )
        except Exception as e:
            self.logger.error(f"Error building coaching context: {str(e)}")
            return CoachingContext(user_id=user_id, session_id=session_id)
    
    async def _generate_welcome_message(
        self,
        user_id: str,
        session: CoachingSession,
        user_profile: Optional[UserCoachingProfile],
        financial_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate personalized welcome message for new session"""
        
        coaching_context = CoachingContext(
            user_id=user_id,
            session_id=session.id,
            financial_data=financial_context.get('financial_data'),
            user_profile=user_profile.to_dict() if user_profile else None,
            coaching_style=session.coaching_style
        )
        
        welcome_prompt = f"Generate a warm, welcoming message for starting a financial coaching session titled '{session.title}'. Keep it to 2-3 sentences and match the {session.coaching_style} coaching style."
        
        try:
            welcome_response = await self.coach_engine.process_message(
                user_message="Hello, I'm ready to start our coaching session!",
                coaching_context=coaching_context
            )
            
            return {
                'message': welcome_response.message,
                'confidence': welcome_response.confidence_score,
                'reasoning': welcome_response.ai_reasoning
            }
        except Exception as e:
            self.logger.error(f"Error generating welcome message: {str(e)}")
            return {
                'message': f"Welcome to your financial coaching session! I'm excited to help you work on {session.title}. What would you like to focus on today?",
                'confidence': 0.8,
                'reasoning': 'Fallback welcome message'
            }
    
    def _create_financial_summary(
        self,
        financial_data: Dict[str, Any],
        transactions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Create summary of user's financial situation"""
        
        if not financial_data:
            return {}
        
        balance = financial_data.get('account_balance', 0)
        
        # Calculate income/expenses from transactions
        monthly_income = 0
        monthly_expenses = 0
        
        for tx in transactions:
            amount = tx.get('amount', 0)
            if amount > 0:
                monthly_income += amount
            else:
                monthly_expenses += abs(amount)
        
        savings_rate = 0
        if monthly_income > 0:
            savings_rate = ((monthly_income - monthly_expenses) / monthly_income) * 100
        
        return {
            'account_balance': balance,
            'monthly_income': monthly_income,
            'monthly_expenses': monthly_expenses,
            'savings_rate': round(savings_rate, 1),
            'net_cash_flow': monthly_income - monthly_expenses
        }
    
    def _calculate_goal_metrics(self, goals: List[FinancialGoal]) -> Dict[str, Any]:
        """Calculate goal progress metrics"""
        
        if not goals:
            return {
                'total_goals': 0,
                'completed_goals': 0,
                'average_progress': 0,
                'on_track_goals': 0
            }
        
        total = len(goals)
        completed = len([g for g in goals if g.status == GoalStatus.COMPLETED])
        on_track = len([g for g in goals if g.status == GoalStatus.ON_TRACK])
        
        avg_progress = sum(g.progress_percentage or 0 for g in goals) / total
        
        return {
            'total_goals': total,
            'completed_goals': completed,
            'on_track_goals': on_track,
            'average_progress': round(avg_progress, 1),
            'completion_rate': round((completed / total) * 100, 1) if total > 0 else 0
        }
    
    # Placeholder helper methods (implement with actual database/API calls)
    
    async def _get_user_financial_data(self, user_id: str) -> Dict[str, Any]:
        """Get user's financial data from bank client"""
        # Placeholder implementation
        return {'account_balance': 5000}
    
    async def _get_recent_transactions(self, user_id: str) -> List[Dict[str, Any]]:
        """Get user's recent transactions"""
        # Placeholder implementation
        return []
    
    async def _update_session_stats(self, session_id: str):
        """Update session statistics"""
        # Placeholder implementation
        pass
    
    async def _update_user_coaching_stats(self, user_id: str, stat_type: str):
        """Update user coaching statistics"""
        # Placeholder implementation
        pass
    
    async def _generate_progress_feedback(
        self,
        goal: Dict[str, Any],
        progress_log: GoalProgressLog,
        user_id: str
    ) -> Dict[str, Any]:
        """Generate AI coaching feedback for progress update"""
        # Placeholder implementation
        return {'message': 'Great progress on your goal!', 'confidence': 0.8}
    
    async def _check_milestone_achievements(
        self,
        goal: Dict[str, Any],
        progress_log: GoalProgressLog
    ) -> List[str]:
        """Check for milestone achievements and generate celebration messages"""
        # Placeholder implementation
        return []
    
    async def _generate_dashboard_insights(
        self,
        user_id: str,
        profile: Optional[UserCoachingProfile],
        goals: List[FinancialGoal],
        financial_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate coaching insights for dashboard"""
        # Placeholder implementation
        return {'key_insight': 'You are making good progress on your financial goals!'}
    
    async def _get_active_recommendations(self, user_id: str) -> List[Dict[str, Any]]:
        """Get active coaching recommendations for user"""
        # Placeholder implementation
        return []
    
    async def _suggest_next_actions(
        self,
        user_id: str,
        goals: List[FinancialGoal]
    ) -> List[str]:
        """Suggest next actions for user"""
        # Placeholder implementation
        return ['Review your budget', 'Update goal progress', 'Check savings rate']
    
    async def _generate_improvement_suggestion(
        self,
        user_id: str,
        feedback_reason: str
    ) -> str:
        """Generate suggestion for improvement based on negative feedback"""
        # Placeholder implementation
        return "I'll try to provide more specific and actionable advice in the future."