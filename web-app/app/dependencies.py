"""
FastAPI Dependencies
Provides dependency injection for common services
"""
from typing import AsyncGenerator
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.clients.mcp_client import MCPClient, get_mcp_client
from app.clients.ai_client import AIClient, get_ai_client
from app.auth.session import get_current_user
from app.schemas.auth import User

# Security schemes
bearer_scheme = HTTPBearer(auto_error=False)

async def get_mcp_client_dependency() -> AsyncGenerator[MCPClient, None]:
    """
    FastAPI dependency to provide MCP client
    """
    client = await get_mcp_client()
    try:
        yield client
    except Exception as e:
        # Log error but don't close session as it's shared
        import logging
        logging.getLogger(__name__).error(f"Error in MCP client dependency: {e}")
        raise

async def get_ai_client_dependency() -> AsyncGenerator[AIClient, None]:
    """
    FastAPI dependency to provide AI client
    """
    client = await get_ai_client()
    try:
        yield client
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Error in AI client dependency: {e}")
        raise

async def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
) -> User:
    """
    FastAPI dependency for JWT-based authentication
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        user = await get_current_user(credentials.credentials)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return user
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def get_optional_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
) -> User | None:
    """
    Optional authentication - returns user if authenticated, None otherwise
    """
    if not credentials:
        return None
    
    try:
        return await get_current_user(credentials.credentials)
    except Exception:
        return None