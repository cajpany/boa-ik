"""
Insights routes - AI-powered spending analysis and budgeting
"""
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ..models.user import User
from .auth import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
async def insights_page(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Main insights page with spending analysis"""
    return templates.TemplateResponse(
        "insights/analysis.html",
        {"request": request, "user": user}
    )

@router.get("/analysis", response_class=HTMLResponse)
async def spending_analysis(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Spending analysis page with interactive charts and visualizations"""
    return templates.TemplateResponse(
        "insights/analysis.html",
        {"request": request, "user": user}
    )

@router.get("/recommendations", response_class=HTMLResponse)
async def ai_recommendations(
    request: Request,
    user: User = Depends(get_current_user)
):
    """AI recommendations page with interactive cards and progress tracking"""
    return templates.TemplateResponse(
        "insights/recommendations.html",
        {"request": request, "user": user}
    )

@router.get("/budgets", response_class=HTMLResponse)
async def budget_planner(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Budget planning and tracking page"""
    # Placeholder - implement budget planner
    return templates.TemplateResponse(
        "insights/budgets.html",
        {"request": request, "user": user}
    )

@router.get("/goals", response_class=HTMLResponse)
async def financial_goals(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Financial goals setting and tracking page"""
    # Placeholder - implement financial goals
    return templates.TemplateResponse(
        "insights/goals.html",
        {"request": request, "user": user}
    )
