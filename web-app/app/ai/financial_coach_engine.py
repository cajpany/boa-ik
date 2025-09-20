"""
AI Financial Coach Engine
Advanced financial coaching AI using Google Gemini with context-aware conversations
"""

import logging
import json
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
from dataclasses import dataclass

from app.clients.ai_client import AIClient
from app.clients.bank_client import BankClient
from app.models.financial_coach import (
    CoachingSession, ChatMessage, FinancialGoal, UserCoachingProfile,
    CoachingRecommendation, CoachingStyle, GoalCategory, MessageRole
)


@dataclass
class CoachingContext:
    """Context information for financial coaching"""
    user_id: str
    session_id: str
    financial_data: Optional[Dict[str, Any]] = None
    recent_transactions: Optional[List[Dict[str, Any]]] = None
    financial_goals: Optional[List[Dict[str, Any]]] = None
    user_profile: Optional[Dict[str, Any]] = None
    conversation_history: Optional[List[Dict[str, Any]]] = None
    coaching_style: str = CoachingStyle.SUPPORTIVE


@dataclass
class CoachingResponse:
    """Response from the AI financial coach"""
    message: str
    message_type: str  # TEXT, RECOMMENDATION, GOAL_UPDATE, ACTION_ITEM
    confidence_score: float
    ai_reasoning: str
    recommendations: List[Dict[str, Any]]
    action_items: List[str]
    goal_updates: List[Dict[str, Any]]
    follow_up_questions: List[str]
    response_time_ms: int
    coaching_insights: Dict[str, Any]


class FinancialCoachEngine:
    """
    AI-powered financial coaching engine using Google Gemini AI
    Provides personalized financial guidance and conversation management
    """
    
    def __init__(
        self,
        ai_client: Optional[AIClient] = None,
        bank_client: Optional[BankClient] = None
    ):
        self.ai_client = ai_client or AIClient()
        self.bank_client = bank_client or BankClient()
        self.logger = logging.getLogger(__name__)
        
        # Coach personality configurations
        self.coaching_styles = {
            CoachingStyle.SUPPORTIVE: {
                'tone': 'encouraging and empathetic',
                'approach': 'supportive guidance with positive reinforcement',
                'language_style': 'warm and understanding'
            },
            CoachingStyle.ANALYTICAL: {
                'tone': 'data-driven and detailed',
                'approach': 'analytical insights with concrete metrics',
                'language_style': 'precise and fact-based'
            },
            CoachingStyle.MOTIVATIONAL: {
                'tone': 'high-energy and goal-focused',
                'approach': 'motivational coaching with achievement focus',
                'language_style': 'energetic and inspiring'
            },
            CoachingStyle.CONSERVATIVE: {
                'tone': 'cautious and risk-averse',
                'approach': 'conservative guidance with safety focus',
                'language_style': 'careful and prudent'
            },
            CoachingStyle.GROWTH_ORIENTED: {
                'tone': 'investment and growth focused',
                'approach': 'opportunity-focused with growth strategies',
                'language_style': 'forward-thinking and strategic'
            }
        }
        
        self.logger.info("Initialized AI Financial Coach Engine")
    
    async def process_message(
        self,
        user_message: str,
        coaching_context: CoachingContext,
        message_intent: Optional[str] = None
    ) -> CoachingResponse:
        """
        Process a user message and generate AI financial coaching response
        
        Args:
            user_message: The user's input message
            coaching_context: Context information for personalized coaching
            message_intent: Optional intent classification
            
        Returns:
            CoachingResponse with AI analysis and recommendations
        """
        start_time = datetime.now()
        
        try:
            self.logger.info(f"Processing coaching message for user {coaching_context.user_id}")
            
            # Step 1: Analyze message intent
            intent = message_intent or await self._analyze_message_intent(user_message)
            
            # Step 2: Gather relevant context
            enriched_context = await self._enrich_coaching_context(coaching_context)
            
            # Step 3: Generate AI response
            ai_response = await self._generate_ai_coaching_response(
                user_message, enriched_context, intent
            )
            
            # Step 4: Process and structure response
            structured_response = await self._structure_coaching_response(
                ai_response, enriched_context, intent
            )
            
            # Step 5: Generate recommendations and action items
            recommendations = await self._generate_recommendations(
                user_message, enriched_context, structured_response
            )
            
            # Calculate response time
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            
            coaching_response = CoachingResponse(
                message=structured_response['message'],
                message_type=structured_response.get('message_type', 'TEXT'),
                confidence_score=structured_response.get('confidence', 0.8),
                ai_reasoning=structured_response.get('reasoning', ''),
                recommendations=recommendations,
                action_items=structured_response.get('action_items', []),
                goal_updates=structured_response.get('goal_updates', []),
                follow_up_questions=structured_response.get('follow_up_questions', []),
                response_time_ms=int(response_time),
                coaching_insights=structured_response.get('insights', {})
            )
            
            self.logger.info(f"Generated coaching response in {response_time:.0f}ms")
            return coaching_response
            
        except Exception as e:
            self.logger.error(f"Error processing coaching message: {str(e)}")
            
            # Return graceful fallback response
            return CoachingResponse(
                message="I apologize, but I'm having trouble processing your request right now. Could you please try rephrasing your question?",
                message_type="TEXT",
                confidence_score=0.1,
                ai_reasoning=f"Error occurred: {str(e)}",
                recommendations=[],
                action_items=[],
                goal_updates=[],
                follow_up_questions=[],
                response_time_ms=int((datetime.now() - start_time).total_seconds() * 1000),
                coaching_insights={}
            )
    
    async def _analyze_message_intent(self, user_message: str) -> str:
        """Analyze the intent of user's message"""
        
        intent_prompt = f"""Analyze this user message and classify the intent for financial coaching:

User Message: "{user_message}"

Possible intents:
- BUDGETING: Questions about budgeting, expense tracking, spending plans
- SAVINGS: Savings goals, strategies, emergency funds
- DEBT: Debt management, payoff strategies, credit issues
- INVESTMENT: Investment advice, portfolio questions, growth strategies
- GOAL_SETTING: Setting financial goals, planning, target achievement
- GENERAL_ADVICE: General financial guidance, education, best practices
- PROGRESS_UPDATE: Updating goal progress, reporting achievements
- MOTIVATION: Need for encouragement, overcoming challenges
- CLARIFICATION: Asking for clarification, more details
- GREETING: Greetings, small talk, session start

Respond with just the intent category (e.g., "BUDGETING")"""

        try:
            ai_response = await self.ai_client.analyze_with_prompt(intent_prompt)
            intent = ai_response.strip().upper()
            
            # Validate intent
            valid_intents = [
                'BUDGETING', 'SAVINGS', 'DEBT', 'INVESTMENT', 'GOAL_SETTING',
                'GENERAL_ADVICE', 'PROGRESS_UPDATE', 'MOTIVATION', 'CLARIFICATION', 'GREETING'
            ]
            
            if intent in valid_intents:
                return intent
            else:
                return 'GENERAL_ADVICE'
                
        except Exception as e:
            self.logger.error(f"Intent analysis failed: {str(e)}")
            return 'GENERAL_ADVICE'
    
    async def _enrich_coaching_context(self, context: CoachingContext) -> Dict[str, Any]:
        """Enrich coaching context with additional data"""
        
        enriched_context = {
            'user_id': context.user_id,
            'session_id': context.session_id,
            'coaching_style': context.coaching_style,
            'financial_data': context.financial_data or {},
            'recent_transactions': context.recent_transactions or [],
            'financial_goals': context.financial_goals or [],
            'user_profile': context.user_profile or {},
            'conversation_history': context.conversation_history or []
        }
        
        # Add financial summary if available
        if context.financial_data:
            enriched_context['financial_summary'] = self._create_financial_summary(
                context.financial_data
            )
        
        # Add goal progress summary
        if context.financial_goals:
            enriched_context['goal_progress_summary'] = self._create_goal_progress_summary(
                context.financial_goals
            )
        
        # Add spending patterns if available
        if context.recent_transactions:
            enriched_context['spending_patterns'] = self._analyze_spending_patterns(
                context.recent_transactions
            )
        
        return enriched_context
    
    async def _generate_ai_coaching_response(
        self,
        user_message: str,
        context: Dict[str, Any],
        intent: str
    ) -> str:
        """Generate AI coaching response using Gemini"""
        
        coaching_prompt = self._create_coaching_prompt(user_message, context, intent)
        
        try:
            ai_response = await self.ai_client.analyze_with_prompt(coaching_prompt)
            return ai_response
            
        except Exception as e:
            self.logger.error(f"AI coaching response failed: {str(e)}")
            return f"I'm sorry, I encountered an issue generating a response. Error: {str(e)}"
    
    def _create_coaching_prompt(
        self,
        user_message: str,
        context: Dict[str, Any],
        intent: str
    ) -> str:
        """Create comprehensive coaching prompt for Gemini AI"""
        
        coaching_style = context.get('coaching_style', CoachingStyle.SUPPORTIVE)
        style_config = self.coaching_styles.get(coaching_style, self.coaching_styles[CoachingStyle.SUPPORTIVE])
        
        return f"""You are an expert AI financial coach with the following personality:
- Coaching Style: {coaching_style}
- Tone: {style_config['tone']}
- Approach: {style_config['approach']}
- Language Style: {style_config['language_style']}

USER CONTEXT:
- User ID: {context.get('user_id')}
- Intent: {intent}
- Financial Experience: {context.get('user_profile', {}).get('financial_experience_level', 'UNKNOWN')}
- Risk Tolerance: {context.get('user_profile', {}).get('risk_tolerance', 'UNKNOWN')}

FINANCIAL SITUATION:
{self._format_financial_context(context)}

RECENT CONVERSATION:
{self._format_conversation_history(context.get('conversation_history', []))}

CURRENT GOALS:
{self._format_financial_goals(context.get('financial_goals', []))}

USER MESSAGE: "{user_message}"

COACHING INSTRUCTIONS:
1. Respond in character with your assigned coaching style
2. Provide specific, actionable financial advice
3. Reference the user's financial situation and goals when relevant
4. Ask follow-up questions to better understand their needs
5. Be encouraging and supportive while being realistic
6. Suggest concrete next steps when appropriate

RESPONSE FORMAT (JSON):
{{
    "message": "Your main coaching response here",
    "message_type": "TEXT|RECOMMENDATION|GOAL_UPDATE|ACTION_ITEM",
    "confidence": 0.85,
    "reasoning": "Your reasoning for this advice",
    "action_items": ["Specific action 1", "Specific action 2"],
    "follow_up_questions": ["Question 1?", "Question 2?"],
    "goal_updates": [
        {{
            "goal_id": "goal_123",
            "suggested_action": "Update progress to $1,500",
            "reason": "Based on recent spending patterns"
        }}
    ],
    "insights": {{
        "spending_insight": "User is spending 25% more on dining out this month",
        "savings_opportunity": "Could save $200/month by reducing subscriptions",
        "progress_note": "On track to meet emergency fund goal by December"
    }}
}}

Provide a helpful, personalized financial coaching response in JSON format:"""

    def _format_financial_context(self, context: Dict[str, Any]) -> str:
        """Format financial context for the prompt"""
        financial_data = context.get('financial_data', {})
        
        if not financial_data:
            return "No financial data available"
        
        summary = context.get('financial_summary', {})
        spending_patterns = context.get('spending_patterns', {})
        
        return f"""
Financial Summary:
- Monthly Income: ${summary.get('monthly_income', 'Unknown')}
- Monthly Expenses: ${summary.get('monthly_expenses', 'Unknown')}
- Available Balance: ${summary.get('available_balance', 'Unknown')}
- Savings Rate: {summary.get('savings_rate', 'Unknown')}%

Recent Spending Patterns:
- Top Categories: {', '.join(spending_patterns.get('top_categories', []))}
- Average Transaction: ${spending_patterns.get('avg_transaction', 'Unknown')}
- Unusual Activity: {spending_patterns.get('unusual_activity', 'None detected')}
"""

    def _format_conversation_history(self, history: List[Dict[str, Any]]) -> str:
        """Format recent conversation history"""
        if not history:
            return "This is the start of our conversation."
        
        formatted_history = []
        for msg in history[-5:]:  # Last 5 messages
            role = "You" if msg.get('role') == MessageRole.COACH else "User"
            message = msg.get('message', '')[:100]  # Truncate long messages
            formatted_history.append(f"{role}: {message}")
        
        return "\n".join(formatted_history)

    def _format_financial_goals(self, goals: List[Dict[str, Any]]) -> str:
        """Format user's financial goals"""
        if not goals:
            return "No active financial goals set."
        
        formatted_goals = []
        for goal in goals:
            title = goal.get('title', 'Untitled Goal')
            target = goal.get('target_amount', 0)
            current = goal.get('current_amount', 0)
            progress = goal.get('progress_percentage', 0)
            
            formatted_goals.append(
                f"- {title}: ${current:,.0f} / ${target:,.0f} ({progress:.1f}% complete)"
            )
        
        return "\n".join(formatted_goals)

    async def _structure_coaching_response(
        self,
        ai_response: str,
        context: Dict[str, Any],
        intent: str
    ) -> Dict[str, Any]:
        """Structure and validate AI coaching response"""
        
        try:
            # Try to parse JSON response
            start_idx = ai_response.find('{')
            end_idx = ai_response.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_text = ai_response[start_idx:end_idx]
                structured = json.loads(json_text)
                
                # Validate required fields
                structured.setdefault('message', 'I understand your question.')
                structured.setdefault('message_type', 'TEXT')
                structured.setdefault('confidence', 0.7)
                structured.setdefault('reasoning', 'Providing general guidance')
                structured.setdefault('action_items', [])
                structured.setdefault('follow_up_questions', [])
                structured.setdefault('goal_updates', [])
                structured.setdefault('insights', {})
                
                return structured
            else:
                raise ValueError("No JSON found in response")
                
        except Exception as e:
            self.logger.error(f"Failed to parse coaching response: {str(e)}")
            
            # Fallback structured response
            return {
                'message': ai_response[:500] if ai_response else "I'm here to help with your financial questions.",
                'message_type': 'TEXT',
                'confidence': 0.5,
                'reasoning': f"Fallback response due to parsing error: {str(e)}",
                'action_items': [],
                'follow_up_questions': [],
                'goal_updates': [],
                'insights': {}
            }

    async def _generate_recommendations(
        self,
        user_message: str,
        context: Dict[str, Any],
        response: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate specific financial recommendations"""
        
        recommendations = []
        
        # Extract insights for recommendations
        insights = response.get('insights', {})
        financial_data = context.get('financial_data', {})
        goals = context.get('financial_goals', [])
        
        # Savings opportunity recommendation
        savings_opportunity = insights.get('savings_opportunity')
        if savings_opportunity:
            recommendations.append({
                'title': 'Savings Opportunity Identified',
                'description': savings_opportunity,
                'category': 'SAVINGS',
                'priority': 3,
                'action_items': ['Review and cancel unused subscriptions', 'Set up automatic savings transfer'],
                'expected_impact': 'Potential monthly savings of $100-300',
                'confidence': 0.8
            })
        
        # Spending insight recommendation
        spending_insight = insights.get('spending_insight')
        if spending_insight and 'more' in spending_insight.lower():
            recommendations.append({
                'title': 'Spending Pattern Alert',
                'description': f"I noticed: {spending_insight}",
                'category': 'BUDGETING',
                'priority': 4,
                'action_items': ['Review recent transactions', 'Set spending limits for this category'],
                'expected_impact': 'Better budget control and awareness',
                'confidence': 0.75
            })
        
        # Goal progress recommendation
        for goal_update in response.get('goal_updates', []):
            if goal_update.get('suggested_action'):
                recommendations.append({
                    'title': f"Goal Progress Update: {goal_update.get('goal_title', 'Financial Goal')}",
                    'description': goal_update.get('reason', 'Update your goal progress'),
                    'category': 'GOAL_TRACKING',
                    'priority': 2,
                    'action_items': [goal_update.get('suggested_action')],
                    'expected_impact': 'Accurate goal tracking and motivation',
                    'confidence': 0.9
                })
        
        return recommendations

    def _create_financial_summary(self, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create financial summary from user's financial data"""
        
        balance = financial_data.get('account_balance', 0)
        transactions = financial_data.get('recent_transactions', [])
        
        if not transactions:
            return {
                'available_balance': balance,
                'monthly_income': 0,
                'monthly_expenses': 0,
                'savings_rate': 0
            }
        
        # Calculate monthly income and expenses (simplified)
        monthly_income = sum(tx.get('amount', 0) for tx in transactions if tx.get('amount', 0) > 0)
        monthly_expenses = abs(sum(tx.get('amount', 0) for tx in transactions if tx.get('amount', 0) < 0))
        
        savings_rate = ((monthly_income - monthly_expenses) / monthly_income * 100) if monthly_income > 0 else 0
        
        return {
            'available_balance': balance,
            'monthly_income': monthly_income,
            'monthly_expenses': monthly_expenses,
            'savings_rate': round(savings_rate, 1)
        }

    def _create_goal_progress_summary(self, goals: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create summary of goal progress"""
        
        if not goals:
            return {'total_goals': 0}
        
        total_goals = len(goals)
        completed_goals = len([g for g in goals if g.get('status') == 'COMPLETED'])
        on_track_goals = len([g for g in goals if g.get('status') == 'ON_TRACK'])
        behind_goals = len([g for g in goals if g.get('status') == 'BEHIND'])
        
        avg_progress = sum(g.get('progress_percentage', 0) for g in goals) / total_goals
        
        return {
            'total_goals': total_goals,
            'completed_goals': completed_goals,
            'on_track_goals': on_track_goals,
            'behind_goals': behind_goals,
            'average_progress': round(avg_progress, 1)
        }

    def _analyze_spending_patterns(self, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze spending patterns from recent transactions"""
        
        if not transactions:
            return {}
        
        # Category analysis
        category_totals = {}
        total_spending = 0
        
        for tx in transactions:
            amount = abs(tx.get('amount', 0))
            category = tx.get('category', 'Other')
            
            if amount > 0:  # Only count spending (negative amounts)
                category_totals[category] = category_totals.get(category, 0) + amount
                total_spending += amount
        
        # Top spending categories
        top_categories = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)[:3]
        top_category_names = [cat[0] for cat in top_categories]
        
        # Average transaction
        avg_transaction = total_spending / len(transactions) if transactions else 0
        
        # Unusual activity detection (simplified)
        large_transactions = [tx for tx in transactions if abs(tx.get('amount', 0)) > avg_transaction * 3]
        unusual_activity = f"{len(large_transactions)} large transactions detected" if large_transactions else "None detected"
        
        return {
            'top_categories': top_category_names,
            'avg_transaction': round(avg_transaction, 2),
            'total_spending': round(total_spending, 2),
            'unusual_activity': unusual_activity
        }

    async def create_goal_coaching_strategy(
        self,
        goal: Dict[str, Any],
        user_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create AI-powered coaching strategy for a specific goal"""
        
        strategy_prompt = f"""As an expert financial coach, create a personalized strategy for achieving this financial goal:

GOAL DETAILS:
- Title: {goal.get('title', 'Financial Goal')}
- Category: {goal.get('category', 'SAVINGS')}
- Target Amount: ${goal.get('target_amount', 0):,.2f}
- Current Amount: ${goal.get('current_amount', 0):,.2f}
- Target Date: {goal.get('target_date', 'Not set')}
- Progress: {goal.get('progress_percentage', 0):.1f}%

USER CONTEXT:
- Experience Level: {user_context.get('financial_experience_level', 'BEGINNER')}
- Risk Tolerance: {user_context.get('risk_tolerance', 'MODERATE')}
- Monthly Income: ${user_context.get('monthly_income', 0):,.2f}
- Monthly Expenses: ${user_context.get('monthly_expenses', 0):,.2f}

Create a comprehensive coaching strategy with:
1. Specific action steps
2. Milestone breakdown
3. Potential obstacles and solutions
4. Success factors
5. Timeline recommendations

Respond in JSON format:
{{
    "strategy_name": "Emergency Fund Builder Pro",
    "action_steps": ["Step 1", "Step 2", "Step 3"],
    "milestones": [
        {{
            "name": "25% Complete",
            "target_amount": 1000,
            "estimated_date": "2024-06-01",
            "celebration": "Small reward or acknowledgment"
        }}
    ],
    "potential_obstacles": ["Obstacle 1", "Obstacle 2"],
    "obstacle_solutions": ["Solution 1", "Solution 2"],
    "success_factors": ["Factor 1", "Factor 2"],
    "timeline_adjustment": "Realistic timeline recommendation",
    "coaching_tips": ["Tip 1", "Tip 2"]
}}

Generate the coaching strategy:"""

        try:
            ai_response = await self.ai_client.analyze_with_prompt(strategy_prompt)
            
            # Parse response
            start_idx = ai_response.find('{')
            end_idx = ai_response.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_text = ai_response[start_idx:end_idx]
                strategy = json.loads(json_text)
                return strategy
            else:
                raise ValueError("No valid JSON in strategy response")
                
        except Exception as e:
            self.logger.error(f"Goal strategy generation failed: {str(e)}")
            
            # Fallback strategy
            return {
                'strategy_name': f"{goal.get('category', 'Financial')} Goal Strategy",
                'action_steps': [
                    'Set up automatic savings transfer',
                    'Review and optimize monthly budget',
                    'Track progress weekly'
                ],
                'milestones': [],
                'potential_obstacles': ['Budget constraints', 'Unexpected expenses'],
                'obstacle_solutions': ['Build buffer into savings plan', 'Create contingency fund'],
                'success_factors': ['Consistency', 'Regular monitoring', 'Flexibility'],
                'timeline_adjustment': 'Consider extending timeline by 10-20% for realistic achievement',
                'coaching_tips': ['Celebrate small wins', 'Stay focused on long-term benefits']
            }

    async def generate_motivational_message(
        self,
        user_context: Dict[str, Any],
        coaching_style: str = CoachingStyle.MOTIVATIONAL
    ) -> str:
        """Generate motivational coaching message"""
        
        style_config = self.coaching_styles.get(coaching_style, self.coaching_styles[CoachingStyle.MOTIVATIONAL])
        
        motivation_prompt = f"""Generate a motivational financial coaching message with this style:
- Tone: {style_config['tone']}
- Approach: {style_config['approach']}
- Language: {style_config['language_style']}

USER CONTEXT:
- Recent Progress: {user_context.get('recent_progress', 'Working on financial goals')}
- Main Challenge: {user_context.get('main_challenge', 'Staying consistent')}
- Goals Achieved: {user_context.get('goals_achieved', 0)}
- Current Goals: {len(user_context.get('active_goals', []))}

Create an encouraging, personalized message (2-3 sentences) that:
1. Acknowledges their effort
2. Provides motivation to continue
3. Includes specific encouragement

Message:"""

        try:
            motivational_message = await self.ai_client.analyze_with_prompt(motivation_prompt)
            return motivational_message.strip()
        except Exception as e:
            self.logger.error(f"Motivation generation failed: {str(e)}")
            return "You're doing great with your financial journey! Every step forward, no matter how small, brings you closer to your goals. Keep up the excellent work!"