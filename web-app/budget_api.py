#!/usr/bin/env python3
"""
Live Budget API Service
Integrates with synthetic transaction data and provides budget management
"""

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
import json
import asyncio
from datetime import datetime, timedelta
from collections import defaultdict
import os
import glob
from pathlib import Path

app = FastAPI(title="Live Budget API", version="1.0.0")

# Data models
class BudgetCategory(BaseModel):
    id: str
    name: str
    allocated_amount: float
    spent_amount: float
    remaining_amount: float
    percentage_used: float
    status: str  # "on_track", "over_budget", "under_budget"
    color: str
    icon: str
    transactions_count: int

class BudgetSummary(BaseModel):
    total_income: float
    total_allocated: float
    total_spent: float
    total_remaining: float
    budget_health_score: float
    categories: List[BudgetCategory]

class AIBudgetRecommendation(BaseModel):
    id: str
    title: str
    description: str
    category: str
    priority: str
    estimated_savings: float
    confidence: float
    action_type: str

class BudgetAnalytics(BaseModel):
    monthly_trend: Dict[str, float]
    category_breakdown: Dict[str, float]
    spending_patterns: Dict[str, Any]
    recommendations: List[AIBudgetRecommendation]

# Budget calculation engine
class BudgetEngine:
    def __init__(self):
        self.synthetic_data = None
        self.load_synthetic_data()
    
    def load_synthetic_data(self):
        """Load the latest synthetic transaction data"""
        try:
            # Find the most recent synthetic data file
            data_files = glob.glob("enhanced_transaction_data_*.json")
            if not data_files:
                print("No synthetic data files found")
                return
                
            latest_file = max(data_files, key=os.path.getctime)
            with open(latest_file, 'r') as f:
                self.synthetic_data = json.load(f)
                print(f"Loaded synthetic data with {len(self.synthetic_data['transactions'])} transactions")
        except Exception as e:
            print(f"Failed to load synthetic data: {e}")
    
    def calculate_income(self, period_days: int = 30) -> float:
        """Calculate total income for the specified period"""
        if not self.synthetic_data:
            return 0.0
        
        cutoff_date = datetime.now() - timedelta(days=period_days)
        total_income = 0.0
        
        for transaction in self.synthetic_data['transactions']:
            if transaction['transaction_type'] == 'credit':
                tx_date = datetime.fromisoformat(transaction['date'].replace('Z', '+00:00'))
                if tx_date >= cutoff_date:
                    total_income += transaction['amount']
        
        return total_income
    
    def analyze_spending_by_category(self, period_days: int = 30) -> Dict[str, Dict[str, Any]]:
        """Analyze spending patterns by category"""
        if not self.synthetic_data:
            return {}
        
        cutoff_date = datetime.now() - timedelta(days=period_days)
        category_data = defaultdict(lambda: {
            'total_spent': 0.0,
            'transactions': [],
            'avg_amount': 0.0,
            'frequency': 0
        })
        
        for transaction in self.synthetic_data['transactions']:
            if transaction['transaction_type'] == 'debit':
                tx_date = datetime.fromisoformat(transaction['date'].replace('Z', '+00:00'))
                if tx_date >= cutoff_date:
                    category = transaction.get('category', 'Other')
                    amount = abs(transaction['amount'])
                    
                    category_data[category]['total_spent'] += amount
                    category_data[category]['transactions'].append(transaction)
                    category_data[category]['frequency'] += 1
        
        # Calculate averages
        for category in category_data:
            total = category_data[category]['total_spent']
            count = category_data[category]['frequency']
            category_data[category]['avg_amount'] = total / count if count > 0 else 0
        
        return dict(category_data)
    
    def generate_default_budget(self, income: float) -> Dict[str, float]:
        """Generate a default budget based on income and spending patterns"""
        spending_analysis = self.analyze_spending_by_category()
        
        # Default budget allocations (as percentage of income)
        default_allocations = {
            'Housing': 0.30,
            'Food & Dining': 0.15,
            'Transportation': 0.15,
            'Shopping': 0.10,
            'Entertainment': 0.05,
            'Healthcare': 0.05,
            'Utilities': 0.08,
            'Savings': 0.12
        }
        
        # Adjust based on actual spending if available
        budget = {}
        for category, percentage in default_allocations.items():
            base_amount = income * percentage
            
            # If we have actual spending data, use it to adjust the budget
            if category in spending_analysis:
                actual_spending = spending_analysis[category]['total_spent']
                # Use the higher of default allocation or actual spending + 10% buffer
                budget[category] = max(base_amount, actual_spending * 1.1)
            else:
                budget[category] = base_amount
        
        return budget
    
    def calculate_budget_categories(self, custom_budget: Dict[str, float] = None) -> List[BudgetCategory]:
        """Calculate budget categories with spending analysis"""
        income = self.calculate_income()
        spending_analysis = self.analyze_spending_by_category()
        
        # Use custom budget or generate default
        budget_allocations = custom_budget or self.generate_default_budget(income)
        
        categories = []
        category_colors = {
            'Housing': '#3B82F6',
            'Food & Dining': '#10B981',
            'Transportation': '#F59E0B',
            'Shopping': '#EF4444',
            'Entertainment': '#8B5CF6',
            'Healthcare': '#06B6D4',
            'Utilities': '#84CC16',
            'Savings': '#6366F1'
        }
        
        category_icons = {
            'Housing': 'fa-home',
            'Food & Dining': 'fa-utensils',
            'Transportation': 'fa-car',
            'Shopping': 'fa-shopping-bag',
            'Entertainment': 'fa-film',
            'Healthcare': 'fa-heart',
            'Utilities': 'fa-bolt',
            'Savings': 'fa-piggy-bank'
        }
        
        for category, allocated_amount in budget_allocations.items():
            spent_amount = spending_analysis.get(category, {}).get('total_spent', 0.0)
            remaining_amount = allocated_amount - spent_amount
            percentage_used = (spent_amount / allocated_amount * 100) if allocated_amount > 0 else 0
            transactions_count = spending_analysis.get(category, {}).get('frequency', 0)
            
            # Determine status
            if percentage_used > 100:
                status = 'over_budget'
            elif percentage_used > 80:
                status = 'on_track'
            else:
                status = 'under_budget'
            
            categories.append(BudgetCategory(
                id=category.lower().replace(' ', '_').replace('&', 'and'),
                name=category,
                allocated_amount=allocated_amount,
                spent_amount=spent_amount,
                remaining_amount=remaining_amount,
                percentage_used=percentage_used,
                status=status,
                color=category_colors.get(category, '#6B7280'),
                icon=category_icons.get(category, 'fa-circle'),
                transactions_count=transactions_count
            ))
        
        return categories
    
    def generate_ai_recommendations(self, categories: List[BudgetCategory]) -> List[AIBudgetRecommendation]:
        """Generate AI-powered budget recommendations"""
        recommendations = []
        
        # Analyze categories for recommendations
        for category in categories:
            if category.status == 'over_budget':
                recommendations.append(AIBudgetRecommendation(
                    id=f"reduce_{category.id}",
                    title=f"Reduce {category.name} Spending",
                    description=f"You've exceeded your {category.name} budget by ${category.spent_amount - category.allocated_amount:.2f}. Consider ways to cut back.",
                    category="expense_reduction",
                    priority="high",
                    estimated_savings=min(50.0, (category.spent_amount - category.allocated_amount) * 0.3),
                    confidence=0.85,
                    action_type="reduce_spending"
                ))
            
            elif category.status == 'under_budget' and category.remaining_amount > 100:
                recommendations.append(AIBudgetRecommendation(
                    id=f"optimize_{category.id}",
                    title=f"Optimize {category.name} Budget",
                    description=f"You have ${category.remaining_amount:.2f} remaining in {category.name}. Consider reallocating or increasing savings.",
                    category="optimization",
                    priority="medium",
                    estimated_savings=category.remaining_amount * 0.5,
                    confidence=0.75,
                    action_type="reallocate"
                ))
        
        # Add general recommendations
        recommendations.append(AIBudgetRecommendation(
            id="emergency_fund",
            title="Build Emergency Fund",
            description="Ensure you have 3-6 months of expenses saved for emergencies.",
            category="savings",
            priority="high",
            estimated_savings=0.0,
            confidence=0.95,
            action_type="save_more"
        ))
        
        return recommendations

# Global budget engine instance
budget_engine = BudgetEngine()

# API endpoints
@app.get("/api/budget/summary", response_model=BudgetSummary)
async def get_budget_summary():
    """Get comprehensive budget summary"""
    try:
        categories = budget_engine.calculate_budget_categories()
        
        total_income = budget_engine.calculate_income()
        total_allocated = sum(cat.allocated_amount for cat in categories)
        total_spent = sum(cat.spent_amount for cat in categories)
        total_remaining = total_allocated - total_spent
        
        # Calculate budget health score (0-100)
        if total_allocated > 0:
            health_score = max(0, min(100, (1 - (total_spent / total_allocated)) * 100))
        else:
            health_score = 50
        
        return BudgetSummary(
            total_income=total_income,
            total_allocated=total_allocated,
            total_spent=total_spent,
            total_remaining=total_remaining,
            budget_health_score=health_score,
            categories=categories
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get budget summary: {str(e)}")

@app.get("/api/budget/categories", response_model=List[BudgetCategory])
async def get_budget_categories():
    """Get budget categories with current status"""
    try:
        categories = budget_engine.calculate_budget_categories()
        return categories
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get budget categories: {str(e)}")

@app.get("/api/budget/recommendations", response_model=List[AIBudgetRecommendation])
async def get_ai_recommendations():
    """Get AI-generated budget recommendations"""
    try:
        categories = budget_engine.calculate_budget_categories()
        recommendations = budget_engine.generate_ai_recommendations(categories)
        return recommendations
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recommendations: {str(e)}")

@app.get("/api/budget/analytics", response_model=BudgetAnalytics)
async def get_budget_analytics():
    """Get detailed budget analytics and insights"""
    try:
        categories = budget_engine.calculate_budget_categories()
        recommendations = budget_engine.generate_ai_recommendations(categories)
        spending_analysis = budget_engine.analyze_spending_by_category()
        
        # Calculate monthly trend (simplified)
        monthly_trend = {"current_month": sum(cat.spent_amount for cat in categories)}
        
        # Category breakdown
        category_breakdown = {cat.name: cat.spent_amount for cat in categories}
        
        # Spending patterns
        spending_patterns = {
            "highest_category": max(categories, key=lambda x: x.spent_amount).name if categories else "None",
            "average_transaction": sum(data.get('avg_amount', 0) for data in spending_analysis.values()) / len(spending_analysis) if spending_analysis else 0,
            "total_transactions": sum(data.get('frequency', 0) for data in spending_analysis.values())
        }
        
        return BudgetAnalytics(
            monthly_trend=monthly_trend,
            category_breakdown=category_breakdown,
            spending_patterns=spending_patterns,
            recommendations=recommendations
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")

@app.post("/api/budget/refresh")
async def refresh_data():
    """Refresh synthetic data and recalculate budgets"""
    try:
        budget_engine.load_synthetic_data()
        return {"status": "success", "message": "Budget data refreshed successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh data: {str(e)}")

# Health check
@app.get("/api/budget/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "budget_api",
        "has_data": budget_engine.synthetic_data is not None,
        "transactions_count": len(budget_engine.synthetic_data['transactions']) if budget_engine.synthetic_data else 0
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)