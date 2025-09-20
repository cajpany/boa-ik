"""
AI Agents Frontend Routes
FastAPI routes for the unified AI agents interface
"""

import logging
import random
from datetime import datetime
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Dict, Any

from ..clients.ai_client import AIClient
from ..clients.mcp_client import MCPClient
from ..models.user import User
from ..dependencies import get_mcp_client_dependency, get_ai_client_dependency
from .auth import get_current_user
from ..middleware.csrf import get_csrf_token

logger = logging.getLogger(__name__)

# Create router
router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/ai-agents", response_class=HTMLResponse)
async def ai_agents_dashboard(
    request: Request,
    user: User = Depends(get_current_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """
    Render the unified AI agents dashboard
    Displays fraud detection, financial coaching, and analytics agents
    """
    try:
        # Get basic user financial data for context
        try:
            # Get user dashboard data from MCP
            user_data = await mcp_client.get_user_dashboard_data(user.username)
            accounts = user_data.accounts
            total_balance = float(user_data.total_balance)
            recent_transactions = user_data.recent_transactions[:10]
            
        except Exception as e:
            logger.error(f"Error fetching financial data: {str(e)}")
            accounts = []
            total_balance = 0
            recent_transactions = []
        
        # Prepare template context
        context = {
            'request': request,
            'user': user,
            'csrf_token': get_csrf_token(request),
            'financial_summary': {
                'total_balance': total_balance,
                'account_count': len(accounts),
                'recent_transaction_count': len(recent_transactions)
            },
            'ai_services_status': {
                'fraud_detection': 'operational',
                'financial_coach': 'operational',
                'smart_analytics': 'operational'
            }
        }
        
        return templates.TemplateResponse('ai_agents.html', context)
        
    except Exception as e:
        logger.error(f"Error loading AI agents dashboard: {str(e)}")
        return templates.TemplateResponse('ai_agents.html', {
            'request': request,
            'user': user,
            'error': str(e),
            'csrf_token': get_csrf_token(request)
        })


@router.get("/api/ai-agents/status")
async def get_ai_agents_status(
    user: User = Depends(get_current_user)
):
    """
    Get status of all AI agents
    Returns real-time status and metrics
    """
    try:
        # Mock data for demonstration (replace with actual service calls)
        status = {
            'fraud_detection': {
                'status': 'operational',
                'protection_score': '99.2%',
                'transactions_scanned_today': 1247,
                'alerts_today': 3,
                'response_time_ms': 150
            },
            'financial_coach': {
                'status': 'operational', 
                'active_sessions': 2,
                'total_goals': 4,
                'average_goal_progress': 67.5,
                'recommendations_pending': 2
            },
            'smart_analytics': {
                'status': 'operational',
                'insights_generated': 23,
                'categories_tracked': 8,
                'potential_savings': 240,
                'last_analysis': '2 hours ago'
            },
            'overall_status': 'all_operational',
            'timestamp': '2024-01-20T10:30:00Z'
        }
        
        return status
        
    except Exception as e:
        logger.error(f"Error getting AI agents status: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                'error': str(e),
                'overall_status': 'error',
                'timestamp': '2024-01-20T10:30:00Z'
            }
        )


class QuickAnalysisRequest(BaseModel):
    analysis_type: str = 'general_analysis'

@router.post("/api/ai-agents/quick-analysis")
async def run_quick_analysis(
    analysis_request: QuickAnalysisRequest,
    user: User = Depends(get_current_user),
    ai_client: AIClient = Depends(get_ai_client_dependency),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """
    Run quick AI analysis across all agents
    Provides immediate insights from fraud, coaching, and analytics
    """
    try:
        analysis_type = analysis_request.analysis_type
        
        # Get user's recent transactions for analysis (mock data for now)
        recent_transactions = []
        
        if analysis_type == 'security_scan':
            # Quick fraud detection scan
            analysis_result = {
                'type': 'security_scan',
                'status': 'completed',
                'findings': [
                    {
                        'level': 'info',
                        'message': 'All recent transactions appear normal',
                        'confidence': 0.95
                    },
                    {
                        'level': 'low',
                        'message': '2 transactions from new merchants detected',
                        'confidence': 0.7
                    }
                ],
                'overall_risk_score': 0.12,
                'recommendations': [
                    'Continue monitoring for unusual patterns',
                    'Consider setting up transaction alerts for large amounts'
                ]
            }
            
        elif analysis_type == 'budget_review':
            # Quick budget analysis
            analysis_result = {
                'type': 'budget_review',
                'status': 'completed',
                'spending_summary': {
                    'this_month': 2340.50,
                    'last_month': 2180.25,
                    'change_percent': 7.3
                },
                'top_categories': [
                    {'name': 'Groceries', 'amount': 452, 'change': -8},
                    {'name': 'Transportation', 'amount': 328, 'change': 15},
                    {'name': 'Dining Out', 'amount': 245, 'change': 22}
                ],
                'insights': [
                    'Dining out spending increased by 22% this month',
                    'Great job reducing grocery spending by 8%',
                    'Transportation costs are higher due to recent travel'
                ],
                'savings_opportunities': [
                    'Reduce dining out by 30% to save $73/month',
                    'Use public transportation when possible'
                ]
            }
            
        elif analysis_type == 'financial_coaching':
            # Quick coaching insights
            analysis_result = {
                'type': 'financial_coaching',
                'status': 'completed',
                'goal_progress': {
                    'emergency_fund': {'progress': 65, 'on_track': True},
                    'debt_payoff': {'progress': 42, 'on_track': True},
                    'vacation_savings': {'progress': 23, 'on_track': False}
                },
                'coaching_insights': [
                    'You\'re doing great with your emergency fund - 65% complete!',
                    'Consider increasing vacation savings contributions',
                    'Your debt payoff is ahead of schedule'
                ],
                'next_actions': [
                    'Add $200 to emergency fund this month',
                    'Set up automatic transfer for vacation savings',
                    'Continue current debt payment strategy'
                ]
            }
        else:
            # General analysis combining all agents
            analysis_result = {
                'type': 'general_analysis',
                'status': 'completed',
                'summary': {
                    'security_status': 'secure',
                    'financial_health': 'good',
                    'goal_progress': 'on_track'
                },
                'key_insights': [
                    'No security concerns detected in recent transactions',
                    'Spending is within normal ranges with some optimization opportunities',
                    'Goal progress is generally positive with room for improvement'
                ],
                'priority_actions': [
                    'Review dining out budget for potential savings',
                    'Continue emergency fund contributions',
                    'Monitor new merchant transactions'
                ]
            }
        
        return analysis_result
        
    except Exception as e:
        logger.error(f"Error running quick analysis: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                'type': analysis_type,
                'status': 'error',
                'error': str(e)
            }
        )


class DemoChatRequest(BaseModel):
    message: str
    agent: str = 'coach'  # fraud, coach, analytics

@router.post("/api/ai-agents/chat-demo")
async def demo_chat(
    chat_request: DemoChatRequest,
    user: User = Depends(get_current_user)
):
    """
    Demo chat endpoint for testing AI agent interactions
    Simulates responses from different AI agents
    """
    try:
        user_message = chat_request.message
        agent_type = chat_request.agent
        
        # Simulate AI responses based on agent type and message content
        if agent_type == 'fraud':
            if 'suspicious' in user_message.lower() or 'fraud' in user_message.lower():
                response = "I've analyzed your recent transactions and found no immediate fraud indicators. Your spending patterns appear normal. I'll continue monitoring for any unusual activity."
            else:
                response = "Your account security looks good. I'm actively monitoring all transactions in real-time and will alert you immediately if I detect any suspicious activity."
                
        elif agent_type == 'coach':
            if 'budget' in user_message.lower():
                response = "Great question about budgeting! Based on your spending patterns, I can see you're doing well with grocery expenses but might have room to optimize dining out. Would you like me to help you create a specific dining budget?"
            elif 'save' in user_message.lower():
                response = "I love that you're focused on saving! You're already making excellent progress on your emergency fund. Let's talk about accelerating that progress - have you considered automating your savings?"
            else:
                response = "I'm here to help with your financial goals! I can see you're making great progress. What specific area would you like to work on today?"
                
        elif agent_type == 'analytics':
            if 'spend' in user_message.lower():
                response = "Your spending analysis shows interesting patterns! This month you've spent 7% more than last month, mainly due to increased dining out (+22%) and transportation (+15%). However, you've reduced grocery spending by 8%, which is excellent!"
            else:
                response = "I've identified several insights from your transaction data. Your top spending categories are groceries, transportation, and dining out. I can help you optimize these areas for better financial health."
        
        else:
            response = "I'm your AI banking assistant. I can help with fraud detection, financial coaching, and spending analytics. What would you like to know?"
        
        return {
            'response': response,
            'agent': agent_type,
            'confidence': 0.85,
            'timestamp': datetime.now().isoformat() + 'Z'
        }
        
    except Exception as e:
        logger.error(f"Error in demo chat: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                'error': str(e),
                'response': 'I apologize, but I encountered an error. Please try again.',
                'agent': agent_type
            }
        )
