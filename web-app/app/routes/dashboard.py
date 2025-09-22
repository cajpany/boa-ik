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
    request: Request
):
    """Main dashboard page with account overview - Demo Mode"""
    # Check session authentication
    if not request.session.get("authenticated"):
        return RedirectResponse(url="/auth/login", status_code=303)
    
    username = request.session.get("username", "demo")
    
    try:
        # Create demo user object
        class DemoUser:
            def __init__(self, username):
                self.username = username
                self.id = username
                self.email = f"{username}@demo.com"
        
        user = DemoUser(username)
        
        # Prepare demo dashboard data
        dashboard_data = {
            "user": user,
            "accounts": [
                {
                    "account_id": "checking-001",
                    "account_type": "Checking",
                    "balance": 2456.78,
                    "currency": "USD"
                },
                {
                    "account_id": "savings-001", 
                    "account_type": "Savings",
                    "balance": 8234.56,
                    "currency": "USD"
                }
            ],
            "total_balance": 10691.34,
            "recent_transactions": [
                {
                    "transaction_id": "txn-001",
                    "description": "Grocery Store Purchase",
                    "amount": -67.45,
                    "date": "2025-09-21",
                    "merchant": "SuperMart",
                    "category": "Groceries"
                },
                {
                    "transaction_id": "txn-002",
                    "description": "Coffee Shop", 
                    "amount": -4.95,
                    "date": "2025-09-21",
                    "merchant": "Daily Grind",
                    "category": "Dining"
                }
            ],
            "recent_insights": [],
            "mcp_status": "demo",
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

# Accounts route removed from dashboard - handled by accounts.py router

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