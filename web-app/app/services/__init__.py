"""
Service layer for external integrations and business logic
"""
from .mcp_client import MCPClient, mcp_client
from .ai_client import AIClient, ai_client
from .auth_service import AuthService, auth_service

__all__ = [
    "MCPClient",
    "mcp_client", 
    "AIClient",
    "ai_client",
    "AuthService",
    "auth_service"
]
