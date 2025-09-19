"""
Dashboard routes - Main overview and navigation
"""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
import logging
from typing import Dict, Any

from ..database import get_db
from ..models.user import User
from ..clients.mcp_client import MCPClient
from ..clients.ai_client import AIClient
from ..dependencies import get_mcp_client_dependency, get_ai_client_dependency
from .auth import get_current_user
from ..middleware.csrf import get_csrf_token

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger(__name__)

@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Main dashboard page with account overview"""
    try:
        # Get user data from MCP
        user_data = await mcp_client.get_user_dashboard_data(user.username)
        
        # Get recent AI insights
        from sqlalchemy.future import select
        from ..models.ai_result import AIInsight
        from sqlalchemy import desc
        
        result = await db.execute(
            select(AIInsight)
            .where(AIInsight.user_id == user.id)
            .order_by(desc(AIInsight.created_at))
            .limit(3)
        )
        recent_insights = result.scalars().all()
        
        # Prepare dashboard data
        dashboard_data = {
            "user": user,
            "accounts": [
                {
                    "account_id": acc.account_id,
                    "account_type": acc.account_type,
                    "balance": float(acc.balance),
                    "currency": acc.currency
                } for acc in user_data.accounts
            ],
            "total_balance": float(user_data.total_balance),
            "recent_transactions": [
                {
                    "transaction_id": txn.transaction_id,
                    "description": txn.description,
                    "amount": float(txn.amount),
                    "date": txn.date.isoformat(),
                    "merchant": txn.merchant,
                    "category": txn.category or txn.ai_category
                } for txn in user_data.recent_transactions[:5]
            ],
            "recent_insights": recent_insights,
            "mcp_status": "connected",
            "ai_status": "active"
        }
        
        return templates.TemplateResponse(
            "dashboard/main.html",
            {
                "request": request, 
                "csrf_token": get_csrf_token(request),
                **dashboard_data
            }
        )
        
    except Exception as e:
        logger.error(f"Dashboard error for user {user.username}: {str(e)}")
        
        # Fallback dashboard with limited data
        return templates.TemplateResponse(
            "dashboard/main.html",
            {
                "request": request,
                "user": user,
                "accounts": [],
                "total_balance": 0,
                "recent_transactions": [],
                "recent_insights": [],
                "mcp_status": "error",
                "ai_status": "unknown",
                "error": "Unable to load account data. Please try again.",
                "csrf_token": get_csrf_token(request)
            }
        )

@router.get("/accounts", response_class=HTMLResponse)
async def accounts_page(
    request: Request,
    user: User = Depends(get_current_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Accounts overview page"""
    try:
        # Get comprehensive user data
        accounts = await mcp_client.get_user_accounts(user.username)
        
        # Convert to dict format for template
        account_details = [
            {
                "account_id": acc.account_id,
                "account_type": acc.account_type,
                "balance": float(acc.balance),
                "currency": acc.currency,
                "available_balance": float(acc.available_balance) if acc.available_balance else None,
                "pending_balance": float(acc.pending_balance) if acc.pending_balance else None
            } for acc in accounts
        ]
        
        return templates.TemplateResponse(
            "accounts.html",
            {
                "request": request,
                "user": user,
                "accounts": account_details,
                "total_balance": sum(acc["balance"] for acc in account_details)
            }
        )
        
    except Exception as e:
        logger.error(f"Accounts page error: {str(e)}")
        return templates.TemplateResponse(
            "accounts.html",
            {
                "request": request,
                "user": user,
                "accounts": [],
                "total_balance": 0,
                "error": "Unable to load account information"
            }
        )

@router.get("/quick-actions", response_class=HTMLResponse)
async def quick_actions(
    request: Request,
    user: User = Depends(get_current_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Quick actions widget - for HTMX partial updates"""
    try:
        # Get user contacts for quick transfer
        contacts = await mcp_client.get_user_contacts(user.username)
        
        return templates.TemplateResponse(
            "partials/quick_actions.html",
            {
                "request": request,
                "user": user,
                "contacts": [
                    {
                        "username": contact.username,
                        "full_name": contact.full_name,
                        "account_id": contact.account_id
                    } for contact in contacts[:3]
                ]  # Top 3 contacts
            }
        )
        
    except Exception as e:
        logger.error(f"Quick actions error: {str(e)}")
        return templates.TemplateResponse(
            "partials/quick_actions.html",
            {
                "request": request,
                "user": user,
                "contacts": [],
                "error": "Unable to load quick actions"
            }
        )

@router.get("/ai-summary", response_class=HTMLResponse) 
async def ai_summary_widget(
    request: Request,
    user: User = Depends(get_current_user),
    ai_client: AIClient = Depends(get_ai_client_dependency)
):
    """AI summary widget - for HTMX updates"""
    try:
        # Get AI analysis
        ai_analysis = await ai_client.generate_spending_summary(user.username, days_back=7)
        
        return templates.TemplateResponse(
            "partials/ai_summary.html",
            {
                "request": request,
                "user": user,
                "analysis": ai_analysis,
                "period": "7 days"
            }
        )
        
    except Exception as e:
        logger.error(f"AI summary error: {str(e)}")
        return templates.TemplateResponse(
            "partials/ai_summary.html",
            {
                "request": request,
                "user": user,
                "analysis": None,
                "error": "AI analysis unavailable"
            }
        )