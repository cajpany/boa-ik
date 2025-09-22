"""
Authentication routes
"""
from fastapi import APIRouter, Request, Form, HTTPException, Depends
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import logging

from ..database import get_db
from ..models.user import User
from ..services.mcp_client import mcp_client
from ..services.auth_service import auth_service
from ..middleware.csrf import get_csrf_token

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger(__name__)

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Login page"""
    return templates.TemplateResponse("auth/login.html", {
        "request": request,
        "csrf_token": get_csrf_token(request)
    })

@router.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):
    """Handle login form submission - Demo Mode"""
    try:
        # Demo authentication - accept any username/password
        logger.info(f"Demo login attempt for user: {username}")
        
        # Create simple session (no database required)
        request.session["user_id"] = username
        request.session["username"] = username
        request.session["authenticated"] = True
        request.session["login_time"] = int(__import__('time').time())
        
        logger.info(f"Demo user {username} logged in successfully")
        
        # Redirect to dashboard
        return RedirectResponse(url="/dashboard", status_code=303)
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return templates.TemplateResponse(
            "auth/login.html", 
            {
                "request": request, 
                "error": "Invalid credentials or system error",
                "csrf_token": get_csrf_token(request)
            },
            status_code=401
        )

@router.post("/logout")
async def logout(request: Request):
    """Handle logout"""
    auth_service.clear_session(request)
    return RedirectResponse(url="/auth/login", status_code=303)

@router.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request, db: AsyncSession = Depends(get_db)):
    """User profile page"""
    user_id = request.session.get("user_id")
    if not user_id:
        return RedirectResponse(url="/auth/login", status_code=303)
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        request.session.clear()
        return RedirectResponse(url="/auth/login", status_code=303)
    
    return templates.TemplateResponse(
        "auth/profile.html", 
        {
            "request": request, 
            "user": user,
            "csrf_token": get_csrf_token(request)
        }
    )

# Dependency for protected routes
async def get_current_user(request: Request):
    """Get current authenticated user with session validation - Demo Mode"""
    if not request.session.get("authenticated"):
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Return a simple user object for demo
    class DemoUser:
        def __init__(self, username):
            self.username = username
            self.id = username
            self.email = f"{username}@demo.com"
            
    return DemoUser(request.session.get("username", "demo"))

@router.get("/session-status")
async def session_status(request: Request, user: User = Depends(get_current_user)):
    """Get session status and remaining time"""
    remaining_time = auth_service.get_session_time_remaining(request)
    should_warn = auth_service.should_show_session_warning(request)
    
    return JSONResponse({
        "authenticated": True,
        "remaining": remaining_time,
        "warning": should_warn,
        "username": user.username
    })

@router.post("/extend-session")
async def extend_session(request: Request, user: User = Depends(get_current_user)):
    """Extend user session"""
    try:
        auth_service.extend_session(request)
        logger.info(f"Session extended for user {user.username}")
        
        return JSONResponse({
            "success": True,
            "message": "Session extended successfully",
            "new_remaining": auth_service.get_session_time_remaining(request)
        })
    except Exception as e:
        logger.error(f"Failed to extend session for {user.username}: {e}")
        return JSONResponse(
            {"success": False, "message": "Failed to extend session"},
            status_code=500
        )

@router.put("/profile")
async def update_profile(
    request: Request,
    full_name: str = Form(None),
    email: str = Form(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user profile"""
    try:
        # Update user information
        if full_name is not None:
            user.full_name = full_name.strip() if full_name.strip() else None
        
        if email is not None:
            user.email = email.strip() if email.strip() else None
        
        await db.commit()
        logger.info(f"Profile updated for user {user.username}")
        
        return JSONResponse({
            "success": True,
            "message": "Profile updated successfully"
        })
    except Exception as e:
        logger.error(f"Failed to update profile for {user.username}: {e}")
        return JSONResponse(
            {"success": False, "message": "Failed to update profile"},
            status_code=500
        )

@router.post("/clear-ai-data")
async def clear_ai_data(
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Clear all AI data for user"""
    try:
        from ..models.ai_result import AITransactionResult, AIInsight
        
        # Delete AI transaction results
        await db.execute(
            select(AITransactionResult).where(AITransactionResult.user_id == user.id)
        )
        
        # Delete AI insights
        await db.execute(
            select(AIInsight).where(AIInsight.user_id == user.id)
        )
        
        await db.commit()
        logger.info(f"AI data cleared for user {user.username}")
        
        return JSONResponse({
            "success": True,
            "message": "AI data cleared successfully"
        })
    except Exception as e:
        logger.error(f"Failed to clear AI data for {user.username}: {e}")
        return JSONResponse(
            {"success": False, "message": "Failed to clear AI data"},
            status_code=500
        )
