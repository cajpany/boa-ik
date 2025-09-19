"""
Rate Limiting Middleware
Prevents brute force attacks and excessive API usage
"""
import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware
import logging

logger = logging.getLogger(__name__)

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate Limiting Middleware
    
    Implements sliding window rate limiting to prevent:
    - Brute force login attempts
    - Excessive API requests
    - DoS attacks
    """
    
    def __init__(self, app):
        super().__init__(app)
        
        # In-memory storage for rate limiting
        # In production, use Redis for distributed rate limiting
        self.request_counts = defaultdict(deque)
        self.login_attempts = defaultdict(deque)
        
        # Rate limiting rules
        self.rules = {
            # General API rate limiting (per IP)
            "general": {
                "window": 60,  # 1 minute window
                "max_requests": 100,  # 100 requests per minute
                "paths": ["*"]  # All paths
            },
            
            # Login endpoint specific limiting (per IP)
            "login": {
                "window": 300,  # 5 minute window
                "max_requests": 5,  # 5 attempts per 5 minutes
                "paths": ["/auth/login"]
            },
            
            # API endpoints limiting (per IP)
            "api": {
                "window": 60,  # 1 minute window
                "max_requests": 60,  # 60 requests per minute
                "paths": ["/api/", "/auth/", "/insights/", "/payments/"]
            }
        }
    
    async def dispatch(self, request: Request, call_next):
        client_ip = self._get_client_ip(request)
        path = request.url.path
        
        # Check rate limits
        for rule_name, rule in self.rules.items():
            if self._path_matches_rule(path, rule["paths"]):
                if self._is_rate_limited(client_ip, rule_name, rule):
                    logger.warning(f"Rate limit exceeded for {client_ip} on {path}")
                    raise HTTPException(
                        status_code=429,
                        detail={
                            "error": "Rate limit exceeded",
                            "retry_after": rule["window"],
                            "rule": rule_name
                        }
                    )
        
        # Record the request
        self._record_request(client_ip, path)
        
        return await call_next(request)
    
    def _get_client_ip(self, request: Request) -> str:
        """Get client IP address, considering proxy headers"""
        # Check for forwarded headers (common in production)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fallback to direct client IP
        return request.client.host if request.client else "unknown"
    
    def _path_matches_rule(self, path: str, rule_paths: list) -> bool:
        """Check if path matches any rule patterns"""
        for rule_path in rule_paths:
            if rule_path == "*":
                return True
            if path.startswith(rule_path):
                return True
        return False
    
    def _is_rate_limited(self, client_ip: str, rule_name: str, rule: dict) -> bool:
        """Check if client has exceeded rate limit for this rule"""
        current_time = time.time()
        window_start = current_time - rule["window"]
        
        # Get request history for this client and rule
        key = f"{client_ip}:{rule_name}"
        if rule_name == "login":
            request_times = self.login_attempts[key]
        else:
            request_times = self.request_counts[key]
        
        # Remove old requests outside the window
        while request_times and request_times[0] < window_start:
            request_times.popleft()
        
        # Check if limit is exceeded
        return len(request_times) >= rule["max_requests"]
    
    def _record_request(self, client_ip: str, path: str):
        """Record this request for rate limiting"""
        current_time = time.time()
        
        # Record for general rate limiting
        self.request_counts[f"{client_ip}:general"].append(current_time)
        
        # Record for login-specific limiting
        if path.startswith("/auth/login"):
            self.login_attempts[f"{client_ip}:login"].append(current_time)
        
        # Record for API-specific limiting
        api_paths = ["/api/", "/auth/", "/insights/", "/payments/"]
        if any(path.startswith(api_path) for api_path in api_paths):
            self.request_counts[f"{client_ip}:api"].append(current_time)
        
        # Clean up old entries periodically (simple cleanup)
        self._cleanup_old_entries()
    
    def _cleanup_old_entries(self):
        """Clean up old entries to prevent memory leaks"""
        current_time = time.time()
        cleanup_threshold = current_time - 3600  # Clean up entries older than 1 hour
        
        # Simple cleanup - remove entries older than threshold
        for key in list(self.request_counts.keys()):
            deque_obj = self.request_counts[key]
            while deque_obj and deque_obj[0] < cleanup_threshold:
                deque_obj.popleft()
            # Remove empty deques
            if not deque_obj:
                del self.request_counts[key]
        
        for key in list(self.login_attempts.keys()):
            deque_obj = self.login_attempts[key]
            while deque_obj and deque_obj[0] < cleanup_threshold:
                deque_obj.popleft()
            # Remove empty deques
            if not deque_obj:
                del self.login_attempts[key]

class RateLimitExceeded(Exception):
    """Custom exception for rate limit exceeded"""
    def __init__(self, rule_name: str, retry_after: int):
        self.rule_name = rule_name
        self.retry_after = retry_after
        super().__init__(f"Rate limit exceeded for {rule_name}. Retry after {retry_after} seconds.")