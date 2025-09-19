"""
Payment routes - Transfers and payments with AI integration
"""
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.user import User
from .auth import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
async def payments_page(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Payments page placeholder"""
    # Placeholder - implement in Phase 2.1
    return templates.TemplateResponse(
        "payments.html",
        {"request": request, "user": user}
    )