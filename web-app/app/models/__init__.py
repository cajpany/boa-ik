"""
Database models for the AI Banking Web Application
"""
from .user import User
from .ai_result import AITransactionResult, AIInsight

__all__ = [
    "User",
    "AITransactionResult", 
    "AIInsight"
]