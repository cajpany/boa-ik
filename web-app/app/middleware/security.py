"""
Security Headers Middleware
Adds important security headers to all responses
"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import logging

logger = logging.getLogger(__name__)

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Security Headers Middleware
    
    Adds essential security headers to protect against common attacks:
    - X-Frame-Options: Prevents clickjacking
    - X-Content-Type-Options: Prevents MIME sniffing
    - X-XSS-Protection: XSS protection
    - Referrer-Policy: Controls referrer information
    - Content-Security-Policy: Prevents XSS and injection attacks
    """
    
    def __init__(self, app, enable_hsts: bool = False):
        super().__init__(app)
        self.enable_hsts = enable_hsts
        
        # Define security headers
        self.security_headers = {
            "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff", 
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "X-Permitted-Cross-Domain-Policies": "none"
            # Cross-Origin policies disabled for HTTP demo
            # "Cross-Origin-Embedder-Policy": "require-corp",
            # "Cross-Origin-Opener-Policy": "same-origin",
            # "Cross-Origin-Resource-Policy": "same-site"
        }
        
        # Content Security Policy for our banking app
        # Note: Using 'unsafe-inline' and 'unsafe-eval' for demo with CDN resources and Alpine.js
        # In production, use nonces or hashes
        self.csp_policy = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.tailwindcss.com https://unpkg.com https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com https://cdnjs.cloudflare.com; "
            "img-src 'self' data: https:; "
            "font-src 'self' https://cdnjs.cloudflare.com; "
            "connect-src 'self' https://cdn.jsdelivr.net http://34.29.142.69 http://34.46.157.136 http://34.44.90.53; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "object-src 'none'"
        )
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Add security headers
        for header, value in self.security_headers.items():
            response.headers[header] = value
        
        # Add Content Security Policy
        response.headers["Content-Security-Policy"] = self.csp_policy
        
        # Add HSTS for HTTPS in production
        if self.enable_hsts and request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )
        
        # Add security headers for API responses
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        
        return response