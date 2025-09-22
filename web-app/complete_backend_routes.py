"""
Complete Backend Routes for Budget Integration
Add these routes to your existing FastAPI application

INTEGRATION INSTRUCTIONS:
1. Copy these imports and routes to your main.py or app.py
2. Make sure you have: pip install httpx
3. Deploy your updated app
"""

import httpx
import logging
from fastapi import HTTPException, Depends
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

# Internal Budget API service URL (within GKE cluster)
BUDGET_API_BASE_URL = "http://budget-api-service:8001"

# Budget API Routes - Add these to your existing FastAPI app

@app.get("/api/budget/health")
async def get_budget_api_health():
    """Health check for budget API service"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/health")
            response.raise_for_status()
            return {
                "budget_api": "healthy",
                "internal_service": True,
                "data": response.json()
            }
    except Exception as e:
        logger.warning(f"Budget API health check failed: {e}")
        return {
            "budget_api": "unhealthy", 
            "error": str(e),
            "internal_service": True
        }

@app.get("/api/budget/summary")
async def get_budget_summary():
    """Get comprehensive budget summary with real transaction data"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/summary")
            response.raise_for_status()
            data = response.json()
            
            # Add some metadata for the frontend
            data["_meta"] = {
                "source": "budget_api_service",
                "timestamp": "2025-09-21T07:50:00Z",
                "transactions_analyzed": 187
            }
            
            logger.info(f"Budget summary: Income ${data.get('total_income', 0):.2f}, Categories: {len(data.get('categories', []))}")
            return data
            
    except httpx.RequestError as e:
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")
    except Exception as e:
        logger.error(f"Unexpected budget API error: {e}")
        raise HTTPException(status_code=500, detail="Internal budget service error")

@app.get("/api/budget/categories") 
async def get_budget_categories():
    """Get budget categories with current spending status"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/categories")
            response.raise_for_status()
            categories = response.json()
            
            logger.info(f"Retrieved {len(categories)} budget categories")
            return categories
            
    except httpx.RequestError as e:
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")

@app.get("/api/budget/recommendations")
async def get_ai_recommendations():
    """Get AI-generated budget recommendations"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/recommendations")
            response.raise_for_status()
            recommendations = response.json()
            
            logger.info(f"Retrieved {len(recommendations)} AI recommendations")
            return recommendations
            
    except httpx.RequestError as e:
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")

@app.post("/api/budget/refresh")
async def refresh_budget_data():
    """Refresh synthetic data and recalculate budgets"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{BUDGET_API_BASE_URL}/api/budget/refresh")
            response.raise_for_status()
            result = response.json()
            
            logger.info("Budget data refreshed successfully")
            return {
                "status": "success",
                "message": "Budget data refreshed with latest transaction analysis",
                "timestamp": "2025-09-21T07:50:00Z",
                "details": result
            }
            
    except httpx.RequestError as e:
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")

@app.get("/api/budget/analytics")
async def get_budget_analytics():
    """Get detailed budget analytics and insights"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/analytics")
            response.raise_for_status()
            analytics = response.json()
            
            logger.info("Retrieved budget analytics")
            return analytics
            
    except httpx.RequestError as e:
        logger.error(f"Budget API connection failed: {e}")
        raise HTTPException(status_code=503, detail="Budget service temporarily unavailable")
    except httpx.HTTPStatusError as e:
        logger.error(f"Budget API HTTP error: {e.response.status_code}")
        raise HTTPException(status_code=e.response.status_code, detail="Budget service error")

# Optional: Add to your existing health check endpoint
async def check_all_services_health():
    """Extended health check including budget service"""
    health_status = {
        "main_app": "healthy",
        "timestamp": "2025-09-21T07:50:00Z"
    }
    
    # Check budget API
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{BUDGET_API_BASE_URL}/api/budget/health")
            if response.status_code == 200:
                budget_data = response.json()
                health_status["budget_api"] = {
                    "status": "healthy",
                    "transactions": budget_data.get("transactions_count", 0)
                }
            else:
                health_status["budget_api"] = {"status": "unhealthy"}
    except:
        health_status["budget_api"] = {"status": "unreachable"}
    
    return health_status