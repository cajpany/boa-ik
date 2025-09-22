"""
Payment routes - Transfers and payments with AI integration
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
async def payments_page(request: Request):
    """Payments page placeholder"""
    try:
        user = get_demo_user(request)
    except HTTPException:
        return RedirectResponse(url="/auth/login", status_code=303)
    
    # Demo data for payments template
    context = {
        "request": request, 
        "user": user,
        "total_balance": 10691.34,
        "last_updated": "just now",
        "payment_methods": [
            {
                "account_name": "Main Checking",
                "account_number": "****1234",
                "balance": 2456.78,
                "is_primary": True
            },
            {
                "account_name": "Savings Account", 
                "account_number": "****5678",
                "balance": 8234.56,
                "is_primary": False
            }
        ],
        "recent_payments": [
            {
                "id": 1,
                "recipient_name": "Electric Company",
                "amount": 89.50,
                "payment_type": "bill_payment",
                "status": "completed",
                "created_at": "2025-09-20T14:30:00Z"
            },
            {
                "id": 2,
                "recipient_name": "John Doe",
                "amount": 250.00,
                "payment_type": "internal_transfer",
                "status": "completed",
                "created_at": "2025-09-19T10:15:00Z"
            }
        ]
    }
    
    return templates.TemplateResponse(
        "payments/dashboard.html",
        context
    )
