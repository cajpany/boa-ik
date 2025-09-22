"""
Accounts routes - Account overview, management, and details
"""
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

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
async def accounts_overview(request: Request):
    """Account overview page with balance trends, health metrics, and quick actions"""
    try:
        user = get_demo_user(request)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=303)
    
    # Demo data for accounts template
    context = {
        "request": request, 
        "user": user,
        "net_worth": 12847.32,
        "accounts": [
            {
                "id": "checking-001",
                "name": "Main Checking", 
                "type": "checking",
                "balance": 2456.78,
                "account_number": "****1234",
                "health_status": "excellent"
            },
            {
                "id": "savings-001", 
                "name": "Savings Account",
                "type": "savings",
                "balance": 8234.56,
                "account_number": "****5678", 
                "health_status": "excellent"
            }
        ]
    }
    
    return templates.TemplateResponse(
        "accounts/overview.html",
        context
    )

@router.get("/overview", response_class=HTMLResponse)  
async def accounts_overview_alt(request: Request):
    """Alternative route for account overview"""
    try:
        user = get_demo_user(request)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=303)
    
    return templates.TemplateResponse(
        "accounts/overview.html",
        {"request": request, "user": user, "accounts": []}
    )

@router.get("/details/{account_id}", response_class=HTMLResponse)
async def account_details(request: Request, account_id: str):
    """Individual account details page"""
    try:
        user = get_demo_user(request)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=303)
    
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
async def account_settings(request: Request):
    """Account settings and preferences page"""
    try:
        user = get_demo_user(request)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=303)
    
    # Placeholder - implement account settings
    return templates.TemplateResponse(
        "accounts/settings.html",
        {"request": request, "user": user}
    )
