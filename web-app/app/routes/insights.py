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
    """Insights page placeholder"""
    # Placeholder - implement in Phase 2.2
    return templates.TemplateResponse(
        "insights.html",
        {"request": request, "user": user}
    )