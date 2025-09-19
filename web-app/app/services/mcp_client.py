"""
MCP (Model Context Protocol) Client
Connects to existing MCP Server for Bank of Anthos API integration
"""
import httpx
import logging
from typing import Dict, List, Optional, Any
from ..config import settings

logger = logging.getLogger(__name__)

class MCPClient:
    """Client for MCP Server communication"""
    
    def __init__(self):
        self.base_url = settings.MCP_SERVER_URL
        self.timeout = settings.MCP_TIMEOUT
        
    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make HTTP request to MCP server with error handling"""
        
        url = f"{self.base_url}{endpoint}"
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                if method.upper() == "GET":
                    response = await client.get(url)
                else:
                    response = await client.post(url, json=data)
                
                response.raise_for_status()
                return response.json()
                
            except httpx.TimeoutException:
                logger.error(f"Timeout connecting to MCP server: {url}")
                raise Exception("MCP server timeout")
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error from MCP server: {e.response.status_code}")
                raise Exception(f"MCP server error: {e.response.status_code}")
            except Exception as e:
                logger.error(f"Error connecting to MCP server: {str(e)}")
                raise Exception(f"MCP server connection failed: {str(e)}")
    
    async def health_check(self) -> bool:
        """Check MCP server health"""
        try:
            result = await self._make_request("GET", "/health")
            return result.get("status") == "healthy"
        except:
            return False
    
    async def get_mcp_status(self) -> Dict[str, Any]:
        """Get MCP server status"""
        return await self._make_request("GET", "/mcp/status")
    
    # User-related endpoints
    async def get_user_profile(self, username: str) -> Dict[str, Any]:
        """Get user profile from Bank of Anthos"""
        return await self._make_request("POST", "/mcp/user/profile", {
            "username": username
        })
    
    async def get_user_balance(self, account_id: str) -> Dict[str, Any]:
        """Get account balance"""
        return await self._make_request("POST", "/mcp/user/balance", {
            "account_id": account_id
        })
    
    async def get_user_contacts(self, username: str) -> Dict[str, Any]:
        """Get user contacts"""
        return await self._make_request("POST", "/mcp/user/contacts", {
            "username": username
        })
    
    # Transaction endpoints
    async def get_transaction_history(
        self, 
        account_id: str, 
        limit: int = 50
    ) -> Dict[str, Any]:
        """Get transaction history"""
        return await self._make_request("POST", "/mcp/transactions/history", {
            "account_id": account_id,
            "limit": limit
        })
    
    # Comprehensive data endpoints
    async def get_user_data(self, username: str) -> Dict[str, Any]:
        """Get comprehensive user data"""
        return await self._make_request("POST", "/mcp/banking/user-data", {
            "username": username
        })
    
    async def get_transaction_analysis_data(
        self, 
        username: str, 
        days_back: int = 30
    ) -> Dict[str, Any]:
        """Get transaction data optimized for AI analysis"""
        return await self._make_request("POST", "/mcp/banking/transaction-analysis", {
            "username": username,
            "days_back": days_back
        })

# Global instance
mcp_client = MCPClient()