"""
CSRF Protection Middleware
Prevents Cross-Site Request Forgery attacks
"""
import secrets
import hashlib
import hmac
from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import logging

logger = logging.getLogger(__name__)

class CSRFMiddleware(BaseHTTPMiddleware):
    """
    CSRF Protection Middleware
    
    Generates and validates CSRF tokens for forms to prevent
    cross-site request forgery attacks.
    """
    
    def __init__(self, app, secret_key: str):
        super().__init__(app)
        self.secret_key = secret_key.encode()
        
        # Exempt paths that don't need CSRF protection
        self.exempt_paths = {
            "/health",
            "/api/status",
            "/static",
            "/auth/login"  # Initial login form display
        }
        
        # Methods that require CSRF validation
        self.protected_methods = {"POST", "PUT", "DELETE", "PATCH"}
    
    async def dispatch(self, request: Request, call_next):
        # Skip CSRF for exempt paths and safe methods
        if (self._is_exempt_path(request.url.path) or 
            request.method not in self.protected_methods):
            return await call_next(request)
        
        # Generate CSRF token for GET requests
        if request.method == "GET":
            response = await call_next(request)
            csrf_token = self._generate_csrf_token(request)
            request.session["csrf_token"] = csrf_token
            return response
        
        # Validate CSRF token for protected methods
        if not await self._validate_csrf_token(request):
            logger.warning(f"CSRF validation failed for {request.url.path}")
            raise HTTPException(
                status_code=403, 
                detail="CSRF token validation failed"
            )
        
        return await call_next(request)
    
    def _is_exempt_path(self, path: str) -> bool:
        """Check if path is exempt from CSRF protection"""
        for exempt_path in self.exempt_paths:
            if path.startswith(exempt_path):
                return True
        return False
    
    def _generate_csrf_token(self, request: Request) -> str:
        """Generate a CSRF token for the session"""
        # Create a unique token based on session and secret
        session_id = request.session.get("session_id", secrets.token_hex(16))
        
        # Ensure session has an ID
        if "session_id" not in request.session:
            request.session["session_id"] = session_id
        
        # Generate token using HMAC
        message = f"{session_id}:{request.client.host if request.client else 'unknown'}"
        token = hmac.new(
            self.secret_key,
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return token
    
    async def _validate_csrf_token(self, request: Request) -> bool:
        """Validate CSRF token from form or header"""
        try:
            # Get stored token from session
            stored_token = request.session.get("csrf_token")
            if not stored_token:
                return False
            
            # Get submitted token from form or header
            submitted_token = None
            
            # Try form data first
            if request.headers.get("content-type", "").startswith("application/x-www-form-urlencoded"):
                form_data = await request.form()
                submitted_token = form_data.get("csrf_token")
            
            # Try header as fallback
            if not submitted_token:
                submitted_token = request.headers.get("X-CSRF-Token")
            
            if not submitted_token:
                return False
            
            # Use timing-safe comparison
            return hmac.compare_digest(stored_token, submitted_token)
            
        except Exception as e:
            logger.error(f"CSRF validation error: {e}")
            return False

def get_csrf_token(request: Request) -> str:
    """Helper function to get CSRF token for templates"""
    return request.session.get("csrf_token", "")