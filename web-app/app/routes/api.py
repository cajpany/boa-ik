"""
API Routes for MCP Data
Provides JSON API endpoints for dashboard and HTMX requests
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from typing import List, Optional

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