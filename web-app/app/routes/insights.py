"""
Insights routes - AI-powered spending analysis and budgeting
"""
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

# Helper function to check authentication
def check_auth(request: Request):
    if not request.session.get("authenticated"):
        return False
    return True

def get_demo_user(request: Request):
    class DemoUser:
        def __init__(self, username):
            self.username = username
            self.id = username
            self.email = f"{username}@demo.com"
    
    return DemoUser(request.session.get("username", "demo"))

@router.get("/", response_class=HTMLResponse)
async def insights_page(
    request: Request
):
    """Main insights page with spending analysis"""
    if not check_auth(request):
        return RedirectResponse(url="/auth/login", status_code=303)
    
    user = get_demo_user(request)
    return templates.TemplateResponse(
        "insights/analysis.html",
        {"request": request, "user": user}
    )

@router.get("/analysis", response_class=HTMLResponse)
async def spending_analysis(
    request: Request
):
    """Spending analysis page with interactive charts and visualizations"""
    if not check_auth(request):
        return RedirectResponse(url="/auth/login", status_code=303)
    
    user = get_demo_user(request)
    return templates.TemplateResponse(
        "insights/analysis.html",
        {"request": request, "user": user}
    )

@router.get("/recommendations", response_class=HTMLResponse)
async def ai_recommendations(
    request: Request
):
    """AI recommendations page with interactive cards and progress tracking"""
    if not check_auth(request):
        return RedirectResponse(url="/auth/login", status_code=303)
    
    user = get_demo_user(request)
    return templates.TemplateResponse(
        "insights/recommendations.html",
        {"request": request, "user": user}
    )

@router.get("/budgets", response_class=HTMLResponse)
async def budget_planner(
    request: Request
):
    """Budget planning and tracking page - Live Budget System"""
    if not check_auth(request):
        return RedirectResponse(url="/auth/login", status_code=303)
    
    user = get_demo_user(request)
    
    return templates.TemplateResponse(
        "insights/budgets.html",
        {"request": request, "user": user}
    )

@router.get("/goals", response_class=HTMLResponse)
async def financial_goals(
    request: Request
):
    """Financial goals setting and tracking page"""
    if not check_auth(request):
        return RedirectResponse(url="/auth/login", status_code=303)
    
    user = get_demo_user(request)
    return templates.TemplateResponse(
        "insights/goals.html",
        {"request": request, "user": user}
    )
