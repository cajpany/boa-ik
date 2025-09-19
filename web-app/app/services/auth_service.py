"""
Authentication Service
Handles password validation, session management, and security features
"""
import re
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from passlib.context import CryptContext
from fastapi import Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from ..config import settings
from ..models.user import User
import logging

logger = logging.getLogger(__name__)

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    """Authentication service with security features"""
    
    @staticmethod
    def validate_password(password: str) -> Dict[str, Any]:
        """
        Validate password strength
        Returns validation result with errors if any
        """
        errors = []
        
        # Skip validation for demo mode
        if not settings.REQUIRE_STRONG_PASSWORDS:
            return {"valid": True, "errors": []}
        
        # Check minimum length
        if len(password) < settings.PASSWORD_MIN_LENGTH:
            errors.append(f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters long")
        
        # Check for uppercase letter
        if not re.search(r"[A-Z]", password):
            errors.append("Password must contain at least one uppercase letter")
        
        # Check for lowercase letter
        if not re.search(r"[a-z]", password):
            errors.append("Password must contain at least one lowercase letter")
        
        # Check for digit
        if not re.search(r"\d", password):
            errors.append("Password must contain at least one number")
        
        # Check for special character
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            errors.append("Password must contain at least one special character")
        
        # Check for common passwords (basic check)
        common_passwords = {
            "password", "123456", "password123", "admin", "qwerty", 
            "letmein", "welcome", "monkey", "dragon", "master"
        }
        if password.lower() in common_passwords:
            errors.append("Password is too common, please choose a stronger password")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using bcrypt"""
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def is_session_expired(request: Request) -> bool:
        """Check if session has expired"""
        login_time = request.session.get("login_time")
        if not login_time:
            return True
        
        # Convert string back to datetime
        try:
            login_datetime = datetime.fromisoformat(login_time)
            expiry_time = login_datetime + timedelta(seconds=settings.SESSION_MAX_AGE)
            return datetime.now() > expiry_time
        except (ValueError, TypeError):
            return True
    
    @staticmethod
    def get_session_time_remaining(request: Request) -> Optional[int]:
        """Get remaining session time in seconds"""
        login_time = request.session.get("login_time")
        if not login_time:
            return None
        
        try:
            login_datetime = datetime.fromisoformat(login_time)
            expiry_time = login_datetime + timedelta(seconds=settings.SESSION_MAX_AGE)
            remaining = (expiry_time - datetime.now()).total_seconds()
            return max(0, int(remaining))
        except (ValueError, TypeError):
            return None
    
    @staticmethod
    def should_show_session_warning(request: Request) -> bool:
        """Check if should show session expiry warning"""
        remaining = AuthService.get_session_time_remaining(request)
        if remaining is None:
            return False
        return remaining <= settings.SESSION_WARNING_TIME
    
    @staticmethod
    def extend_session(request: Request):
        """Extend session by updating login time"""
        request.session["login_time"] = datetime.now().isoformat()
        request.session["last_activity"] = datetime.now().isoformat()
    
    @staticmethod
    def create_secure_session(request: Request, user: User):
        """Create a secure session for authenticated user"""
        now = datetime.now()
        
        # Generate session ID
        session_id = secrets.token_hex(32)
        
        # Store session data
        request.session.update({
            "user_id": user.id,
            "username": user.username,
            "session_id": session_id,
            "login_time": now.isoformat(),
            "last_activity": now.isoformat(),
            "user_agent_hash": hashlib.sha256(
                request.headers.get("user-agent", "").encode()
            ).hexdigest()[:16],
            "ip_address": AuthService.get_client_ip(request)
        })
    
    @staticmethod
    def validate_session_integrity(request: Request) -> bool:
        """Validate session hasn't been tampered with"""
        stored_agent_hash = request.session.get("user_agent_hash")
        stored_ip = request.session.get("ip_address")
        
        if not stored_agent_hash or not stored_ip:
            return False
        
        # Check user agent hasn't changed
        current_agent_hash = hashlib.sha256(
            request.headers.get("user-agent", "").encode()
        ).hexdigest()[:16]
        
        if current_agent_hash != stored_agent_hash:
            logger.warning("Session validation failed: User agent changed")
            return False
        
        # Check IP address hasn't changed (with some flexibility for mobile)
        current_ip = AuthService.get_client_ip(request)
        if current_ip != stored_ip:
            # Allow IP changes but log them
            logger.info(f"IP address changed from {stored_ip} to {current_ip}")
        
        return True
    
    @staticmethod
    def get_client_ip(request: Request) -> str:
        """Get client IP address"""
        # Check for forwarded headers
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown"
    
    @staticmethod
    def clear_session(request: Request):
        """Securely clear session data"""
        # Log logout for security monitoring
        username = request.session.get("username", "unknown")
        logger.info(f"User {username} logged out")
        
        # Clear all session data
        request.session.clear()
    
    @staticmethod
    async def get_user_by_session(
        request: Request, 
        db: AsyncSession
    ) -> Optional[User]:
        """Get user from session with validation"""
        
        # Check if session exists and is valid
        user_id = request.session.get("user_id")
        if not user_id:
            return None
        
        # Check session expiry
        if AuthService.is_session_expired(request):
            AuthService.clear_session(request)
            return None
        
        # Validate session integrity
        if not AuthService.validate_session_integrity(request):
            AuthService.clear_session(request)
            return None
        
        # Get user from database
        try:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            
            if user and user.is_active:
                # Update last activity
                request.session["last_activity"] = datetime.now().isoformat()
                return user
            else:
                AuthService.clear_session(request)
                return None
                
        except Exception as e:
            logger.error(f"Error getting user from session: {e}")
            AuthService.clear_session(request)
            return None

# Global instance
auth_service = AuthService()