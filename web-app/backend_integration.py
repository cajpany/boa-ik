"""
Backend Integration for Existing Web App
Add these routes to your existing FastAPI application to proxy Budget API calls
"""

import httpx
import logging
from fastapi import HTTPException
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

# Internal Budget API service URL (within GKE cluster)
BUDGET_API_BASE_URL = "http://budget-api-service:8001"

class BudgetAPIClient:
    """Client to communicate with Budget API service"""
    
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    async def get_budget_summary(self) -> Dict[str, Any]:
        """Get comprehensive budget summary"""
        try:
            response = await self.client.get(f"{BUDGET_API_BASE_URL}/api/budget/summary")
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            logger.error(f"Budget API request failed: {e}")
            raise HTTPException(status_code=503, detail="Budget service unavailable")
        except httpx.HTTPStatusError as e:
            logger.error(f"Budget API HTTP error: {e}")
            raise HTTPException(status_code=e.response.status_code, detail="Budget service error")
    
    async def get_budget_categories(self) -> List[Dict[str, Any]]:
        """Get budget categories with current status"""
        try:
            response = await self.client.get(f"{BUDGET_API_BASE_URL}/api/budget/categories")
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            logger.error(f"Budget API request failed: {e}")
            raise HTTPException(status_code=503, detail="Budget service unavailable")
        except httpx.HTTPStatusError as e:
            logger.error(f"Budget API HTTP error: {e}")
            raise HTTPException(status_code=e.response.status_code, detail="Budget service error")
    
    async def get_ai_recommendations(self) -> List[Dict[str, Any]]:
        """Get AI-generated budget recommendations"""
        try:
            response = await self.client.get(f"{BUDGET_API_BASE_URL}/api/budget/recommendations")
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            logger.error(f"Budget API request failed: {e}")
            raise HTTPException(status_code=503, detail="Budget service unavailable")
        except httpx.HTTPStatusError as e:
            logger.error(f"Budget API HTTP error: {e}")
            raise HTTPException(status_code=e.response.status_code, detail="Budget service error")
    
    async def refresh_budget_data(self) -> Dict[str, str]:
        """Refresh synthetic data and recalculate budgets"""
        try:
            response = await self.client.post(f"{BUDGET_API_BASE_URL}/api/budget/refresh")
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            logger.error(f"Budget API request failed: {e}")
            raise HTTPException(status_code=503, detail="Budget service unavailable")
        except httpx.HTTPStatusError as e:
            logger.error(f"Budget API HTTP error: {e}")
            raise HTTPException(status_code=e.response.status_code, detail="Budget service error")
    
    async def get_budget_analytics(self) -> Dict[str, Any]:
        """Get detailed budget analytics and insights"""
        try:
            response = await self.client.get(f"{BUDGET_API_BASE_URL}/api/budget/analytics")
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            logger.error(f"Budget API request failed: {e}")
            raise HTTPException(status_code=503, detail="Budget service unavailable")
        except httpx.HTTPStatusError as e:
            logger.error(f"Budget API HTTP error: {e}")
            raise HTTPException(status_code=e.response.status_code, detail="Budget service error")

# Add these routes to your existing FastAPI app
"""
Example integration in your main.py:

from backend_integration import BudgetAPIClient

@app.get("/api/budget/summary")
async def get_budget_summary():
    async with BudgetAPIClient() as client:
        return await client.get_budget_summary()

@app.get("/api/budget/categories") 
async def get_budget_categories():
    async with BudgetAPIClient() as client:
        return await client.get_budget_categories()

@app.get("/api/budget/recommendations")
async def get_ai_recommendations():
    async with BudgetAPIClient() as client:
        return await client.get_ai_recommendations()

@app.post("/api/budget/refresh")
async def refresh_budget_data():
    async with BudgetAPIClient() as client:
        return await client.refresh_budget_data()

@app.get("/api/budget/analytics")
async def get_budget_analytics():
    async with BudgetAPIClient() as client:
        return await client.get_budget_analytics()
"""

# Health check function you can add to your existing health endpoint
async def check_budget_api_health() -> Dict[str, Any]:
    """Check if Budget API service is healthy"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/health")
            response.raise_for_status()
            return {
                "budget_api": "healthy",
                "data": response.json()
            }
    except Exception as e:
        logger.warning(f"Budget API health check failed: {e}")
        return {
            "budget_api": "unhealthy",
            "error": str(e)
        }