"""
Transaction routes - View and manage transactions with AI categorization
"""
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import logging

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger(__name__)

# Demo user for simplified authentication
class DemoUser:
    def __init__(self, username: str):
        self.id = "demo-user-id"
        self.username = username
        self.email = f"{username}@demo.com"
        self.full_name = f"Demo {username.capitalize()}"
        self.is_active = True

def get_demo_user(request: Request):
    """Get demo user from session for simplified authentication"""
    if not request.session.get("authenticated"):
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    username = request.session.get("username", "demo")
    return DemoUser(username)

@router.get("/", response_class=HTMLResponse)
async def transactions_list(request: Request):
    """Transaction list page with AI categories"""
    try:
        user = get_demo_user(request)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=303)
    
    # Use transactions list template
    return templates.TemplateResponse(
        "transactions/list.html",
        {"request": request, "user": user, "transactions": []}
    )
