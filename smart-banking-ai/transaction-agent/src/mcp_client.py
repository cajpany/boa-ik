"""
MCP Client for Transaction Intelligence Agent
Handles communication with the MCP Server to get banking data
"""
import httpx
import logging
from typing import Dict, List, Optional, Any
import asyncio


class MCPClient:
    """
    Client for communicating with MCP Server
    Retrieves banking data for AI analysis
    """
    
    def __init__(self, mcp_url: str, timeout: int = 30):
        self.mcp_url = mcp_url.rstrip('/')
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)
        self.logger = logging.getLogger(__name__)
        
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
    
    async def health_check(self) -> bool:
        """Check if MCP server is healthy"""
        try:
            response = await self.client.get(f"{self.mcp_url}/health")
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"MCP health check failed: {e}")
            return False
    
    async def get_user_profile(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user profile from MCP server"""
        try:
            response = await self.client.post(
                f"{self.mcp_url}/mcp/user/profile",
                json={"username": username}
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('data')
            else:
                self.logger.error(f"Failed to get user profile: {response.status_code}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting user profile: {e}")
            return None
    
    async def get_user_balance(self, account_id: str) -> Optional[float]:
        """Get user account balance from MCP server"""
        try:
            response = await self.client.post(
                f"{self.mcp_url}/mcp/user/balance",
                json={"account_id": account_id}
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('data', {}).get('balance')
            else:
                self.logger.error(f"Failed to get balance: {response.status_code}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting balance: {e}")
            return None
    
    async def get_transaction_history(
        self, 
        account_id: str, 
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get transaction history from MCP server"""
        try:
            response = await self.client.post(
                f"{self.mcp_url}/mcp/transactions/history",
                json={"account_id": account_id, "limit": limit}
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('data', {}).get('transactions', [])
            else:
                self.logger.error(f"Failed to get transactions: {response.status_code}")
                return []
                
        except Exception as e:
            self.logger.error(f"Error getting transactions: {e}")
            return []
    
    async def get_user_contacts(self, username: str) -> List[Dict[str, Any]]:
        """Get user contacts from MCP server"""
        try:
            response = await self.client.post(
                f"{self.mcp_url}/mcp/user/contacts",
                json={"username": username}
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('data', {}).get('contacts', [])
            else:
                self.logger.error(f"Failed to get contacts: {response.status_code}")
                return []
                
        except Exception as e:
            self.logger.error(f"Error getting contacts: {e}")
            return []
    
    async def get_user_banking_data(
        self, 
        username: str, 
        account_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get comprehensive user banking data from MCP server"""
        try:
            response = await self.client.post(
                f"{self.mcp_url}/mcp/banking/user-data",
                json={"username": username, "account_id": account_id}
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('data')
            else:
                self.logger.error(f"Failed to get banking data: {response.status_code}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting banking data: {e}")
            return None
    
    async def get_transaction_analysis_data(
        self, 
        account_id: str, 
        limit: int = 50
    ) -> Optional[Dict[str, Any]]:
        """Get transaction data optimized for AI analysis from MCP server"""
        try:
            response = await self.client.post(
                f"{self.mcp_url}/mcp/banking/transaction-analysis",
                json={"account_id": account_id, "limit": limit}
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('data')
            else:
                self.logger.error(f"Failed to get transaction analysis data: {response.status_code}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting transaction analysis data: {e}")
            return None