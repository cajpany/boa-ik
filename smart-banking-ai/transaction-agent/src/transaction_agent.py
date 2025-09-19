"""
Transaction Intelligence Agent
Core AI agent for transaction categorization and financial insights
"""
import asyncio
import logging
import yaml
import os
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta

from gemini_client import GeminiClient, TransactionCategory, SpendingInsight
from mcp_client import MCPClient


@dataclass
class AnalysisResult:
    """Result of transaction analysis"""
    user_id: str
    username: str
    total_transactions: int
    categorized_transactions: List[Dict[str, Any]]
    spending_insights: List[SpendingInsight]
    budget_recommendations: List[Dict[str, Any]]
    analysis_timestamp: str


class TransactionIntelligenceAgent:
    """
    AI-powered Transaction Intelligence Agent
    Provides transaction categorization, spending analysis, and financial insights
    """
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = self._load_config(config_path)
        self._setup_logging()
        
        # Initialize clients
        mcp_url = self._get_mcp_url()
        self.mcp_client = MCPClient(mcp_url, self.config['mcp_server']['timeout'])
        self.gemini_client = GeminiClient(self.config['gemini'])
        
        # Load categories
        self.categories = self.config['categorization']['categories']
        self.confidence_threshold = self.config['categorization']['confidence_threshold']
        
        self.logger.info(f"Initialized Transaction Intelligence Agent")
        self.logger.info(f"MCP Server: {mcp_url}")
        self.logger.info(f"Categories: {len(self.categories)}")
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Override with development settings if specified
        if os.getenv('DEVELOPMENT_MODE', 'false').lower() == 'true':
            if 'development' in config:
                config['mcp_server']['url'] = config['development']['mcp_server_url']
                
        return config
    
    def _setup_logging(self):
        """Setup structured logging"""
        logging.basicConfig(
            level=getattr(logging, self.config['logging']['level']),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def _get_mcp_url(self) -> str:
        """Get MCP server URL from config"""
        return self.config['mcp_server']['url']
    
    async def close(self):
        """Close all clients"""
        await self.mcp_client.close()
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of all dependencies"""
        mcp_healthy = await self.mcp_client.health_check()
        
        return {
            'agent': 'transaction-intelligence-agent',
            'status': 'healthy' if mcp_healthy else 'degraded',
            'dependencies': {
                'mcp_server': mcp_healthy,
                'gemini_ai': True  # Assume healthy if initialized
            },
            'capabilities': self.config['agent']['capabilities']
        }
    
    async def categorize_user_transactions(
        self, 
        username: str, 
        account_id: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Categorize all transactions for a user
        
        Args:
            username: Username to analyze
            account_id: Optional specific account ID
            limit: Maximum number of transactions to process
            
        Returns:
            List of transactions with AI-generated categories
        """
        try:
            self.logger.info(f"Starting transaction categorization for user: {username}")
            
            # Get user profile first
            user_profile = await self.mcp_client.get_user_profile(username)
            if not user_profile:
                raise ValueError(f"Could not find user profile for: {username}")
            
            # Use provided account_id or get from profile
            target_account_id = account_id or user_profile.get('user_id')
            if not target_account_id:
                raise ValueError("No account ID available for transaction lookup")
            
            # Get transaction data
            analysis_data = await self.mcp_client.get_transaction_analysis_data(
                target_account_id, limit
            )
            
            if not analysis_data:
                return []
            
            transactions = analysis_data.get('transactions', [])
            if not transactions:
                self.logger.warning(f"No transactions found for account: {target_account_id}")
                return []
            
            self.logger.info(f"Processing {len(transactions)} transactions")
            
            # Categorize each transaction
            categorized_transactions = []
            for i, transaction in enumerate(transactions):
                try:
                    # Get AI categorization
                    category_result = await self.gemini_client.categorize_transaction(
                        transaction, self.categories
                    )
                    
                    # Add category info to transaction
                    enriched_transaction = dict(transaction)
                    enriched_transaction.update({
                        'category': category_result.category,
                        'category_confidence': category_result.confidence,
                        'category_reasoning': category_result.reasoning,
                        'auto_categorized': True
                    })
                    
                    categorized_transactions.append(enriched_transaction)
                    
                    # Log progress every 10 transactions
                    if (i + 1) % 10 == 0:
                        self.logger.info(f"Categorized {i + 1}/{len(transactions)} transactions")
                        
                except Exception as e:
                    self.logger.error(f"Error categorizing transaction {i}: {e}")
                    # Add transaction without categorization
                    enriched_transaction = dict(transaction)
                    enriched_transaction.update({
                        'category': 'Other',
                        'category_confidence': 0.0,
                        'category_reasoning': f'Error: {str(e)}',
                        'auto_categorized': False
                    })
                    categorized_transactions.append(enriched_transaction)
            
            self.logger.info(f"Completed categorization: {len(categorized_transactions)} transactions")
            return categorized_transactions
            
        except Exception as e:
            self.logger.error(f"Error in categorize_user_transactions: {e}")
            return []
    
    async def analyze_spending_patterns(
        self, 
        username: str, 
        account_id: Optional[str] = None,
        days_back: int = 30
    ) -> List[SpendingInsight]:
        """
        Analyze user's spending patterns and generate insights
        
        Args:
            username: Username to analyze
            account_id: Optional specific account ID
            days_back: Number of days to analyze
            
        Returns:
            List of SpendingInsight objects
        """
        try:
            self.logger.info(f"Analyzing spending patterns for user: {username}")
            
            # Get categorized transactions
            categorized_transactions = await self.categorize_user_transactions(
                username, account_id, limit=200  # Get more for better analysis
            )
            
            if not categorized_transactions:
                return []
            
            # Filter transactions to specified time period
            cutoff_date = datetime.now() - timedelta(days=days_back)
            recent_transactions = []
            
            for tx in categorized_transactions:
                try:
                    # Parse transaction date (this might need adjustment based on actual format)
                    tx_date = datetime.fromisoformat(tx.get('timestamp', '').replace('Z', '+00:00'))
                    if tx_date >= cutoff_date:
                        recent_transactions.append(tx)
                except:
                    # Include transaction if we can't parse date
                    recent_transactions.append(tx)
            
            # Get user profile for context
            user_profile = await self.mcp_client.get_user_profile(username)
            
            # Generate AI insights
            insights = await self.gemini_client.analyze_spending_patterns(
                recent_transactions, user_profile
            )
            
            self.logger.info(f"Generated {len(insights)} spending insights")
            return insights
            
        except Exception as e:
            self.logger.error(f"Error in analyze_spending_patterns: {e}")
            return []
    
    async def generate_budget_recommendations(
        self, 
        username: str, 
        account_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate personalized budget recommendations
        
        Args:
            username: Username to analyze
            account_id: Optional specific account ID
            
        Returns:
            List of budget recommendation dictionaries
        """
        try:
            self.logger.info(f"Generating budget recommendations for user: {username}")
            
            # Get spending analysis
            insights = await self.analyze_spending_patterns(username, account_id)
            
            # Get categorized transactions for spending totals
            categorized_transactions = await self.categorize_user_transactions(
                username, account_id
            )
            
            if not categorized_transactions:
                return []
            
            # Calculate spending by category
            category_spending = {}
            for tx in categorized_transactions:
                category = tx.get('category', 'Other')
                amount = abs(float(tx.get('amount', 0)))  # Get absolute value
                if amount > 0:  # Only count outgoing transactions
                    category_spending[category] = category_spending.get(category, 0) + amount
            
            # Prepare analysis data for AI
            spending_analysis = {
                'category_totals': category_spending,
                'total_spending': sum(category_spending.values()),
                'transaction_count': len(categorized_transactions),
                'insights': [asdict(insight) for insight in insights]
            }
            
            # Generate AI recommendations
            recommendations = await self.gemini_client.generate_budget_recommendations(
                spending_analysis
            )
            
            self.logger.info(f"Generated {len(recommendations)} budget recommendations")
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error in generate_budget_recommendations: {e}")
            return []
    
    async def generate_financial_predictions(
        self, 
        username: str, 
        account_id: Optional[str] = None,
        months_ahead: int = 3
    ) -> Dict[str, Any]:
        """
        Generate AI-powered financial predictions and forecasts
        
        Args:
            username: Username to analyze
            account_id: Optional specific account ID
            months_ahead: Number of months to forecast
            
        Returns:
            Dictionary containing predictions, forecasts, and insights
        """
        try:
            self.logger.info(f"Generating financial predictions for user: {username}")
            
            # Get user profile for context
            user_profile = await self.mcp_client.get_user_profile(username)
            
            # Get categorized transactions for analysis
            categorized_transactions = await self.categorize_user_transactions(
                username, account_id, limit=200  # Get more data for better predictions
            )
            
            if not categorized_transactions:
                return {
                    "success": False,
                    "error": "No transaction data available for predictions",
                    "monthly_forecasts": [],
                    "category_forecasts": {},
                    "budget_optimizations": [],
                    "ai_insights": []
                }
            
            # Calculate spending analysis for predictions
            category_spending = {}
            total_spending = 0
            for tx in categorized_transactions:
                category = tx.get('category', 'Other')
                amount = abs(float(tx.get('amount', 0)))
                if amount > 0:  # Only count outgoing transactions
                    category_spending[category] = category_spending.get(category, 0) + amount
                    total_spending += amount
            
            # Get recent spending insights for context
            spending_insights = await self.analyze_spending_patterns(username, account_id)
            
            # Prepare comprehensive analysis data
            spending_analysis = {
                'category_totals': category_spending,
                'total_spending': total_spending,
                'transaction_count': len(categorized_transactions),
                'avg_transaction': total_spending / len(categorized_transactions) if categorized_transactions else 0,
                'spending_insights': [asdict(insight) for insight in spending_insights],
                'analysis_period': '90_days',
                'most_frequent_categories': sorted(
                    category_spending.items(), 
                    key=lambda x: x[1], 
                    reverse=True
                )[:5]
            }
            
            # Generate AI predictions
            predictions = await self.gemini_client.generate_financial_predictions(
                spending_analysis, user_profile, months_ahead
            )
            
            self.logger.info(f"Generated financial predictions for {username}: {len(predictions.get('monthly_forecasts', []))} months")
            return predictions
            
        except Exception as e:
            self.logger.error(f"Error in generate_financial_predictions: {e}")
            return {
                "success": False,
                "error": f"Could not generate predictions: {str(e)}",
                "monthly_forecasts": [],
                "category_forecasts": {},
                "budget_optimizations": [],
                "ai_insights": []
            }
    
    async def perform_full_analysis(
        self, 
        username: str, 
        account_id: Optional[str] = None
    ) -> AnalysisResult:
        """
        Perform comprehensive financial analysis for a user
        
        Args:
            username: Username to analyze
            account_id: Optional specific account ID
            
        Returns:
            AnalysisResult with all analysis components
        """
        try:
            self.logger.info(f"Starting full financial analysis for user: {username}")
            
            # Run all analyses concurrently where possible
            categorization_task = self.categorize_user_transactions(username, account_id)
            insights_task = self.analyze_spending_patterns(username, account_id)
            budget_task = self.generate_budget_recommendations(username, account_id)
            
            # Wait for all to complete
            categorized_transactions, spending_insights, budget_recommendations = await asyncio.gather(
                categorization_task, insights_task, budget_task
            )
            
            # Get user ID for result
            user_profile = await self.mcp_client.get_user_profile(username)
            user_id = user_profile.get('user_id', 'unknown') if user_profile else 'unknown'
            
            result = AnalysisResult(
                user_id=user_id,
                username=username,
                total_transactions=len(categorized_transactions),
                categorized_transactions=categorized_transactions,
                spending_insights=spending_insights,
                budget_recommendations=budget_recommendations,
                analysis_timestamp=datetime.now().isoformat()
            )
            
            self.logger.info(f"Completed full analysis for {username}: {len(categorized_transactions)} transactions, {len(spending_insights)} insights")
            return result
            
        except Exception as e:
            self.logger.error(f"Error in perform_full_analysis: {e}")
            # Return empty result
            return AnalysisResult(
                user_id="error",
                username=username,
                total_transactions=0,
                categorized_transactions=[],
                spending_insights=[],
                budget_recommendations=[],
                analysis_timestamp=datetime.now().isoformat()
            )
