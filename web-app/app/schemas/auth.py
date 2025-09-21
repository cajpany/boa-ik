"""
Authentication schemas for FastAPI
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    full_name: Optional[str] = Field(None, max_length=255)


class UserCreate(UserBase):
    """Schema for creating a new user"""
    bank_user_id: Optional[str] = Field(None, max_length=100)


class User(UserBase):
    """Schema for user response"""
    id: int
    bank_user_id: Optional[str] = None
    is_active: bool = True
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    """Schema for updating user information"""
    email: Optional[str] = Field(None, max_length=255)
    full_name: Optional[str] = Field(None, max_length=255)


class LoginRequest(BaseModel):
    """Schema for login request"""
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1)


class LoginResponse(BaseModel):
    """Schema for login response"""
    success: bool
    message: str
    user: Optional[User] = None
    redirect_url: Optional[str] = None


class SessionStatus(BaseModel):
    """Schema for session status"""
    authenticated: bool
    remaining: Optional[int] = None
    warning: bool = False
    username: Optional[str] = None


class TokenData(BaseModel):
    """Schema for JWT token data"""
    username: Optional[str] = None
    user_id: Optional[int] = None