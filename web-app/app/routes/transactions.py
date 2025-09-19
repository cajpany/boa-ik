"""
Transaction routes - View and manage transactions with AI categorization
"""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from ..database import get_db
from ..models.user import User
from ..services.mcp_client import mcp_client
from ..services.ai_client import ai_client
from .auth import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger(__name__)

@router.get("/", response_class=HTMLResponse)
async def transactions_list(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Transaction list page with AI categories"""
    # Placeholder - implement in Phase 1.4
    return templates.TemplateResponse(
        "transactions.html",
        {"request": request, "user": user, "transactions": []}
    )