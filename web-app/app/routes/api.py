"""
API Routes for MCP Data
Provides JSON API endpoints for dashboard and HTMX requests
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import asyncio
import logging

from app.clients.mcp_client import MCPClient
from app.clients.ai_client import AIClient
from app.dependencies import (
    get_mcp_client_dependency, 
    get_ai_client_dependency,
    get_authenticated_user
)
from app.schemas.mcp_schemas import (
    UserDataResponse,
    TransactionAnalysisResponse,
    AccountBalance,
    Transaction,
    MCPHealthResponse
)
from app.schemas.auth import User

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
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency),
    ai_client: AIClient = Depends(get_ai_client_dependency),
    days_back: int = 30
):
    """Get spending analysis data for insights dashboard"""
    try:
        # Get transaction data and AI analysis
        user_data_task = mcp_client.get_user_dashboard_data(current_user.username)
        transactions_task = mcp_client.get_user_transactions(
            current_user.username, limit=100, days_back=days_back
        )
        
        user_data, transactions = await asyncio.gather(user_data_task, transactions_task)
        
        # Process transactions into insights
        insights_data = await process_insights_data(current_user.username, user_data, transactions)
        
        return {
            "success": True,
            "data": insights_data,
            "period_days": days_back,
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        # Return fallback data on error
        fallback_data = await generate_fallback_insights_data(current_user.username)
        return {
            "success": False,
            "data": fallback_data,
            "error": f"Using fallback data: {str(e)}",
            "last_updated": datetime.now().isoformat()
        }

@router.get("/insights/spending-trends")
async def get_spending_trends(
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency),
    period: str = "weekly",
    days_back: int = 90
):
    """Get spending trend data for charts"""
    try:
        transactions = await mcp_client.get_user_transactions(
            current_user.username, limit=200, days_back=days_back
        )
        
        trend_data = await process_spending_trends(transactions, period)
        
        return {
            "success": True,
            "data": trend_data,
            "period": period,
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "data": await generate_fallback_trends_data(period)
        }

@router.get("/insights/budget-progress")
async def get_budget_progress(
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency)
):
    """Get budget progress data"""
    try:
        # Get user transactions for current month
        transactions = await mcp_client.get_user_transactions(
            current_user.username, limit=100, days_back=30
        )
        
        budget_data = await process_budget_data(current_user.username, transactions)
        
        return {
            "success": True,
            "data": budget_data,
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "data": await generate_fallback_budget_data()
        }

@router.get("/insights/ai-insights")
async def get_ai_insights_data(
    current_user: User = Depends(get_authenticated_user),
    mcp_client: MCPClient = Depends(get_mcp_client_dependency),
    ai_client: AIClient = Depends(get_ai_client_dependency)
):
    """Get AI-generated financial insights"""
    try:
        # Get transaction analysis
        analysis_data = await mcp_client.get_transaction_analysis(
            current_user.username, days_back=30
        )
        
        # Generate AI insights
        ai_insights = await ai_client.generate_insights(analysis_data, "spending")
        
        return {
            "success": True,
            "insights": ai_insights,
            "confidence": "high",
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "success": False,
            "insights": await generate_fallback_ai_insights(),
            "confidence": "low",
            "error": str(e)
        }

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