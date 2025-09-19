"""
Accounts routes - Account overview, management, and details
"""
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ..models.user import User
from .auth import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
async def accounts_overview(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Account overview page with balance trends, health metrics, and quick actions"""
    return templates.TemplateResponse(
        "accounts/overview.html",
        {"request": request, "user": user}
    )

@router.get("/overview", response_class=HTMLResponse)  
async def accounts_overview_alt(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Alternative route for account overview"""
    return templates.TemplateResponse(
        "accounts/overview.html",
        {"request": request, "user": user}
    )

@router.get("/details/{account_id}", response_class=HTMLResponse)
async def account_details(
    request: Request,
    account_id: str,
    user: User = Depends(get_current_user)
):
    """Individual account details page"""
    # Placeholder - implement detailed account view
    return templates.TemplateResponse(
        "accounts/details.html",
        {
            "request": request, 
            "user": user,
            "account_id": account_id
        }
    )

@router.get("/settings", response_class=HTMLResponse)
async def account_settings(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Account settings and preferences page"""
    # Placeholder - implement account settings
    return templates.TemplateResponse(
        "accounts/settings.html",
        {"request": request, "user": user}
    )