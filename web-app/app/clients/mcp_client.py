"""
MCP Client Integration
Handles communication with MCP server and Bank of Anthos services
"""
import asyncio
import logging
import aiohttp
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import json

from app.schemas.mcp_schemas import (
    MCPHealthResponse,
    MCPStatusResponse, 
    UserProfileResponse,
    UserDataResponse,
    TransactionAnalysisResponse,
    AccountBalance,
    Transaction,
    ContactInfo,
    MCPErrorResponse,
    MCPTimeoutResponse
)
from app.config import settings

logger = logging.getLogger(__name__)

class MCPClientError(Exception):
    """MCP Client specific errors"""
    pass

class MCPTimeoutError(MCPClientError):
    """MCP request timeout error"""
    pass

class MCPClient:
    """
    Client for communicating with MCP server and Bank of Anthos services
    """
    
    def __init__(self):
        self.settings = settings
        self.base_url = self.settings.MCP_SERVER_URL
        self.timeout = aiohttp.ClientTimeout(total=self.settings.MCP_TIMEOUT)
        self.session: Optional[aiohttp.ClientSession] = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            timeout=self.timeout,
            headers={
                'Content-Type': 'application/json',
                'User-Agent': 'BankOfAnthos-WebApp/1.0'
            }
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Make HTTP request to MCP server
        """
        if not self.session:
            raise MCPClientError("Client session not initialized. Use async context manager.")
        
        url = f"{self.base_url}{endpoint}"
        request_timeout = timeout or 30
        
        try:
            logger.info(f"Making {method} request to {url}")
            
            async with self.session.request(
                method=method,
                url=url,
                json=data,
                params=params,
                timeout=aiohttp.ClientTimeout(total=request_timeout)
            ) as response:
                
                response_data = await response.json()
                
                if response.status >= 400:
                    logger.error(f"MCP request failed: {response.status} - {response_data}")
                    raise MCPClientError(f"Request failed with status {response.status}")
                
                return response_data
                
        except asyncio.TimeoutError:
            logger.error(f"MCP request timeout after {request_timeout}s: {url}")
            raise MCPTimeoutError(f"Request timeout: {endpoint}")
            
        except aiohttp.ClientError as e:
            logger.error(f"MCP client error: {str(e)}")
            raise MCPClientError(f"Client error: {str(e)}")
    
    # Health and Status Endpoints
    
    async def health_check(self) -> MCPHealthResponse:
        """Check MCP server health"""
        try:
            data = await self._make_request('GET', '/health')
            return MCPHealthResponse(**data)
        except Exception as e:
            logger.warning(f"Health check failed: {str(e)}")
            return MCPHealthResponse(
                status='unhealthy',
                timestamp=datetime.now(),
                dependencies={'error': str(e)}
            )
    
    async def get_mcp_status(self) -> MCPStatusResponse:
        """Get MCP protocol status"""
        try:
            data = await self._make_request('GET', '/mcp/status')
            return MCPStatusResponse(**data)
        except Exception as e:
            logger.warning(f"MCP status check failed: {str(e)}")
            return MCPStatusResponse(
                mcp_version='unknown',
                error_count=1,
                last_check=datetime.now()
            )
    
    # User Data Endpoints
    
    async def get_user_profile(self, username: str) -> Optional[UserProfileResponse]:
        """Get user profile from Bank of Anthos"""
        try:
            data = await self._make_request('POST', '/mcp/user/profile', 
                                          data={'username': username})
            if data.get('success'):
                profile_data = data.get('data')
                if profile_data:
                    return UserProfileResponse(**profile_data)
            return None
        except Exception as e:
            logger.error(f"Failed to get user profile for {username}: {str(e)}")
            return None
    
    async def get_user_accounts(self, username: str, account_id: str = "1234567890") -> List[AccountBalance]:
        """Get user account balances"""
        try:
            # Use the comprehensive banking data endpoint
            data = await self._make_request('POST', '/mcp/banking/user-data', 
                                          data={'username': username, 'account_id': account_id})
            if data.get('success'):
                banking_data = data.get('data', {})
                balance = banking_data.get('balance')
                if balance is not None:
                    # Create a mock AccountBalance object since we have limited data
                    account_balance = {
                        'account_id': account_id,
                        'balance': float(balance),
                        'currency': 'USD',
                        'account_name': 'Main Account'
                    }
                    return [AccountBalance(**account_balance)]
            return []
        except Exception as e:
            logger.error(f"Failed to get accounts for {username}: {str(e)}")
            return []
    
    async def get_user_transactions(
        self, 
        username: str, 
        account_id: str = "1234567890",
        limit: int = 50,
        days_back: Optional[int] = None
    ) -> List[Transaction]:
        """Get user transaction history"""
        try:
            # Use MCP transaction analysis endpoint
            data = await self._make_request('POST', '/mcp/banking/transaction-analysis', 
                                          data={'account_id': account_id, 'limit': limit})
            
            if data.get('success'):
                analysis_data = data.get('data', {})
                transactions = analysis_data.get('transactions', [])
                return [Transaction(**txn) for txn in transactions]
            
            return []
            
        except Exception as e:
            logger.error(f"Failed to get transactions for {username}: {str(e)}")
            return []
    
    async def get_user_contacts(self, username: str) -> List[ContactInfo]:
        """Get user contacts"""
        try:
            data = await self._make_request('POST', '/mcp/user/contacts', 
                                          data={'username': username})
            if data.get('success'):
                contact_data = data.get('data', {})
                contacts = contact_data.get('contacts', [])
                return [ContactInfo(**contact) for contact in contacts]
            return []
        except Exception as e:
            logger.error(f"Failed to get contacts for {username}: {str(e)}")
            return []
    
    # Comprehensive User Data
    
    async def get_user_dashboard_data(self, username: str) -> UserDataResponse:
        """
        Get comprehensive user data for dashboard
        Makes parallel requests to optimize loading time
        """
        try:
            # Run all requests in parallel
            tasks = [
                self.get_user_profile(username),
                self.get_user_accounts(username),
                self.get_user_transactions(username, limit=10),
                self.get_user_contacts(username)
            ]
            
            user_profile, accounts, transactions, contacts = await asyncio.gather(*tasks)
            
            # Calculate total balance
            total_balance = sum(account.balance for account in accounts) if accounts else 0
            
            # Handle case where user profile is None
            if not user_profile:
                user_profile = UserProfileResponse(
                    user_id=username,
                    username=username,
                    account_ids=[]
                )
            
            return UserDataResponse(
                user=user_profile,
                accounts=accounts,
                recent_transactions=transactions,
                contacts=contacts,
                total_balance=total_balance
            )
            
        except Exception as e:
            logger.error(f"Failed to get dashboard data for {username}: {str(e)}")
            # Return minimal valid response
            return UserDataResponse(
                user=UserProfileResponse(
                    user_id=username,
                    username=username,
                    account_ids=[]
                ),
                accounts=[],
                recent_transactions=[],
                contacts=[],
                total_balance=0
            )
    
    # AI Integration Endpoints
    
    async def get_transaction_analysis(
        self, 
        username: str, 
        days_back: int = 30
    ) -> TransactionAnalysisResponse:
        """Get transaction analysis optimized for AI processing"""
        try:
            params = {'days_back': days_back}
            data = await self._make_request(
                'GET', 
                f'/users/{username}/analysis', 
                params=params
            )
            return TransactionAnalysisResponse(**data)
            
        except Exception as e:
            logger.error(f"Failed to get transaction analysis for {username}: {str(e)}")
            # Return minimal response
            return TransactionAnalysisResponse(
                username=username,
                analysis_period_days=days_back,
                transactions=[],
                total_transactions=0,
                total_amount=0,
                categories={},
                merchants={},
                date_range={}
            )
    
    async def request_ai_categorization(
        self, 
        username: str, 
        transaction_ids: List[str]
    ) -> Dict[str, Any]:
        """Request AI categorization for specific transactions"""
        try:
            data = {
                'username': username,
                'transaction_ids': transaction_ids
            }
            response = await self._make_request('POST', '/ai/categorize', data=data)
            return response
            
        except Exception as e:
            logger.error(f"Failed to request AI categorization: {str(e)}")
            return {'error': str(e), 'categorized': []}
    
    # Account Operations
    
    async def create_payment(
        self, 
        from_username: str, 
        to_username: str, 
        amount: float, 
        description: str
    ) -> Dict[str, Any]:
        """Create a payment transaction"""
        try:
            data = {
                'from_username': from_username,
                'to_username': to_username,
                'amount': amount,
                'description': description
            }
            response = await self._make_request('POST', '/payments', data=data)
            return response
            
        except Exception as e:
            logger.error(f"Failed to create payment: {str(e)}")
            return {'error': str(e), 'success': False}
    
    # Utility Methods
    
    async def ping(self) -> bool:
        """Simple connectivity test"""
        try:
            await self._make_request('GET', '/ping', timeout=5)
            return True
        except Exception:
            return False

# Global client instance
_mcp_client: Optional[MCPClient] = None

async def get_mcp_client() -> MCPClient:
    """
    Get or create MCP client instance
    This ensures we reuse the same client session
    """
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = MCPClient()
        await _mcp_client.__aenter__()
    return _mcp_client

async def close_mcp_client():
    """Close MCP client session"""
    global _mcp_client
    if _mcp_client is not None:
        await _mcp_client.__aexit__(None, None, None)
        _mcp_client = None