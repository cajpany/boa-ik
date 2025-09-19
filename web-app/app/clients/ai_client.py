"""
AI Client Integration
Google Gemini client for financial analysis and transaction intelligence
"""
import asyncio
import json
import logging
import time
import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime

import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

from app.config import settings
from app.schemas.ai_schemas import (
    SpendingAnalysisResponse,
    TransactionCategorizationResponse,
    TrendAnalysisResponse,
    RecommendationsResponse,
    AIHealthResponse,
    AIErrorResponse
)
from app.schemas.mcp_schemas import TransactionAnalysisResponse
from app.ai.prompts import BankingPrompts, PromptBuilder

logger = logging.getLogger(__name__)

class AIClientError(Exception):
    """AI Client specific errors"""
    pass

class AIQuotaExceededError(AIClientError):
    """AI API quota exceeded"""
    pass

class AIClient:
    """
    Google Gemini AI client for banking analysis
    """
    
    def __init__(self):
        self.settings = settings
        self.model_name = settings.AI_MODEL_NAME
        self._model = None
        self._last_request_time = 0
        self._request_count = 0
        self._error_count = 0
        
        # Configure Gemini
        if self.settings.GEMINI_API_KEY:
            genai.configure(api_key=self.settings.GEMINI_API_KEY)
        else:
            logger.warning("Gemini API key not configured - AI features will be disabled")
    
    def _get_model(self):
        """Get or create Gemini model instance"""
        if not self._model and self.settings.GEMINI_API_KEY:
            generation_config = {
                "temperature": self.settings.AI_TEMPERATURE,
                "top_p": 0.95,
                "top_k": 64,
                "max_output_tokens": self.settings.AI_MAX_TOKENS,
                "response_mime_type": "application/json",
            }
            
            safety_settings = {
                HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            }
            
            self._model = genai.GenerativeModel(
                model_name=self.model_name,
                generation_config=generation_config,
                safety_settings=safety_settings,
            )
        
        return self._model
    
    async def _make_ai_request(self, prompt: str, request_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Make request to Gemini AI with rate limiting and error handling
        """
        if not self.settings.GEMINI_API_KEY:
            raise AIClientError("Gemini API key not configured")
        
        model = self._get_model()
        if not model:
            raise AIClientError("Failed to initialize Gemini model")
        
        # Rate limiting - basic implementation
        current_time = time.time()
        if current_time - self._last_request_time < 1.0:  # 1 second between requests
            await asyncio.sleep(1.0 - (current_time - self._last_request_time))
        
        request_id = request_id or str(uuid.uuid4())
        start_time = time.time()
        
        try:
            logger.info(f"Making AI request {request_id[:8]}")
            
            # Generate response
            response = await asyncio.to_thread(
                model.generate_content,
                prompt
            )
            
            if not response or not response.text:
                raise AIClientError("Empty response from Gemini")
            
            # Parse JSON response
            try:
                result = json.loads(response.text)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse AI response as JSON: {e}")
                logger.error(f"Raw response: {response.text[:500]}")
                raise AIClientError("Invalid JSON response from AI")
            
            processing_time = int((time.time() - start_time) * 1000)
            logger.info(f"AI request {request_id[:8]} completed in {processing_time}ms")
            
            self._request_count += 1
            self._last_request_time = time.time()
            
            return {
                "result": result,
                "request_id": request_id,
                "processing_time_ms": processing_time,
                "model_used": self.model_name
            }
            
        except Exception as e:
            self._error_count += 1
            processing_time = int((time.time() - start_time) * 1000)
            
            logger.error(f"AI request {request_id[:8]} failed after {processing_time}ms: {str(e)}")
            
            if "quota" in str(e).lower() or "rate" in str(e).lower():
                raise AIQuotaExceededError(f"AI quota exceeded: {str(e)}")
            
            raise AIClientError(f"AI request failed: {str(e)}")
    
    # Health and Status
    
    async def health_check(self) -> bool:
        """
        Check AI service health
        """
        try:
            test_prompt = "Respond with JSON: {\"status\": \"healthy\"}"
            response = await self._make_ai_request(test_prompt)
            return response.get("result", {}).get("status") == "healthy"
        except Exception:
            return False
    
    async def get_health_status(self) -> AIHealthResponse:
        """
        Get detailed AI service health status
        """
        start_time = time.time()
        
        try:
            is_healthy = await self.health_check()
            response_time = int((time.time() - start_time) * 1000)
            
            status = "healthy" if is_healthy else "unhealthy"
            error_rate = self._error_count / max(self._request_count, 1) if self._request_count > 0 else 0
            
            return AIHealthResponse(
                status=status,
                model_available=is_healthy,
                response_time_ms=response_time,
                error_rate=error_rate,
                last_successful_analysis=datetime.now() if is_healthy else None
            )
            
        except Exception as e:
            return AIHealthResponse(
                status="unhealthy",
                model_available=False,
                error_rate=1.0,
                response_time_ms=int((time.time() - start_time) * 1000)
            )
    
    # Transaction Analysis Methods
    
    async def categorize_transactions(
        self, 
        transactions: List[Dict[str, Any]], 
        user_context: Optional[Dict] = None
    ) -> TransactionCategorizationResponse:
        """
        Categorize transactions using AI
        """
        start_time = time.time()
        request_id = str(uuid.uuid4())
        
        try:
            # Generate prompt
            prompt = BankingPrompts.transaction_categorization_prompt(transactions)
            if user_context:
                prompt = PromptBuilder.add_user_context(prompt, user_context)
            
            # Make AI request
            response = await self._make_ai_request(prompt, request_id)
            result = response["result"]
            
            # Validate and count results
            categorized = result if isinstance(result, list) else []
            successful_count = len(categorized)
            failed_count = len(transactions) - successful_count
            
            # Count by confidence level
            confidence_summary = {"high": 0, "medium": 0, "low": 0}
            for item in categorized:
                confidence = item.get("confidence", "low")
                if confidence in confidence_summary:
                    confidence_summary[confidence] += 1
            
            return TransactionCategorizationResponse(
                request_id=request_id,
                processed_count=len(transactions),
                successful_count=successful_count,
                failed_count=failed_count,
                categorized_transactions=categorized,
                processing_time_ms=response["processing_time_ms"],
                confidence_summary=confidence_summary
            )
            
        except Exception as e:
            logger.error(f"Transaction categorization failed: {str(e)}")
            return TransactionCategorizationResponse(
                request_id=request_id,
                processed_count=len(transactions),
                successful_count=0,
                failed_count=len(transactions),
                categorized_transactions=[],
                processing_time_ms=int((time.time() - start_time) * 1000),
                confidence_summary={"high": 0, "medium": 0, "low": 0}
            )
    
    async def analyze_spending_patterns(
        self, 
        transaction_data: TransactionAnalysisResponse,
        user_context: Optional[Dict] = None
    ) -> SpendingAnalysisResponse:
        """
        Analyze spending patterns and generate insights
        """
        try:
            # Convert MCP data to format for AI
            analysis_data = {
                "username": transaction_data.username,
                "analysis_period_days": transaction_data.analysis_period_days,
                "total_amount": transaction_data.total_amount,
                "total_transactions": transaction_data.total_transactions,
                "categories": transaction_data.categories,
                "merchants": transaction_data.merchants
            }
            
            # Generate prompt
            prompt = BankingPrompts.spending_analysis_prompt(analysis_data, user_context)
            prompt = PromptBuilder.add_seasonal_context(prompt, datetime.now())
            
            # Make AI request
            response = await self._make_ai_request(prompt)
            result = response["result"]
            
            # Parse into SpendingAnalysisResponse
            return SpendingAnalysisResponse(
                username=transaction_data.username,
                analysis_period_days=transaction_data.analysis_period_days,
                total_spending=transaction_data.total_amount,
                total_transactions=transaction_data.total_transactions,
                spending_patterns=[
                    {
                        "category": p.get("category", "Unknown"),
                        "total_amount": p.get("total_amount", 0),
                        "transaction_count": p.get("transaction_count", 0),
                        "average_amount": p.get("average_amount", 0),
                        "percentage_of_total": p.get("percentage_of_total", 0),
                        "trend": p.get("trend", "stable"),
                        "trend_percentage": p.get("trend_percentage")
                    } for p in result.get("spending_patterns", [])
                ],
                key_insights=result.get("key_insights", []),
                budget_recommendations=result.get("budget_recommendations", []),
                risk_assessment=result.get("risk_assessment"),
                confidence_score=result.get("confidence_score", 0.0),
                analysis_timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Spending analysis failed: {str(e)}")
            # Return minimal response
            return SpendingAnalysisResponse(
                username=transaction_data.username,
                analysis_period_days=transaction_data.analysis_period_days,
                total_spending=transaction_data.total_amount,
                total_transactions=transaction_data.total_transactions,
                confidence_score=0.0
            )
    
    async def generate_trend_analysis(
        self,
        current_data: TransactionAnalysisResponse,
        historical_data: Optional[TransactionAnalysisResponse] = None
    ) -> TrendAnalysisResponse:
        """
        Generate trend analysis and forecasting
        """
        try:
            # Convert to AI format
            current_analysis_data = {
                "username": current_data.username,
                "analysis_period_days": current_data.analysis_period_days,
                "total_amount": current_data.total_amount,
                "total_transactions": current_data.total_transactions,
                "categories": current_data.categories
            }
            
            historical_analysis_data = None
            if historical_data:
                historical_analysis_data = {
                    "username": historical_data.username,
                    "analysis_period_days": historical_data.analysis_period_days,
                    "total_amount": historical_data.total_amount,
                    "total_transactions": historical_data.total_transactions,
                    "categories": historical_data.categories
                }
            
            # Generate prompt
            prompt = BankingPrompts.trend_analysis_prompt(current_analysis_data, historical_analysis_data)
            
            # Make AI request
            response = await self._make_ai_request(prompt)
            result = response["result"]
            
            return TrendAnalysisResponse(
                username=current_data.username,
                analysis_period_days=current_data.analysis_period_days,
                comparison_period_days=historical_data.analysis_period_days if historical_data else 30,
                spending_trend=result.get("spending_trend", "stable"),
                spending_change_percentage=result.get("spending_change_percentage", 0.0),
                spending_velocity=result.get("spending_velocity", "steady"),
                category_trends=result.get("category_trends", []),
                emerging_categories=result.get("emerging_categories", []),
                declining_categories=result.get("declining_categories", []),
                spending_days_analysis=result.get("spending_days_analysis", {}),
                seasonal_patterns=result.get("seasonal_patterns", []),
                predicted_monthly_spending=result.get("predicted_monthly_spending", 0),
                spending_forecast_confidence=result.get("spending_forecast_confidence", 0.0),
                analysis_timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Trend analysis failed: {str(e)}")
            return TrendAnalysisResponse(
                username=current_data.username,
                analysis_period_days=current_data.analysis_period_days,
                spending_trend="stable",
                spending_change_percentage=0.0,
                spending_velocity="steady"
            )
    
    async def generate_recommendations(
        self,
        user_data: Dict[str, Any],
        spending_analysis: Optional[SpendingAnalysisResponse] = None
    ) -> RecommendationsResponse:
        """
        Generate personalized financial recommendations
        """
        try:
            # Prepare spending analysis data for AI
            spending_data = None
            if spending_analysis:
                spending_data = {
                    "top_categories": [p.category for p in spending_analysis.spending_patterns[:5]],
                    "key_insights": [insight.title for insight in spending_analysis.key_insights],
                    "risk_assessment": {
                        "risk_level": spending_analysis.risk_assessment.risk_level if spending_analysis.risk_assessment else "low"
                    }
                }
            
            # Generate prompt
            prompt = BankingPrompts.personalized_recommendations_prompt(user_data, spending_data)
            
            # Make AI request
            response = await self._make_ai_request(prompt)
            result = response["result"]
            
            return RecommendationsResponse(
                username=user_data.get("username", "User"),
                recommendations=[
                    {
                        "recommendation_id": rec.get("recommendation_id", str(uuid.uuid4())),
                        "title": rec.get("title", ""),
                        "description": rec.get("description", ""),
                        "category": rec.get("category", "General"),
                        "priority": rec.get("priority", "medium"),
                        "estimated_savings": rec.get("estimated_savings"),
                        "time_to_implement": rec.get("time_to_implement", "short-term"),
                        "difficulty": rec.get("difficulty", "moderate"),
                        "supporting_data": rec.get("supporting_data", {}),
                        "is_actionable": rec.get("is_actionable", True)
                    } for rec in result.get("recommendations", [])
                ],
                total_potential_savings=result.get("total_potential_savings", 0),
                recommendation_categories=result.get("recommendation_categories", []),
                personalization_score=result.get("personalization_score", 0.0),
                analysis_timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Recommendations generation failed: {str(e)}")
            return RecommendationsResponse(
                username=user_data.get("username", "User"),
                personalization_score=0.0
            )
    
    # Convenience Methods for Common Use Cases
    
    async def generate_spending_summary(self, username: str, days_back: int = 7) -> str:
        """
        Generate a brief spending summary for dashboard display
        """
        try:
            user_data = {
                "username": username,
                "analysis_period_days": days_back,
                "request_type": "summary"
            }
            
            prompt = BankingPrompts.format_financial_summary_prompt(user_data)
            response = await self._make_ai_request(prompt)
            
            # Return text response for summary
            result = response.get("result", {})
            return result.get("summary", "Financial summary unavailable")
            
        except Exception as e:
            logger.error(f"Spending summary generation failed: {str(e)}")
            return "Unable to generate financial summary at this time."
    
    async def generate_insights(
        self, 
        transaction_data: TransactionAnalysisResponse, 
        analysis_type: str
    ) -> Dict[str, Any]:
        """
        Generate specific type of insights based on analysis_type
        """
        try:
            if analysis_type == "spending":
                result = await self.analyze_spending_patterns(transaction_data)
                return {
                    "type": "spending_analysis",
                    "insights": [insight.dict() for insight in result.key_insights],
                    "patterns": [pattern.dict() for pattern in result.spending_patterns],
                    "confidence": result.confidence_score
                }
            
            elif analysis_type == "trends":
                result = await self.generate_trend_analysis(transaction_data)
                return {
                    "type": "trend_analysis",
                    "spending_trend": result.spending_trend,
                    "change_percentage": result.spending_change_percentage,
                    "category_trends": result.category_trends,
                    "forecast": {
                        "predicted_monthly": float(result.predicted_monthly_spending),
                        "confidence": result.spending_forecast_confidence
                    }
                }
            
            elif analysis_type == "recommendations":
                user_data = {
                    "username": transaction_data.username,
                    "total_spending": transaction_data.total_amount,
                    "analysis_period_days": transaction_data.analysis_period_days
                }
                result = await self.generate_recommendations(user_data)
                return {
                    "type": "recommendations",
                    "recommendations": [rec.dict() for rec in result.recommendations],
                    "total_savings": float(result.total_potential_savings),
                    "personalization": result.personalization_score
                }
            
            else:
                return {"error": f"Unknown analysis type: {analysis_type}"}
                
        except Exception as e:
            logger.error(f"Insight generation failed for {analysis_type}: {str(e)}")
            return {"error": str(e), "type": analysis_type}

# Global client instance management
_ai_client: Optional[AIClient] = None

async def get_ai_client() -> AIClient:
    """
    Get or create AI client instance
    """
    global _ai_client
    if _ai_client is None:
        _ai_client = AIClient()
    return _ai_client

async def close_ai_client():
    """
    Close AI client (cleanup if needed)
    """
    global _ai_client
    if _ai_client is not None:
        # No specific cleanup needed for Gemini client
        _ai_client = None