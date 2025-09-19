"""
Bank of Anthos API Client
Provides async interface to Bank of Anthos microservices
"""
import httpx
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class Transaction:
    """Transaction data model"""
    transaction_id: str
    from_account: str
    to_account: str
    amount: float
    timestamp: str
    description: Optional[str] = None
    
    
@dataclass 
class UserProfile:
    """User profile data model"""
    user_id: str
    username: str
    firstname: str
    lastname: str
    birthday: Optional[str] = None
    timezone: Optional[str] = None


class BankOfAnthosAPI:
    """
    Async client for Bank of Anthos microservices
    Handles communication with all backend services
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.client = httpx.AsyncClient(timeout=30.0)
        self.logger = logging.getLogger(__name__)
        
        # Service URLs
        self.userservice_url = config['userservice_url']
        self.balancereader_url = config['balancereader_url'] 
        self.transactionhistory_url = config['transactionhistory_url']
        self.contacts_url = config['contacts_url']
        
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
        
    # User Service APIs
    async def get_user_profile(self, username: str) -> Optional[UserProfile]:
        """Get user profile from userservice"""
        try:
            response = await self.client.get(f"{self.userservice_url}/users/{username}")
            if response.status_code == 200:
                data = response.json()
                return UserProfile(
                    user_id=data.get('accountid'),
                    username=data.get('username'),
                    firstname=data.get('firstname'), 
                    lastname=data.get('lastname'),
                    birthday=data.get('birthday'),
                    timezone=data.get('timezone')
                )
        except Exception as e:
            self.logger.error(f"Error getting user profile: {e}")
        return None
    
    async def health_check_userservice(self) -> bool:
        """Check userservice health"""
        try:
            response = await self.client.get(f"{self.userservice_url}/ready")
            return response.status_code == 200
        except:
            return False
    
    # Balance Reader APIs
    async def get_account_balance(self, account_id: str) -> Optional[float]:
        """Get account balance from balancereader"""
        try:
            response = await self.client.get(f"{self.balancereader_url}/balances/{account_id}")
            if response.status_code == 200:
                data = response.json()
                return float(data.get('balance', 0))
        except Exception as e:
            self.logger.error(f"Error getting balance: {e}")
        return None
    
    async def health_check_balancereader(self) -> bool:
        """Check balancereader health"""
        try:
            response = await self.client.get(f"{self.balancereader_url}/ready")
            return response.status_code == 200
        except:
            return False
    
    # Transaction History APIs  
    async def get_transaction_history(self, account_id: str, limit: int = 100) -> List[Transaction]:
        """Get transaction history from transactionhistory service"""
        try:
            params = {'limit': limit}
            response = await self.client.get(
                f"{self.transactionhistory_url}/transactions/{account_id}",
                params=params
            )
            if response.status_code == 200:
                data = response.json()
                transactions = []
                for tx in data.get('transactions', []):
                    transactions.append(Transaction(
                        transaction_id=tx.get('transactionId'),
                        from_account=tx.get('fromAccountId'),
                        to_account=tx.get('toAccountId'), 
                        amount=float(tx.get('amount', 0)),
                        timestamp=tx.get('timestamp'),
                        description=tx.get('description')
                    ))
                return transactions
        except Exception as e:
            self.logger.error(f"Error getting transactions: {e}")
        return []
    
    async def health_check_transactionhistory(self) -> bool:
        """Check transactionhistory health"""
        try:
            response = await self.client.get(f"{self.transactionhistory_url}/ready")
            return response.status_code == 200
        except:
            return False
    
    # Contacts APIs
    async def get_user_contacts(self, username: str) -> List[Dict]:
        """Get user contacts from contacts service"""
        try:
            response = await self.client.get(f"{self.contacts_url}/contacts/{username}")
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            self.logger.error(f"Error getting contacts: {e}")
        return []
    
    async def health_check_contacts(self) -> bool:
        """Check contacts service health"""
        try:
            response = await self.client.get(f"{self.contacts_url}/ready")
            return response.status_code == 200
        except:
            return False
    
    # Comprehensive health check
    async def health_check_all(self) -> Dict[str, bool]:
        """Check health of all Bank of Anthos services"""
        return {
            'userservice': await self.health_check_userservice(),
            'balancereader': await self.health_check_balancereader(), 
            'transactionhistory': await self.health_check_transactionhistory(),
            'contacts': await self.health_check_contacts()
        }