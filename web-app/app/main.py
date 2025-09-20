"""
AI-Enhanced Banking Web Application
Main FastAPI application entry point
"""
from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.sessions import SessionMiddleware
import os
import logging
from contextlib import asynccontextmanager

# Import route modules
from .routes import auth, dashboard, accounts, transactions, payments, insights, support, api
from .routes.ai_agents_routes import router as ai_agents_router
from .database import engine, Base
from .config import settings
from .middleware import CSRFMiddleware, SecurityHeadersMiddleware, RateLimitMiddleware
from .clients.mcp_client import close_mcp_client
from .clients.ai_client import close_ai_client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create database tables on startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting AI Banking Web Application...")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    logger.info("Database initialized")
    logger.info("Application startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    await close_mcp_client()
    await close_ai_client()
    logger.info("Application shutdown complete")

# Create FastAPI app
app = FastAPI(
    title="AI Banking Platform",
    description="AI-Enhanced Banking Web Application built on Bank of Anthos",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Security middleware (order matters - CSRF should be after session)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS
)

# Add security headers middleware
app.add_middleware(
    SecurityHeadersMiddleware,
    enable_hsts=settings.HTTPS_ONLY
)

# Add rate limiting middleware
app.add_middleware(RateLimitMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Session middleware for authentication
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY,
    max_age=settings.SESSION_MAX_AGE,
    same_site="lax",
    https_only=settings.HTTPS_ONLY
)

# CSRF middleware (must be after SessionMiddleware)
app.add_middleware(
    CSRFMiddleware,
    secret_key=settings.SECRET_KEY
)

# Static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Templates
templates = Jinja2Templates(directory="app/templates")

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(dashboard.router, prefix="", tags=["Dashboard"])
app.include_router(accounts.router, prefix="/accounts", tags=["Accounts"])
app.include_router(transactions.router, prefix="/transactions", tags=["Transactions"])
app.include_router(payments.router, prefix="/payments", tags=["Payments"])
app.include_router(insights.router, prefix="/insights", tags=["Insights"])
app.include_router(support.router, prefix="/support", tags=["Support"])
app.include_router(api.router, prefix="/api", tags=["API"])
app.include_router(ai_agents_router, prefix="", tags=["AI Agents"])

@app.get("/")
async def root(request: Request):
    """Root endpoint - redirect to dashboard or login"""
    user_id = request.session.get("user_id")
    if user_id:
        return templates.TemplateResponse("dashboard.html", {"request": request})
    else:
        return templates.TemplateResponse("auth/login.html", {"request": request})

@app.get("/health")
async def health_check():
    """Health check endpoint for Kubernetes"""
    return {
        "status": "healthy",
        "service": "ai-banking-web-app",
        "version": "1.0.0"
    }

@app.get("/api/status")
async def api_status():
    """API status with external service connectivity"""
    from .clients.mcp_client import get_mcp_client
    from .clients.ai_client import get_ai_client
    
    status = {
        "app": "healthy",
        "database": "connected",
        "mcp_server": "unknown",
        "ai_agent": "unknown"
    }
    
    # Check MCP Server
    try:
        mcp = await get_mcp_client()
        mcp_health = await mcp.health_check()
        status["mcp_server"] = mcp_health.status
    except Exception as e:
        status["mcp_server"] = f"error: {str(e)}"
    
    # Check AI Agent
    try:
        ai = await get_ai_client()
        ai_health = await ai.health_check()
        status["ai_agent"] = "healthy" if ai_health else "unhealthy"
    except Exception as e:
        status["ai_agent"] = f"error: {str(e)}"
    
    return status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )