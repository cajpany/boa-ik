"""
AI Agent Client
Connects to existing AI Agent for transaction intelligence
"""
import httpx
import logging
from typing import Dict, List, Optional, Any
from ..config import settings

logger = logging.getLogger(__name__)

class AIClient:
    """Client for AI Agent communication"""
    
    def __init__(self):
        self.base_url = settings.AI_AGENT_URL
        self.timeout = settings.AI_TIMEOUT
        
    async def _make_request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make HTTP request to AI agent with error handling"""
        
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
                logger.error(f"Timeout connecting to AI agent: {url}")
                raise Exception("AI agent timeout")
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error from AI agent: {e.response.status_code}")
                raise Exception(f"AI agent error: {e.response.status_code}")
            except Exception as e:
                logger.error(f"Error connecting to AI agent: {str(e)}")
                raise Exception(f"AI agent connection failed: {str(e)}")
    
    async def health_check(self) -> bool:
        """Check AI agent health"""
        try:
            result = await self._make_request("GET", "/health")
            return result.get("status") in ["healthy", "running"]
        except:
            return False
    
    async def get_capabilities(self) -> Dict[str, Any]:
        """Get AI agent capabilities"""
        return await self._make_request("GET", "/agent/capabilities")
    
    # AI Analysis endpoints
    async def categorize_transactions(
        self, 
        username: str, 
        limit: int = 50
    ) -> Dict[str, Any]:
        """Categorize user transactions using AI"""
        return await self._make_request("POST", "/agent/categorize", {
            "username": username,
            "limit": limit
        })
    
    async def analyze_spending(
        self, 
        username: str, 
        days_back: int = 30
    ) -> Dict[str, Any]:
        """Analyze spending patterns"""
        return await self._make_request("POST", "/agent/analyze", {
            "username": username,
            "days_back": days_back
        })
    
    async def generate_budget_recommendations(
        self, 
        username: str,
        monthly_income: Optional[float] = None,
        financial_goals: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Generate AI budget recommendations"""
        data = {"username": username}
        if monthly_income:
            data["monthly_income"] = monthly_income
        if financial_goals:
            data["financial_goals"] = financial_goals
            
        return await self._make_request("POST", "/agent/budget", data)
    
    async def full_analysis(self, username: str) -> Dict[str, Any]:
        """Get comprehensive AI analysis for user"""
        return await self._make_request("POST", "/agent/full-analysis", {
            "username": username
        })
    
    # Support and explanations
    async def explain_transaction(
        self, 
        transaction_data: Dict[str, Any],
        question: str = "Why was this transaction categorized this way?"
    ) -> Dict[str, Any]:
        """Ask AI to explain transaction categorization"""
        return await self._make_request("POST", "/agent/explain", {
            "transaction": transaction_data,
            "question": question
        })
    
    async def chat_support(
        self, 
        username: str,
        message: str,
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Chat with AI support assistant"""
        data = {
            "username": username,
            "message": message
        }
        if context:
            data["context"] = context
            
        return await self._make_request("POST", "/agent/chat", data)

# Global instance
ai_client = AIClient()