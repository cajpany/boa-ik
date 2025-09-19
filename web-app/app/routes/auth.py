"""
Authentication routes
"""
from fastapi import APIRouter, Request, Form, HTTPException, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import logging

from ..database import get_db
from ..models.user import User
from ..services.mcp_client import mcp_client

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger(__name__)

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Login page"""
    return templates.TemplateResponse("auth/login.html", {"request": request})

@router.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: AsyncSession = Depends(get_db)
):
    """Handle login form submission"""
    try:
        # For demo purposes, we'll validate against MCP/Bank of Anthos
        # In production, implement proper password validation
        
        # Try to get user profile from MCP to validate user exists
        try:
            user_profile = await mcp_client.get_user_profile(username)
            logger.info(f"User {username} validated against Bank of Anthos")
        except Exception as e:
            logger.warning(f"Failed to validate user {username}: {str(e)}")
            # For demo, allow any username/password combination
            user_profile = {"username": username, "email": f"{username}@example.com"}
        
        # Check if user exists in local database
        result = await db.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        
        if not user:
            # Create new user record
            user = User(
                username=username,
                email=user_profile.get("email", f"{username}@example.com"),
                full_name=user_profile.get("full_name", username.title()),
                bank_user_id=user_profile.get("user_id", username)
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            logger.info(f"Created new user record for {username}")
        
        # Set session
        request.session["user_id"] = user.id
        request.session["username"] = user.username
        
        # Update last login
        from sqlalchemy import func
        user.last_login = func.now()
        await db.commit()
        
        # Redirect to dashboard
        return RedirectResponse(url="/dashboard", status_code=303)
        
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return templates.TemplateResponse(
            "auth/login.html", 
            {
                "request": request, 
                "error": "Invalid credentials or system error"
            },
            status_code=401
        )

@router.post("/logout")
async def logout(request: Request):
    """Handle logout"""
    request.session.clear()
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
        {"request": request, "user": user}
    )

# Dependency for protected routes
async def get_current_user(request: Request, db: AsyncSession = Depends(get_db)) -> User:
    """Get current authenticated user"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user