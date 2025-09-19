"""
Support routes - AI chat widget and customer support
"""
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ..models.user import User
from .auth import get_current_user

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
async def support_page(
    request: Request,
    user: User = Depends(get_current_user)
):
    """Support page placeholder"""
    # Placeholder - implement in Phase 2.5
    return templates.TemplateResponse(
        "support.html",
        {"request": request, "user": user}
    )