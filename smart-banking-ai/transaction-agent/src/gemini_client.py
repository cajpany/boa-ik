"""
Gemini AI Client for Transaction Intelligence
Handles all interactions with Google's Gemini AI models
"""
import os
import logging
from typing import Dict, List, Optional, Any
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
import json
import asyncio
from dataclasses import dataclass


@dataclass
class TransactionCategory:
    """Transaction category result from AI"""
    category: str
    confidence: float
    reasoning: Optional[str] = None


@dataclass
class SpendingInsight:
    """Spending insight from AI analysis"""
    insight_type: str
    title: str
    description: str
    impact: str  # "positive", "negative", "neutral"
    actionable: bool


class GeminiClient:
    """
    Google Gemini AI client for transaction intelligence
    Provides transaction categorization and financial insights
    """
    
    def __init__(self, config: Dict[str, Any], api_key: Optional[str] = None):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Initialize Gemini
        api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required")
        
        genai.configure(api_key=api_key)
        
        # Setup model configuration
        self.model_name = config.get('model_name', 'gemini-1.5-flash')
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 1000)
        
        # Initialize the model
        self.model = genai.GenerativeModel(
            model_name=self.model_name,
            generation_config=genai.types.GenerationConfig(
                temperature=self.temperature,
                max_output_tokens=self.max_tokens,
            ),
            safety_settings=self._get_safety_settings()
        )
        
        self.logger.info(f"Initialized Gemini client with model: {self.model_name}")
    
    def _get_safety_settings(self) -> Dict:
        """Get safety settings for Gemini model"""
        return {
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
        }
    
    async def categorize_transaction(
        self, 
        transaction_data: Dict[str, Any], 
        available_categories: List[str]
    ) -> TransactionCategory:
        """
        Categorize a single transaction using Gemini AI
        
        Args:
            transaction_data: Transaction details (description, amount, etc.)
            available_categories: List of available categories to choose from
            
        Returns:
            TransactionCategory with category, confidence, and reasoning
        """
        try:
            prompt = self._create_categorization_prompt(transaction_data, available_categories)
            
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, 
                lambda: self.model.generate_content(prompt)
            )
            
            return self._parse_categorization_response(response.text, available_categories)
            
        except Exception as e:
            self.logger.error(f"Error categorizing transaction: {e}")
            return TransactionCategory(
                category="Other",
                confidence=0.0,
                reasoning=f"Error occurred: {str(e)}"
            )
    
    def _create_categorization_prompt(
        self, 
        transaction: Dict[str, Any], 
        categories: List[str]
    ) -> str:
        """Create prompt for transaction categorization"""
        return f"""You are a financial AI assistant that categorizes bank transactions.

TRANSACTION DETAILS:
- Description: {transaction.get('description', 'N/A')}
- Amount: ${transaction.get('amount', 0)}
- Date: {transaction.get('timestamp', 'N/A')}
- From Account: {transaction.get('from_account', 'N/A')}
- To Account: {transaction.get('to_account', 'N/A')}

AVAILABLE CATEGORIES:
{', '.join(categories)}

TASK:
Analyze the transaction and categorize it into ONE of the available categories.

RESPONSE FORMAT (JSON):
{{
    "category": "exact category name from the list",
    "confidence": 0.95,
    "reasoning": "brief explanation of why this category was chosen"
}}

GUIDELINES:
- Choose the MOST SPECIFIC and ACCURATE category
- Confidence should be 0.0 to 1.0
- Consider merchant names, amounts, and typical spending patterns
- If uncertain, use "Other" with lower confidence
- Be consistent with similar transactions

Respond with ONLY the JSON object:
"""
    
    async def analyze_spending_patterns(
        self, 
        transactions: List[Dict[str, Any]], 
        user_profile: Optional[Dict[str, Any]] = None
    ) -> List[SpendingInsight]:
        """
        Analyze spending patterns and provide insights
        
        Args:
            transactions: List of categorized transactions
            user_profile: Optional user profile information
            
        Returns:
            List of SpendingInsight objects
        """
        try:
            prompt = self._create_analysis_prompt(transactions, user_profile)
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, 
                lambda: self.model.generate_content(prompt)
            )
            
            return self._parse_insights_response(response.text)
            
        except Exception as e:
            self.logger.error(f"Error analyzing spending patterns: {e}")
            return [SpendingInsight(
                insight_type="error",
                title="Analysis Error",
                description=f"Could not analyze spending patterns: {str(e)}",
                impact="neutral",
                actionable=False
            )]
    
    def _create_analysis_prompt(
        self, 
        transactions: List[Dict[str, Any]], 
        user_profile: Optional[Dict[str, Any]]
    ) -> str:
        """Create prompt for spending pattern analysis"""
        
        # Summarize transaction data
        total_amount = sum(tx.get('amount', 0) for tx in transactions if tx.get('amount', 0) > 0)
        transaction_count = len(transactions)
        
        # Group by category
        category_totals = {}
        for tx in transactions:
            category = tx.get('category', 'Other')
            amount = tx.get('amount', 0)
            if amount > 0:  # Only count outgoing transactions
                category_totals[category] = category_totals.get(category, 0) + amount
        
        return f"""You are a personal financial advisor AI analyzing spending patterns.

SPENDING SUMMARY:
- Total Transactions: {transaction_count}
- Total Amount: ${total_amount:.2f}
- Time Period: Last 30 days

SPENDING BY CATEGORY:
{chr(10).join([f"- {cat}: ${amount:.2f}" for cat, amount in category_totals.items()])}

USER PROFILE:
{user_profile if user_profile else "No additional user information available"}

TASK:
Provide 3-5 actionable financial insights based on the spending data.

RESPONSE FORMAT (JSON Array):
[
    {{
        "insight_type": "spending_trend|budget_opportunity|unusual_activity|savings_tip",
        "title": "Brief insight title",
        "description": "Detailed explanation of the insight",
        "impact": "positive|negative|neutral",
        "actionable": true
    }}
]

GUIDELINES:
- Focus on practical, actionable insights
- Identify spending trends and patterns
- Suggest realistic budget optimizations
- Highlight any unusual spending
- Be encouraging and supportive
- Keep insights specific and relevant

Respond with ONLY the JSON array:
"""
    
    async def generate_budget_recommendations(
        self, 
        spending_analysis: Dict[str, Any],
        user_goals: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate personalized budget recommendations
        
        Args:
            spending_analysis: Analysis of user's spending patterns
            user_goals: Optional user financial goals
            
        Returns:
            List of budget recommendation dictionaries
        """
        try:
            prompt = self._create_budget_prompt(spending_analysis, user_goals)
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.model.generate_content(prompt)
            )
            
            return self._parse_budget_response(response.text)
            
        except Exception as e:
            self.logger.error(f"Error generating budget recommendations: {e}")
            return [{
                "category": "error",
                "current_spending": 0,
                "recommended_budget": 0,
                "reasoning": f"Could not generate recommendations: {str(e)}"
            }]
    
    def _create_budget_prompt(
        self, 
        spending_analysis: Dict[str, Any], 
        user_goals: Optional[Dict[str, Any]]
    ) -> str:
        """Create prompt for budget recommendations"""
        return f"""You are a financial planning AI creating personalized budget recommendations.

CURRENT SPENDING ANALYSIS:
{json.dumps(spending_analysis, indent=2)}

USER GOALS:
{json.dumps(user_goals, indent=2) if user_goals else "No specific goals provided"}

TASK:
Create a realistic monthly budget plan with specific recommendations for each spending category.

RESPONSE FORMAT (JSON Array):
[
    {{
        "category": "category name",
        "current_spending": 450.00,
        "recommended_budget": 400.00,
        "change_amount": -50.00,
        "change_percentage": -11.1,
        "reasoning": "explanation for the recommendation",
        "tips": ["specific tip 1", "specific tip 2"]
    }}
]

GUIDELINES:
- Be realistic with budget cuts (max 20% reduction per category)
- Prioritize necessities (food, housing, utilities)
- Suggest specific, actionable tips
- Consider user's lifestyle and goals
- Include savings recommendations
- Balance frugality with quality of life

Respond with ONLY the JSON array:
"""
    
    def _parse_categorization_response(
        self, 
        response_text: str, 
        available_categories: List[str]
    ) -> TransactionCategory:
        """Parse Gemini's categorization response"""
        try:
            # Clean up response text
            response_text = response_text.strip()
            if response_text.startswith('```json'):
                response_text = response_text.replace('```json', '').replace('```', '').strip()
            
            data = json.loads(response_text)
            
            category = data.get('category', 'Other')
            confidence = float(data.get('confidence', 0.0))
            reasoning = data.get('reasoning', '')
            
            # Validate category is in available list
            if category not in available_categories:
                category = 'Other'
                confidence = max(0.0, confidence - 0.2)  # Reduce confidence
            
            return TransactionCategory(
                category=category,
                confidence=confidence,
                reasoning=reasoning
            )
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self.logger.error(f"Error parsing categorization response: {e}")
            return TransactionCategory(
                category="Other",
                confidence=0.1,
                reasoning=f"Could not parse AI response: {str(e)}"
            )
    
    def _parse_insights_response(self, response_text: str) -> List[SpendingInsight]:
        """Parse Gemini's spending insights response"""
        try:
            # Clean up response text
            response_text = response_text.strip()
            if response_text.startswith('```json'):
                response_text = response_text.replace('```json', '').replace('```', '').strip()
            
            data = json.loads(response_text)
            
            insights = []
            for item in data:
                insights.append(SpendingInsight(
                    insight_type=item.get('insight_type', 'general'),
                    title=item.get('title', 'Insight'),
                    description=item.get('description', ''),
                    impact=item.get('impact', 'neutral'),
                    actionable=item.get('actionable', True)
                ))
            
            return insights
            
        except (json.JSONDecodeError, KeyError) as e:
            self.logger.error(f"Error parsing insights response: {e}")
            return [SpendingInsight(
                insight_type="error",
                title="Analysis Error",
                description="Could not parse spending insights from AI",
                impact="neutral",
                actionable=False
            )]
    
    def _parse_budget_response(self, response_text: str) -> List[Dict[str, Any]]:
        """Parse Gemini's budget recommendations response"""
        try:
            # Clean up response text
            response_text = response_text.strip()
            if response_text.startswith('```json'):
                response_text = response_text.replace('```json', '').replace('```', '').strip()
            
            data = json.loads(response_text)
            return data if isinstance(data, list) else []
            
        except (json.JSONDecodeError, KeyError) as e:
            self.logger.error(f"Error parsing budget response: {e}")
            return []
    
    async def generate_financial_predictions(
        self, 
        spending_analysis: Dict[str, Any],
        user_profile: Optional[Dict[str, Any]] = None,
        months_ahead: int = 3
    ) -> Dict[str, Any]:
        """
        Generate AI-powered financial predictions and forecasts
        
        Args:
            spending_analysis: Historical spending data and patterns
            user_profile: Optional user profile information
            months_ahead: Number of months to forecast
            
        Returns:
            Dictionary containing predictions, forecasts, and insights
        """
        try:
            prompt = self._create_predictions_prompt(spending_analysis, user_profile, months_ahead)
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.model.generate_content(prompt)
            )
            
            return self._parse_predictions_response(response.text)
            
        except Exception as e:
            self.logger.error(f"Error generating financial predictions: {e}")
            return {
                "success": False,
                "error": f"Could not generate predictions: {str(e)}",
                "monthly_forecasts": [],
                "category_forecasts": {},
                "budget_optimizations": [],
                "ai_insights": []
            }
    
    def _create_predictions_prompt(
        self, 
        spending_analysis: Dict[str, Any], 
        user_profile: Optional[Dict[str, Any]],
        months_ahead: int
    ) -> str:
        """Create prompt for financial predictions"""
        return f"""You are an AI financial forecasting expert creating predictive analytics for personal finance.

HISTORICAL SPENDING DATA:
{json.dumps(spending_analysis, indent=2)}

USER PROFILE:
{json.dumps(user_profile, indent=2) if user_profile else "No additional user information available"}

TASK:
Generate comprehensive financial predictions for the next {months_ahead} months, including:
1. Monthly spending forecasts
2. Category-based predictions
3. Budget optimization recommendations
4. AI-generated insights and alerts

RESPONSE FORMAT (JSON):
{{
    "success": true,
    "monthly_forecasts": [
        {{
            "month": "2024-01",
            "predicted_total": 2850.00,
            "confidence": 0.85,
            "trend": "stable|increasing|decreasing",
            "key_drivers": ["factor1", "factor2"]
        }}
    ],
    "category_forecasts": {{
        "Food & Dining": {{
            "next_month": 450.00,
            "three_month_avg": 425.00,
            "trend": "stable",
            "seasonality_factor": 1.05
        }}
    }},
    "budget_optimizations": [
        {{
            "category": "Entertainment",
            "current_spending": 300.00,
            "optimized_budget": 250.00,
            "potential_savings": 50.00,
            "difficulty": "easy|medium|hard",
            "impact": "high|medium|low",
            "recommendations": ["specific action 1", "specific action 2"]
        }}
    ],
    "ai_insights": [
        {{
            "type": "prediction|warning|opportunity|trend",
            "title": "Insight Title",
            "description": "Detailed insight description",
            "confidence": 0.90,
            "urgency": "high|medium|low",
            "actionable": true,
            "icon": "📊"
        }}
    ],
    "risk_factors": [
        {{
            "factor": "Seasonal spending increase",
            "probability": 0.75,
            "impact": "medium",
            "mitigation": "Set aside extra budget for holidays"
        }}
    ],
    "financial_health_score": {{
        "current_score": 75,
        "predicted_score": 78,
        "factors": {{
            "spending_control": 80,
            "budget_adherence": 70,
            "savings_rate": 75
        }}
    }}
}}

GUIDELINES:
- Base predictions on historical patterns and trends
- Consider seasonal variations and typical spending cycles
- Be realistic with forecasts (confidence 0.6-0.95)
- Provide actionable insights and specific recommendations
- Include both positive opportunities and potential risks
- Use appropriate emojis for visual appeal
- Consider economic factors and personal finance best practices

Respond with ONLY the JSON object:
"""
    
    def _parse_predictions_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini's financial predictions response"""
        try:
            # Clean up response text
            response_text = response_text.strip()
            if response_text.startswith('```json'):
                response_text = response_text.replace('```json', '').replace('```', '').strip()
            
            data = json.loads(response_text)
            
            # Ensure required fields exist
            if not isinstance(data, dict):
                raise ValueError("Response is not a dictionary")
            
            # Set defaults for missing fields
            data.setdefault('success', True)
            data.setdefault('monthly_forecasts', [])
            data.setdefault('category_forecasts', {})
            data.setdefault('budget_optimizations', [])
            data.setdefault('ai_insights', [])
            data.setdefault('risk_factors', [])
            data.setdefault('financial_health_score', {'current_score': 75, 'predicted_score': 75})
            
            return data
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self.logger.error(f"Error parsing predictions response: {e}")
            return {
                "success": False,
                "error": f"Could not parse AI response: {str(e)}",
                "monthly_forecasts": [],
                "category_forecasts": {},
                "budget_optimizations": [],
                "ai_insights": []
            }
