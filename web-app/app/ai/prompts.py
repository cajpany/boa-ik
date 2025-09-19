"""
AI Prompts for Banking Analysis
Optimized prompts for financial transaction analysis and insights
"""
from typing import Dict, List, Any, Optional
from datetime import datetime
from decimal import Decimal

class BankingPrompts:
    """
    Banking-specific AI prompts for Google Gemini
    """
    
    # Base context for all banking prompts
    BASE_CONTEXT = """
    You are an expert financial analyst AI assistant working with Bank of Anthos transaction data.
    Your role is to provide accurate, helpful, and actionable financial insights to banking customers.
    
    Key principles:
    - Be accurate and conservative with financial advice
    - Focus on actionable insights
    - Respect user privacy and data sensitivity
    - Provide explanations for your analysis
    - Use clear, professional language
    - Include confidence levels for predictions
    """
    
    @staticmethod
    def transaction_categorization_prompt(transactions: List[Dict[str, Any]]) -> str:
        """
        Generate prompt for categorizing transactions
        """
        transaction_details = []
        for txn in transactions[:20]:  # Limit for prompt size
            details = f"- ID: {txn.get('transaction_id', 'Unknown')}"
            details += f", Amount: ${txn.get('amount', 0)}"
            details += f", Description: '{txn.get('description', '')}'"
            details += f", Merchant: '{txn.get('merchant', 'Unknown')}'"
            details += f", Date: {txn.get('date', 'Unknown')}"
            transaction_details.append(details)
        
        prompt = f"""
        {BankingPrompts.BASE_CONTEXT}
        
        TASK: Categorize the following banking transactions into appropriate spending categories.
        
        AVAILABLE CATEGORIES:
        - Groceries & Food
        - Transportation & Gas
        - Shopping & Retail
        - Entertainment & Dining
        - Bills & Utilities
        - Healthcare & Medical
        - Travel & Accommodation
        - Education & Learning
        - Financial Services
        - Home & Garden
        - Personal Care
        - Gifts & Donations
        - Business & Professional
        - Other
        
        TRANSACTIONS TO CATEGORIZE:
        {chr(10).join(transaction_details)}
        
        RESPONSE FORMAT: Return a JSON object for each transaction with:
        {{
            "transaction_id": "transaction_id",
            "category": "category_name",
            "subcategory": "optional_subcategory",
            "confidence": "high|medium|low",
            "reasoning": "brief explanation",
            "tags": ["tag1", "tag2"]
        }}
        
        Consider merchant names, descriptions, amounts, and patterns when categorizing.
        Be conservative with confidence levels - use "high" only when very certain.
        """
        return prompt
    
    @staticmethod
    def spending_analysis_prompt(transaction_data: Dict[str, Any], user_context: Optional[Dict] = None) -> str:
        """
        Generate prompt for comprehensive spending analysis
        """
        username = transaction_data.get('username', 'User')
        period_days = transaction_data.get('analysis_period_days', 30)
        total_amount = transaction_data.get('total_amount', 0)
        transaction_count = transaction_data.get('total_transactions', 0)
        
        # Prepare category breakdown
        categories = transaction_data.get('categories', {})
        category_info = []
        for category, count in categories.items():
            category_info.append(f"- {category}: {count} transactions")
        
        # Prepare merchant breakdown
        merchants = transaction_data.get('merchants', {})
        merchant_info = []
        for merchant, count in list(merchants.items())[:10]:  # Top 10
            merchant_info.append(f"- {merchant}: {count} transactions")
        
        prompt = f"""
        {BankingPrompts.BASE_CONTEXT}
        
        TASK: Analyze spending patterns and provide financial insights for a banking customer.
        
        USER SPENDING DATA ({period_days} days):
        - Username: {username}
        - Total Spending: ${total_amount}
        - Total Transactions: {transaction_count}
        - Average Transaction: ${float(total_amount) / max(transaction_count, 1):.2f}
        
        SPENDING BY CATEGORY:
        {chr(10).join(category_info) if category_info else 'No category data available'}
        
        TOP MERCHANTS:
        {chr(10).join(merchant_info) if merchant_info else 'No merchant data available'}
        
        ANALYSIS REQUIRED:
        1. Spending Pattern Analysis
        2. Key Financial Insights (3-5 insights)
        3. Budget Recommendations by Category
        4. Risk Assessment
        5. Actionable Money-Saving Tips
        
        RESPONSE FORMAT: Provide a structured JSON response with:
        {{
            "spending_patterns": [
                {{
                    "category": "category_name",
                    "total_amount": decimal,
                    "transaction_count": integer,
                    "average_amount": decimal,
                    "percentage_of_total": float,
                    "trend": "increasing|decreasing|stable",
                    "trend_percentage": float_or_null
                }}
            ],
            "key_insights": [
                {{
                    "title": "insight_title",
                    "description": "detailed_explanation",
                    "impact": "positive|negative|neutral",
                    "importance": "high|medium|low",
                    "action_items": ["action1", "action2"],
                    "confidence": "high|medium|low"
                }}
            ],
            "budget_recommendations": [
                {{
                    "category": "category_name",
                    "recommended_amount": decimal,
                    "current_spending": decimal,
                    "variance": decimal,
                    "priority": "high|medium|low",
                    "reasoning": "explanation",
                    "tips": ["tip1", "tip2"]
                }}
            ],
            "risk_assessment": {{
                "risk_level": "low|medium|high",
                "risk_score": float_0_to_100,
                "risk_factors": ["factor1", "factor2"],
                "recommendations": ["recommendation1", "recommendation2"]
            }},
            "confidence_score": float_0_to_1
        }}
        
        Focus on practical, actionable insights. Be specific about amounts and percentages.
        """
        return prompt
    
    @staticmethod
    def trend_analysis_prompt(
        current_data: Dict[str, Any], 
        historical_data: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate prompt for trend analysis
        """
        username = current_data.get('username', 'User')
        current_period = current_data.get('analysis_period_days', 30)
        
        prompt = f"""
        {BankingPrompts.BASE_CONTEXT}
        
        TASK: Analyze spending trends and patterns for financial forecasting.
        
        CURRENT PERIOD DATA ({current_period} days):
        - Username: {username}
        - Total Spending: ${current_data.get('total_amount', 0)}
        - Total Transactions: {current_data.get('total_transactions', 0)}
        - Categories: {list(current_data.get('categories', {}).keys())}
        
        """
        
        if historical_data:
            prompt += f"""
        COMPARISON PERIOD DATA:
        - Total Spending: ${historical_data.get('total_amount', 0)}
        - Total Transactions: {historical_data.get('total_transactions', 0)}
        - Categories: {list(historical_data.get('categories', {}).keys())}
        """
        
        prompt += """
        ANALYSIS REQUIRED:
        1. Overall spending trend (increasing/decreasing/stable)
        2. Category-level trend analysis
        3. Spending velocity and acceleration
        4. Behavioral pattern identification
        5. Monthly spending forecast
        
        RESPONSE FORMAT: JSON with:
        {
            "spending_trend": "increasing|decreasing|stable",
            "spending_change_percentage": float,
            "spending_velocity": "accelerating|decelerating|steady",
            "category_trends": [
                {
                    "category": "category_name",
                    "trend": "increasing|decreasing|stable",
                    "change_percentage": float,
                    "significance": "high|medium|low"
                }
            ],
            "emerging_categories": ["category1", "category2"],
            "declining_categories": ["category1", "category2"],
            "spending_days_analysis": {
                "most_active_day": "day_name",
                "least_active_day": "day_name",
                "weekend_vs_weekday_ratio": float
            },
            "predicted_monthly_spending": decimal,
            "spending_forecast_confidence": float_0_to_1
        }
        
        Provide conservative forecasts with realistic confidence levels.
        """
        return prompt
    
    @staticmethod
    def personalized_recommendations_prompt(
        user_data: Dict[str, Any], 
        spending_analysis: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate prompt for personalized financial recommendations
        """
        username = user_data.get('username', 'User')
        total_spending = user_data.get('total_spending', 0)
        
        prompt = f"""
        {BankingPrompts.BASE_CONTEXT}
        
        TASK: Generate personalized financial recommendations for a banking customer.
        
        USER PROFILE:
        - Username: {username}
        - Recent Spending: ${total_spending}
        - Spending Period: {user_data.get('analysis_period_days', 30)} days
        """
        
        if spending_analysis:
            prompt += f"""
        
        SPENDING INSIGHTS AVAILABLE:
        - Top spending categories: {list(spending_analysis.get('top_categories', []))[:5]}
        - Risk level: {spending_analysis.get('risk_assessment', {}).get('risk_level', 'Unknown')}
        - Key insights: {len(spending_analysis.get('key_insights', []))} insights identified
        """
        
        prompt += """
        
        RECOMMENDATION CATEGORIES:
        - Budgeting & Saving
        - Spending Optimization  
        - Financial Planning
        - Investment Opportunities
        - Risk Management
        - Banking Products & Services
        
        RESPONSE FORMAT: JSON with:
        {
            "recommendations": [
                {
                    "recommendation_id": "unique_id",
                    "title": "recommendation_title",
                    "description": "detailed_explanation",
                    "category": "recommendation_category",
                    "priority": "high|medium|low",
                    "estimated_savings": decimal_or_null,
                    "time_to_implement": "immediate|short-term|long-term",
                    "difficulty": "easy|moderate|difficult",
                    "supporting_data": {},
                    "is_actionable": boolean
                }
            ],
            "total_potential_savings": decimal,
            "recommendation_categories": ["category1", "category2"],
            "personalization_score": float_0_to_1
        }
        
        Focus on:
        - Actionable, specific recommendations
        - Realistic savings estimates
        - Clear implementation steps
        - Personalization based on spending patterns
        """
        return prompt
    
    @staticmethod
    def risk_assessment_prompt(transaction_data: Dict[str, Any]) -> str:
        """
        Generate prompt for financial risk assessment
        """
        prompt = f"""
        {BankingPrompts.BASE_CONTEXT}
        
        TASK: Assess financial risk based on spending patterns and transaction behavior.
        
        USER DATA:
        - Username: {transaction_data.get('username', 'User')}
        - Analysis Period: {transaction_data.get('analysis_period_days', 30)} days
        - Total Spending: ${transaction_data.get('total_amount', 0)}
        - Transaction Count: {transaction_data.get('total_transactions', 0)}
        - Categories: {list(transaction_data.get('categories', {}).keys())}
        
        RISK FACTORS TO EVALUATE:
        1. Spending velocity and consistency
        2. Category concentration risk
        3. Large transaction patterns
        4. Unusual spending behavior
        5. Cash flow sustainability
        
        RESPONSE FORMAT: JSON with:
        {
            "risk_level": "low|medium|high",
            "risk_score": integer_0_to_100,
            "risk_factors": ["factor1", "factor2"],
            "recommendations": ["mitigation1", "mitigation2"],
            "affected_categories": ["category1", "category2"],
            "trend_analysis": "risk_trend_description"
        }
        
        Provide conservative risk assessments focused on financial stability.
        """
        return prompt
    
    @staticmethod
    def format_financial_summary_prompt(user_data: Dict[str, Any]) -> str:
        """
        Generate prompt for a concise financial summary
        """
        return f"""
        {BankingPrompts.BASE_CONTEXT}
        
        TASK: Create a concise, friendly financial summary for dashboard display.
        
        USER DATA: {user_data}
        
        RESPONSE: Provide 2-3 key insights in conversational tone, focusing on:
        - Most significant spending pattern
        - One actionable recommendation
        - Positive reinforcement when appropriate
        
        Keep response under 150 words, optimized for dashboard widget display.
        """

class PromptBuilder:
    """
    Helper class for building complex prompts with context
    """
    
    @staticmethod
    def add_user_context(prompt: str, user_context: Dict[str, Any]) -> str:
        """Add user context to any prompt"""
        context_str = "\nUSER CONTEXT:\n"
        
        if user_context.get('age_range'):
            context_str += f"- Age range: {user_context['age_range']}\n"
        if user_context.get('income_level'):
            context_str += f"- Income level: {user_context['income_level']}\n"
        if user_context.get('financial_goals'):
            context_str += f"- Goals: {', '.join(user_context['financial_goals'])}\n"
        if user_context.get('risk_tolerance'):
            context_str += f"- Risk tolerance: {user_context['risk_tolerance']}\n"
        
        return prompt + context_str
    
    @staticmethod
    def add_seasonal_context(prompt: str, date_context: datetime) -> str:
        """Add seasonal/temporal context to prompts"""
        month = date_context.month
        season_context = ""
        
        if month in [12, 1, 2]:
            season_context = "Consider winter holidays and year-end spending patterns."
        elif month in [3, 4, 5]:
            season_context = "Consider spring activities and tax season impacts."
        elif month in [6, 7, 8]:
            season_context = "Consider summer vacation and activity spending."
        elif month in [9, 10, 11]:
            season_context = "Consider back-to-school and holiday preparation spending."
        
        return prompt + f"\nSEASONAL CONTEXT: {season_context}\n"