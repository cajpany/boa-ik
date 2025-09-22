"""
API Routes for MCP Data
Provides JSON API endpoints for dashboard and HTMX requests
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import asyncio
import logging
import httpx

from app.clients.mcp_client import MCPClient
from app.clients.ai_client import AIClient
from app.dependencies import (
    get_mcp_client_dependency, 
    get_ai_client_dependency,
    get_authenticated_user
)

# Demo user helper for simplified authentication
class DemoUser:
    def __init__(self, username: str = "demo"):
        self.username = username
        self.id = username
        self.email = f"{username}@demo.com"

def get_demo_user_from_session(request: Request):
    """Get demo user from session"""
    if not request.session.get("authenticated"):
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    username = request.session.get("username", "demo")
    return DemoUser(username)
from app.schemas.mcp_schemas import (
    UserDataResponse,
    TransactionAnalysisResponse,
    AccountBalance,
    Transaction,
    MCPHealthResponse
)
from app.schemas.auth import User

# Budget API service URL (internal GKE service)
BUDGET_API_BASE_URL = "http://budget-api-service:8001"

router = APIRouter()

# Health and Status Endpoints

@router.get("/health", response_model=MCPHealthResponse)
async def get_mcp_health(
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Get MCP server health status"""
    return await mcp_client.health_check()

@router.get("/status")
async def get_system_status(
    mcp_client: MCPClient = Depends(get_mcp_client_dependency),
    ai_client: AIClient = Depends(get_ai_client_dependency)
):
    """Get comprehensive system status"""
    mcp_health = await mcp_client.health_check()
    mcp_status = await mcp_client.get_mcp_status()
    
    try:
        ai_healthy = await ai_client.health_check()
    except Exception:
        ai_healthy = False
    
    return {
        "mcp_server": {
            "status": mcp_health.status,
            "version": mcp_health.version,
            "uptime": mcp_health.uptime,
            "connections": mcp_status.active_connections
        },
        "ai_agent": {
            "status": "healthy" if ai_healthy else "unhealthy"
        },
        "web_app": {
            "status": "healthy",
            "version": "1.0.0"
        }
    }

# User Data Endpoints

@router.get("/user/profile", response_model=UserDataResponse)
async def get_user_data(
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Get comprehensive user data for dashboard"""
    return await mcp_client.get_user_dashboard_data(current_user.username)

@router.get("/user/accounts", response_model=List[AccountBalance])
async def get_user_accounts(
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Get user account balances"""
    return await mcp_client.get_user_accounts(current_user.username)

@router.get("/user/transactions", response_model=List[Transaction])
async def get_user_transactions(
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency),
    limit: int = 50,
    days_back: Optional[int] = None
):
    """Get user transaction history"""
    return await mcp_client.get_user_transactions(
        current_user.username, 
        limit=limit, 
        days_back=days_back
    )

@router.get("/user/analysis", response_model=TransactionAnalysisResponse)
async def get_transaction_analysis(
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency),
    days_back: int = 30
):
    """Get transaction analysis for AI insights"""
    return await mcp_client.get_transaction_analysis(
        current_user.username, 
        days_back=days_back
    )

# AI Enhancement Endpoints

@router.post("/ai/categorize")
async def request_transaction_categorization(
    request: Request,
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Request AI categorization for transactions"""
    data = await request.json()
    transaction_ids = data.get('transaction_ids', [])
    
    if not transaction_ids:
        raise HTTPException(status_code=400, detail="transaction_ids required")
    
    return await mcp_client.request_ai_categorization(
        current_user.username, 
        transaction_ids
    )

@router.get("/ai/insights/{analysis_type}")
async def get_ai_insights(
    analysis_type: str,
    current_user: User = Depends(get_authenticated_user),
    ai_client: AIClient = Depends(get_ai_client_dependency),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency),
    days_back: int = 30
):
    """Get AI-generated insights for user"""
    # Get transaction data for analysis
    analysis_data = await mcp_client.get_transaction_analysis(
        current_user.username, 
        days_back=days_back
    )
    
    # Valid analysis types
    valid_types = ["spending", "trends", "recommendations", "budget", "risk"]
    if analysis_type not in valid_types:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid analysis type. Must be one of: {valid_types}"
        )
    
    try:
        insights = await ai_client.generate_insights(analysis_data, analysis_type)
        return {
            "analysis_type": analysis_type,
            "insights": insights,
            "data_period_days": days_back,
            "transaction_count": analysis_data.total_transactions
        }
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to generate {analysis_type} insights: {str(e)}"
        )

# Payment Operations

@router.post("/payments/create")
async def create_payment(
    request: Request,
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Create a new payment"""
    data = await request.json()
    
    required_fields = ['to_username', 'amount', 'description']
    for field in required_fields:
        if field not in data:
            raise HTTPException(status_code=400, detail=f"{field} is required")
    
    try:
        result = await mcp_client.create_payment(
            from_username=current_user.username,
            to_username=data['to_username'],
            amount=float(data['amount']),
            description=data['description']
        )
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Payment creation failed: {str(e)}"
        )

# Insights API Endpoints

@router.get("/insights/analysis")
async def get_insights_analysis(
    request: Request,
    days_back: int = 30
):
    """Get spending analysis data for insights dashboard - Demo Mode"""
    try:
        current_user = get_demo_user_from_session(request)
        
        # Return demo insights data
        demo_data = {
            "totalSpending": 2456.78,
            "avgTransaction": 67.34,
            "transactionCount": 47,
            "savingsRate": 23,
            "healthScore": 85,
            "categoryData": [
                {"name": "Food & Dining", "amount": 678.90, "percentage": 27.6, "color": "#3B82F6"},
                {"name": "Groceries", "amount": 456.78, "percentage": 18.6, "color": "#10B981"},
                {"name": "Transportation", "amount": 234.56, "percentage": 9.5, "color": "#F59E0B"},
                {"name": "Shopping", "amount": 345.67, "percentage": 14.1, "color": "#EF4444"},
                {"name": "Entertainment", "amount": 123.45, "percentage": 5.0, "color": "#8B5CF6"},
                {"name": "Utilities", "amount": 189.12, "percentage": 7.7, "color": "#F97316"},
                {"name": "Other", "amount": 428.30, "percentage": 17.5, "color": "#6B7280"}
            ]
        }
        
        return {
            "success": True,
            "data": demo_data,
            "period_days": days_back,
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "success": False,
            "data": {},
            "error": str(e),
            "last_updated": datetime.now().isoformat()
        }

@router.get("/insights/spending-trends")
async def get_spending_trends(
    request: Request,
    period: str = "weekly",
    days_back: int = 90
):
    """Get spending trend data for charts - Demo Mode"""
    try:
        current_user = get_demo_user_from_session(request)
        
        # Return demo trend data
        demo_trend_data = {
            "labels": ["Week 1", "Week 2", "Week 3", "Week 4"],
            "data": [450.20, 523.45, 398.76, 467.89],
            "trend_direction": "decreasing"
        }
        
        return {
            "success": True,
            "data": demo_trend_data,
            "period": period,
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "data": {"labels": [], "data": [], "trend_direction": "stable"}
        }

@router.get("/insights/budget-progress")
async def get_budget_progress(
    request: Request
):
    """Get budget progress data - Demo Mode"""
    try:
        current_user = get_demo_user_from_session(request)
        
        # Return demo budget data
        demo_budget_data = {
            "budgetCategories": [
                {
                    "category": "Food & Dining",
                    "budgeted": 800.00,
                    "spent": 678.90,
                    "remaining": 121.10,
                    "percentage": 84.9,
                    "status": "on_track"
                },
                {
                    "category": "Transportation", 
                    "budgeted": 300.00,
                    "spent": 234.56,
                    "remaining": 65.44,
                    "percentage": 78.2,
                    "status": "on_track"
                },
                {
                    "category": "Shopping",
                    "budgeted": 400.00,
                    "spent": 345.67,
                    "remaining": 54.33,
                    "percentage": 86.4,
                    "status": "warning"
                }
            ]
        }
        
        return {
            "success": True,
            "data": demo_budget_data,
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "data": {"budgetCategories": []}
        }

@router.get("/insights/ai-insights")
async def get_ai_insights_data(
    request: Request
):
    """Get AI-generated financial insights - Demo Mode"""
    try:
        current_user = get_demo_user_from_session(request)
        
        # Return demo AI insights
        demo_insights = [
            "Your food spending has increased 15% this month. Consider meal planning to optimize costs.",
            "You're saving 23% of your income, which exceeds the recommended 20% - great job!",
            "Transportation costs are lower than average. Your commuting habits are cost-effective.",
            "Entertainment spending shows good moderation compared to similar users."
        ]
        
        return {
            "success": True,
            "insights": demo_insights,
            "confidence": "high",
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "success": False,
            "insights": ["Demo insights unavailable"],
            "confidence": "low",
            "error": str(e)
        }

@router.post("/ai/insights/spending")
async def generate_spending_insights(
    request: Request
):
    """Generate new AI spending insights for dashboard - Demo Mode"""
    try:
        current_user = get_demo_user_from_session(request)
        
        # Return demo AI insight as HTML fragment for HTMX
        new_insights = [
            {
                "title": "Weekend Spending Pattern",
                "description": "Your weekend spending is 45% higher than weekdays. Consider setting weekend-specific budgets to maintain balance.",
                "impact": "neutral",
                "date": datetime.now().strftime('%B %d')
            },
            {
                "title": "Subscription Optimization", 
                "description": "You have 3 recurring subscriptions totaling $47/month that show minimal usage in the past 30 days.",
                "impact": "negative",
                "date": datetime.now().strftime('%B %d')
            },
            {
                "title": "Cashback Opportunity",
                "description": "Switch to cashback rewards for grocery purchases to earn an estimated $23/month based on your spending.",
                "impact": "positive", 
                "date": datetime.now().strftime('%B %d')
            },
            {
                "title": "Dining Trend Analysis",
                "description": "Your restaurant spending decreased 18% this month while grocery spending increased 12% - great cost optimization!",
                "impact": "positive",
                "date": datetime.now().strftime('%B %d')
            }
        ]
        
        # Pick a random insight
        import random
        insight = random.choice(new_insights)
        
        # Return HTML fragment for HTMX
        html_content = f'''
        <div class="mb-4 p-4 rounded-lg border-l-4 border-purple-500 bg-gradient-to-r from-purple-50 to-transparent">
            <div class="flex items-start">
                <i class="fas fa-lightbulb text-purple-600 mt-1 mr-3"></i>
                <div class="flex-1">
                    <h4 class="font-semibold text-gray-900 text-sm">{insight["title"]}</h4>
                    <p class="text-gray-700 text-xs mt-1">{insight["description"]}</p>
                    <div class="mt-2 flex items-center justify-between">
                        <span class="text-xs text-gray-500">{insight["date"]}</span>
                        <button class="text-xs bg-purple-100 text-purple-700 px-2 py-1 rounded-full hover:bg-purple-200 transition-colors">
                            Take Action
                        </button>
                    </div>
                </div>
            </div>
        </div>
        '''
        
        from fastapi.responses import HTMLResponse
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        from fastapi.responses import HTMLResponse
        return HTMLResponse(content=f'''
        <div class="mb-4 p-4 rounded-lg border-l-4 border-red-500 bg-red-50">
            <p class="text-red-700 text-sm">Unable to generate insights: {str(e)}</p>
        </div>
        ''')

# HTMX-specific endpoints for partial page updates

@router.get("/htmx/account-summary")
async def htmx_account_summary(
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Return account summary HTML fragment for HTMX"""
    accounts = await mcp_client.get_user_accounts(current_user.username)
    total_balance = sum(account.balance for account in accounts)
    
    # Return HTML fragment (would typically render a template)
    return {
        "accounts": [
            {
                "account_id": acc.account_id,
                "account_type": acc.account_type,
                "balance": str(acc.balance),
                "currency": acc.currency
            } for acc in accounts
        ],
        "total_balance": str(total_balance),
        "account_count": len(accounts)
    }

# Data Processing Functions for Insights

async def process_insights_data(username: str, user_data: UserDataResponse, transactions: List[Transaction]) -> Dict[str, Any]:
    """Process transaction data into insights format"""
    logger = logging.getLogger(__name__)
    
    try:
        # Calculate basic metrics
        total_spending = sum(abs(txn.amount) for txn in transactions if txn.amount < 0)
        transaction_count = len([txn for txn in transactions if txn.amount < 0])
        avg_transaction = total_spending / transaction_count if transaction_count > 0 else 0
        
        # Calculate spending by category
        category_totals = {}
        for txn in transactions:
            if txn.amount < 0:  # Only spending transactions
                category = txn.category or txn.ai_category or "Other"
                amount = abs(txn.amount)
                category_totals[category] = category_totals.get(category, 0) + amount
        
        # Create category breakdown
        category_data = []
        for category, amount in sorted(category_totals.items(), key=lambda x: x[1], reverse=True)[:6]:
            percentage = (amount / total_spending * 100) if total_spending > 0 else 0
            category_data.append({
                "name": category,
                "amount": round(amount, 2),
                "percentage": round(percentage, 1),
                "color": get_category_color(category)
            })
        
        # Calculate savings rate (simplified)
        total_balance = user_data.total_balance if user_data else 0
        income_estimate = total_spending * 1.3  # Rough estimate
        savings_rate = max(0, min(100, (total_balance / income_estimate * 100) if income_estimate > 0 else 23))
        
        return {
            "totalSpending": round(total_spending, 2),
            "avgTransaction": round(avg_transaction, 2),
            "transactionCount": transaction_count,
            "savingsRate": round(savings_rate),
            "categoryData": category_data,
            "healthScore": calculate_health_score(total_spending, savings_rate, category_data)
        }
        
    except Exception as e:
        logger.error(f"Error processing insights data: {e}")
        return await generate_fallback_insights_data(username)

async def process_spending_trends(transactions: List[Transaction], period: str) -> Dict[str, Any]:
    """Process transactions into trend data"""
    import collections
    from datetime import datetime, timedelta
    
    # Group transactions by time period
    trend_data = collections.defaultdict(float)
    
    for txn in transactions:
        if txn.amount < 0:  # Only spending
            if period == "weekly":
                # Group by week
                week_start = txn.date - timedelta(days=txn.date.weekday())
                key = week_start.strftime("Week %U")
            else:  # daily
                key = txn.date.strftime("%m/%d")
            
            trend_data[key] += abs(txn.amount)
    
    # Convert to chart format
    sorted_data = sorted(trend_data.items())
    labels = [item[0] for item in sorted_data[-8:]]  # Last 8 periods
    values = [round(item[1], 2) for item in sorted_data[-8:]]
    
    return {
        "labels": labels,
        "data": values,
        "trend_direction": "decreasing" if len(values) >= 2 and values[-1] < values[-2] else "increasing"
    }

async def process_budget_data(username: str, transactions: List[Transaction]) -> Dict[str, Any]:
    """Process transactions into budget data"""
    # Calculate spending by category for current month
    category_spending = {}
    for txn in transactions:
        if txn.amount < 0:
            category = txn.category or txn.ai_category or "Other"
            amount = abs(txn.amount)
            category_spending[category] = category_spending.get(category, 0) + amount
    
    # Default budget limits (would come from user settings)
    default_budgets = {
        "Food & Dining": 600,
        "Groceries": 400,
        "Transportation": 300,
        "Shopping": 250,
        "Utilities": 200,
        "Entertainment": 150
    }
    
    budget_categories = []
    for category, limit in default_budgets.items():
        spent = category_spending.get(category, 0)
        budget_categories.append({
            "category": category,
            "spent": round(spent, 2),
            "limit": limit,
            "percentage": min(100, (spent / limit * 100) if limit > 0 else 0)
        })
    
    return {
        "budgetCategories": budget_categories
    }

def get_category_color(category: str) -> str:
    """Get consistent color for category"""
    color_map = {
        "Food & Dining": "#10b981",
        "Groceries": "#10b981",
        "Transportation": "#3b82f6",
        "Shopping": "#ef4444",
        "Entertainment": "#f59e0b",
        "Utilities": "#8b5cf6",
        "Other": "#6b7280"
    }
    return color_map.get(category, "#6b7280")

def calculate_health_score(total_spending: float, savings_rate: float, categories: List[Dict]) -> int:
    """Calculate financial health score"""
    score = 50  # Base score
    
    # Adjust based on savings rate
    if savings_rate > 20:
        score += 20
    elif savings_rate > 10:
        score += 10
    
    # Adjust based on spending diversity
    if len(categories) >= 4:
        score += 10
    
    # Adjust based on spending amount (relative to income estimate)
    if total_spending < 2000:
        score += 10
    elif total_spending > 3500:
        score -= 10
    
    return max(30, min(100, score))

# Fallback data functions

async def generate_fallback_insights_data(username: str) -> Dict[str, Any]:
    """Generate fallback insights data"""
    return {
        "totalSpending": 2456.78,
        "avgTransaction": 67.34,
        "transactionCount": 47,
        "savingsRate": 23,
        "categoryData": [
            {"name": "Groceries & Food", "amount": 785.43, "percentage": 32.0, "color": "#10b981"},
            {"name": "Transportation", "amount": 456.78, "percentage": 18.6, "color": "#3b82f6"},
            {"name": "Entertainment", "amount": 334.22, "percentage": 13.6, "color": "#f59e0b"},
            {"name": "Shopping", "amount": 287.65, "percentage": 11.7, "color": "#ef4444"},
            {"name": "Utilities", "amount": 234.56, "percentage": 9.5, "color": "#8b5cf6"},
            {"name": "Other", "amount": 358.14, "percentage": 14.6, "color": "#6b7280"}
        ],
        "healthScore": 85
    }

async def generate_fallback_trends_data(period: str) -> Dict[str, Any]:
    """Generate fallback trend data"""
    if period == "weekly":
        return {
            "labels": ["Week 1", "Week 2", "Week 3", "Week 4"],
            "data": [678, 589, 634, 556],
            "trend_direction": "decreasing"
        }
    else:
        return {
            "labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
            "data": [95, 120, 85, 110, 140, 180, 160],
            "trend_direction": "stable"
        }

async def generate_fallback_budget_data() -> Dict[str, Any]:
    """Generate fallback budget data"""
    return {
        "budgetCategories": [
            {"category": "Groceries", "spent": 785.43, "limit": 800.00, "percentage": 98.2},
            {"category": "Transportation", "spent": 456.78, "limit": 500.00, "percentage": 91.4},
            {"category": "Entertainment", "spent": 334.22, "limit": 250.00, "percentage": 133.7},
            {"category": "Shopping", "spent": 287.65, "limit": 300.00, "percentage": 95.9}
        ]
    }

async def generate_fallback_ai_insights() -> List[str]:
    """Generate fallback AI insights"""
    return [
        "Your grocery spending has decreased by 8% this month",
        "Weekend spending is 40% higher than weekdays", 
        "Transportation costs show an upward trend",
        "Consider setting a budget for entertainment expenses"
    ]

@router.get("/htmx/recent-transactions")
async def htmx_recent_transactions(
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency),
    limit: int = 5
):
    """Return recent transactions HTML fragment for HTMX"""
    transactions = await mcp_client.get_user_transactions(
        current_user.username, 
        limit=limit
    )
    
    return {
        "transactions": [
            {
                "transaction_id": txn.transaction_id,
                "description": txn.description,
                "amount": str(txn.amount),
                "date": txn.date.isoformat(),
                "merchant": txn.merchant,
                "category": txn.category or txn.ai_category
            } for txn in transactions
        ]
    }

# Budget API Proxy Routes

@router.get("/budget/health")
async def get_budget_api_health():
    """Health check for budget API service"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/health")
            response.raise_for_status()
            return {
                "budget_api": "healthy",
                "internal_service": True,
                "data": response.json()
            }
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Budget API health check failed: {e}")
        return {
            "budget_api": "unhealthy", 
            "error": str(e),
            "internal_service": True
        }

@router.get("/budget/summary")
async def get_budget_summary():
    """Get comprehensive budget summary with real transaction data"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/summary")
            response.raise_for_status()
            data = response.json()
            
            # Add some metadata for the frontend
            data["_meta"] = {
                "source": "budget_api_service",
                "timestamp": datetime.now().isoformat(),
                "transactions_analyzed": 187
            }
            
            logger = logging.getLogger(__name__)
            logger.info(f"Budget summary: Income ${data.get('total_income', 0):.2f}, Categories: {len(data.get('categories', []))}")
            return data
            
    except httpx.RequestError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Unexpected budget API error: {e}")
        raise HTTPException(status_code=500, detail="Internal budget service error")

@router.get("/budget/categories") 
async def get_budget_categories():
    """Get budget categories with current spending status"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/categories")
            response.raise_for_status()
            categories = response.json()
            
            logger = logging.getLogger(__name__)
            logger.info(f"Retrieved {len(categories)} budget categories")
            return categories
            
    except httpx.RequestError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")

@router.get("/budget/recommendations")
async def get_ai_recommendations():
    """Get AI-generated budget recommendations"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/recommendations")
            response.raise_for_status()
            recommendations = response.json()
            
            logger = logging.getLogger(__name__)
            logger.info(f"Retrieved {len(recommendations)} AI recommendations")
            return recommendations
            
    except httpx.RequestError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")

@router.post("/budget/refresh")
async def refresh_budget_data():
    """Refresh synthetic data and recalculate budgets"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{BUDGET_API_BASE_URL}/api/budget/refresh")
            response.raise_for_status()
            result = response.json()
            
            logger = logging.getLogger(__name__)
            logger.info("Budget data refreshed successfully")
            return {
                "status": "success",
                "message": "Budget data refreshed with latest transaction analysis",
                "timestamp": datetime.now().isoformat(),
                "details": result
            }
            
    except httpx.RequestError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")

@router.get("/budget/analytics")
async def get_budget_analytics():
    """Get detailed budget analytics and insights"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/analytics")
            response.raise_for_status()
            analytics = response.json()
            
            logger = logging.getLogger(__name__)
            logger.info("Retrieved budget analytics")
            return analytics
            
    except httpx.RequestError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")
