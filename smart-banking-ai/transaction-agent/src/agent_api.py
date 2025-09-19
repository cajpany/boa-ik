"""
Transaction Intelligence Agent API
FastAPI server exposing AI agent capabilities as REST endpoints
"""
import asyncio
import logging
import os
from typing import Dict, List, Optional, Any
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from transaction_agent import TransactionIntelligenceAgent, AnalysisResult


# Pydantic models for API requests/responses
class CategorizationRequest(BaseModel):
    username: str
    account_id: Optional[str] = None
    limit: int = Field(default=100, ge=1, le=1000)


class SpendingAnalysisRequest(BaseModel):
    username: str
    account_id: Optional[str] = None
    days_back: int = Field(default=30, ge=1, le=365)


class BudgetRequest(BaseModel):
    username: str
    account_id: Optional[str] = None


class FullAnalysisRequest(BaseModel):
    username: str
    account_id: Optional[str] = None


class PredictionsRequest(BaseModel):
    username: str
    account_id: Optional[str] = None
    months_ahead: int = Field(default=3, ge=1, le=12)


class CategorizationResponse(BaseModel):
    success: bool
    username: str
    total_transactions: int
    transactions: List[Dict[str, Any]]
    processing_time: float


class SpendingInsightResponse(BaseModel):
    success: bool
    username: str
    insights: List[Dict[str, Any]]
    processing_time: float


class BudgetResponse(BaseModel):
    success: bool
    username: str
    recommendations: List[Dict[str, Any]]
    processing_time: float


class FullAnalysisResponse(BaseModel):
    success: bool
    analysis: Dict[str, Any]
    processing_time: float


class PredictionsResponse(BaseModel):
    success: bool
    username: str
    predictions: Dict[str, Any]
    processing_time: float


class HealthResponse(BaseModel):
    status: str
    agent: str
    dependencies: Dict[str, bool]
    capabilities: List[str]
    timestamp: str


# Global agent instance
agent: Optional[TransactionIntelligenceAgent] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan"""
    global agent
    
    # Startup
    try:
        agent = TransactionIntelligenceAgent()
        logging.info("Transaction Intelligence Agent initialized successfully")
        yield
    except Exception as e:
        logging.error(f"Failed to initialize agent: {e}")
        raise
    finally:
        # Shutdown
        if agent:
            await agent.close()
            logging.info("Transaction Intelligence Agent closed")


# Create FastAPI app
app = FastAPI(
    title="Transaction Intelligence Agent API",
    description="AI-powered transaction categorization and financial insights",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    health_data = await agent.health_check()
    
    return HealthResponse(
        status=health_data['status'],
        agent=health_data['agent'],
        dependencies=health_data['dependencies'],
        capabilities=health_data['capabilities'],
        timestamp=datetime.now().isoformat()
    )


@app.post("/agent/categorize", response_model=CategorizationResponse)
async def categorize_transactions(request: CategorizationRequest):
    """Categorize user transactions using AI"""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    start_time = asyncio.get_event_loop().time()
    
    try:
        transactions = await agent.categorize_user_transactions(
            username=request.username,
            account_id=request.account_id,
            limit=request.limit
        )
        
        processing_time = asyncio.get_event_loop().time() - start_time
        
        return CategorizationResponse(
            success=True,
            username=request.username,
            total_transactions=len(transactions),
            transactions=transactions,
            processing_time=processing_time
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logging.error(f"Error in categorize_transactions: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/agent/analyze", response_model=SpendingInsightResponse)  
async def analyze_spending(request: SpendingAnalysisRequest):
    """Analyze spending patterns and generate insights"""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    start_time = asyncio.get_event_loop().time()
    
    try:
        insights = await agent.analyze_spending_patterns(
            username=request.username,
            account_id=request.account_id,
            days_back=request.days_back
        )
        
        processing_time = asyncio.get_event_loop().time() - start_time
        
        # Convert SpendingInsight objects to dictionaries
        insights_dict = []
        for insight in insights:
            insights_dict.append({
                'insight_type': insight.insight_type,
                'title': insight.title,
                'description': insight.description,
                'impact': insight.impact,
                'actionable': insight.actionable
            })
        
        return SpendingInsightResponse(
            success=True,
            username=request.username,
            insights=insights_dict,
            processing_time=processing_time
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logging.error(f"Error in analyze_spending: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/agent/budget", response_model=BudgetResponse)
async def get_budget_recommendations(request: BudgetRequest):
    """Generate budget recommendations"""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    start_time = asyncio.get_event_loop().time()
    
    try:
        recommendations = await agent.generate_budget_recommendations(
            username=request.username,
            account_id=request.account_id
        )
        
        processing_time = asyncio.get_event_loop().time() - start_time
        
        return BudgetResponse(
            success=True,
            username=request.username,
            recommendations=recommendations,
            processing_time=processing_time
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logging.error(f"Error in get_budget_recommendations: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/agent/full-analysis", response_model=FullAnalysisResponse)
async def perform_full_analysis(request: FullAnalysisRequest):
    """Perform comprehensive financial analysis"""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    start_time = asyncio.get_event_loop().time()
    
    try:
        result = await agent.perform_full_analysis(
            username=request.username,
            account_id=request.account_id
        )
        
        processing_time = asyncio.get_event_loop().time() - start_time
        
        # Convert AnalysisResult to dictionary
        analysis_dict = {
            'user_id': result.user_id,
            'username': result.username,
            'total_transactions': result.total_transactions,
            'categorized_transactions': result.categorized_transactions,
            'spending_insights': [
                {
                    'insight_type': insight.insight_type,
                    'title': insight.title,
                    'description': insight.description,
                    'impact': insight.impact,
                    'actionable': insight.actionable
                } for insight in result.spending_insights
            ],
            'budget_recommendations': result.budget_recommendations,
            'analysis_timestamp': result.analysis_timestamp
        }
        
        return FullAnalysisResponse(
            success=True,
            analysis=analysis_dict,
            processing_time=processing_time
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logging.error(f"Error in perform_full_analysis: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/agent/predict", response_model=PredictionsResponse)
async def generate_predictions(request: PredictionsRequest):
    """Generate AI-powered financial predictions and forecasts"""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    start_time = asyncio.get_event_loop().time()
    
    try:
        predictions = await agent.generate_financial_predictions(
            username=request.username,
            account_id=request.account_id,
            months_ahead=request.months_ahead
        )
        
        processing_time = asyncio.get_event_loop().time() - start_time
        
        return PredictionsResponse(
            success=predictions.get('success', False),
            username=request.username,
            predictions=predictions,
            processing_time=processing_time
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logging.error(f"Error in generate_predictions: {e}")
        raise HTTPException(status_code=500, detail=f"Predictions failed: {str(e)}")


@app.get("/agent/capabilities")
async def get_capabilities():
    """Get agent capabilities"""
    return {
        "capabilities": [
            "transaction_categorization",
            "spending_analysis", 
            "budget_recommendations",
            "financial_insights",
            "financial_predictions"
        ],
        "supported_categories": [
            "Food & Dining",
            "Groceries", 
            "Shopping & Retail",
            "Transportation & Gas",
            "Bills & Utilities",
            "Healthcare & Medical",
            "Entertainment & Recreation",
            "Travel & Lodging",
            "Education",
            "Professional Services",
            "Income & Salary",
            "Transfers & Payments",
            "ATM & Banking",
            "Other"
        ],
        "ai_model": "gemini-1.5-flash",
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "service": "Transaction Intelligence Agent",
        "description": "AI-powered transaction categorization and financial insights",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "categorize": "/agent/categorize",
            "analyze": "/agent/analyze", 
            "budget": "/agent/budget",
            "predict": "/agent/predict",
            "full_analysis": "/agent/full-analysis",
            "capabilities": "/agent/capabilities"
        },
        "documentation": "/docs"
    }


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Get configuration
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 8000))
    
    # Run the server
    uvicorn.run(
        "agent_api:app",
        host=host,
        port=port,
        reload=os.getenv('DEVELOPMENT_MODE', 'false').lower() == 'true',
        log_level="info"
    )