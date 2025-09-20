"""
Fraud Detection Service
Provides fraud detection APIs and integrates with the AI fraud engine
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal

from app.ai.fraud_engine import (
    FraudDetectionEngine, TransactionContext, FraudDetectionResult
)
from app.models.fraud_detection import (
    FraudScore, BehavioralProfile, FraudAlert, FraudRule, FraudAuditLog,
    create_fraud_score_entry, create_fraud_alert, log_fraud_event,
    get_behavioral_profile, get_recent_transactions, get_fraud_rules
)
from app.models.payment import Payment
from app.clients.ai_client import AIClient
from app.clients.bank_client import BankClient


class FraudDetectionService:
    """
    Service for handling fraud detection operations
    Orchestrates fraud detection engine with database operations
    """
    
    def __init__(
        self,
        ai_client: Optional[AIClient] = None,
        bank_client: Optional[BankClient] = None
    ):
        self.fraud_engine = FraudDetectionEngine(ai_client)
        self.bank_client = bank_client or BankClient()
        self.logger = logging.getLogger(__name__)
        
        self.logger.info("Initialized Fraud Detection Service")
    
    async def analyze_payment(
        self, 
        payment_data: Dict[str, Any],
        user_id: str,
        include_history: bool = True
    ) -> Dict[str, Any]:
        """
        Analyze a payment for fraud risk
        
        Args:
            payment_data: Payment information to analyze
            user_id: User making the payment
            include_history: Whether to include transaction history in analysis
            
        Returns:
            Dictionary with fraud analysis results and recommendations
        """
        try:
            self.logger.info(f"Analyzing payment for user {user_id}")
            
            # Create transaction context
            transaction_context = TransactionContext(
                user_id=user_id,
                transaction_id=payment_data.get('id', f"tx_{datetime.now().timestamp()}"),
                amount=float(payment_data.get('amount', 0)),
                transaction_type=payment_data.get('type', 'PAYMENT'),
                merchant_name=payment_data.get('recipient', payment_data.get('merchant_name')),
                location=payment_data.get('location'),
                timestamp=self._parse_timestamp(payment_data.get('timestamp')),
                payment_method=payment_data.get('payment_method', 'CARD'),
                ip_address=payment_data.get('ip_address'),
                user_agent=payment_data.get('user_agent')
            )
            
            # Get behavioral profile
            behavioral_profile = None
            if include_history:
                behavioral_profile = await get_behavioral_profile(user_id)
            
            # Get recent transactions  
            recent_transactions = []
            if include_history:
                recent_transactions = await get_recent_transactions(user_id, days=7)
            
            # Run fraud analysis
            fraud_result = await self.fraud_engine.analyze_transaction(
                transaction_context,
                behavioral_profile,
                recent_transactions
            )
            
            # Save fraud score to database
            await self._save_fraud_analysis(user_id, transaction_context, fraud_result)
            
            # Check if alert is needed
            if fraud_result.risk_level in ['HIGH', 'CRITICAL']:
                await self._create_fraud_alert(user_id, transaction_context, fraud_result)
            
            # Update behavioral profile
            if include_history:
                await self._update_behavioral_profile(user_id, transaction_context)
            
            # Log fraud event
            await log_fraud_event(
                user_id=user_id,
                transaction_id=transaction_context.transaction_id,
                event_type='ANALYSIS_COMPLETED',
                risk_score=fraud_result.fraud_score,
                details={
                    'risk_level': fraud_result.risk_level,
                    'recommended_action': fraud_result.recommended_action,
                    'analysis_time_ms': fraud_result.analysis_time_ms
                }
            )
            
            return {
                'transaction_id': transaction_context.transaction_id,
                'user_id': user_id,
                'fraud_score': fraud_result.fraud_score,
                'risk_level': fraud_result.risk_level,
                'confidence_score': fraud_result.confidence_score,
                'recommended_action': fraud_result.recommended_action,
                'risk_factors': fraud_result.risk_factors,
                'risk_reasons': fraud_result.risk_reasons,
                'behavioral_anomalies': fraud_result.behavioral_anomalies,
                'ai_reasoning': fraud_result.ai_reasoning,
                'analysis_time_ms': fraud_result.analysis_time_ms,
                'should_block': fraud_result.recommended_action == 'BLOCK',
                'needs_review': fraud_result.recommended_action == 'REVIEW'
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing payment: {str(e)}")
            
            # Log error event
            await log_fraud_event(
                user_id=user_id,
                transaction_id=payment_data.get('id', 'unknown'),
                event_type='ANALYSIS_ERROR',
                risk_score=0.5,
                details={'error': str(e)}
            )
            
            return {
                'transaction_id': payment_data.get('id', 'unknown'),
                'user_id': user_id,
                'fraud_score': 0.5,
                'risk_level': 'MEDIUM',
                'confidence_score': 0.1,
                'recommended_action': 'REVIEW',
                'risk_factors': ['ANALYSIS_ERROR'],
                'risk_reasons': [f'Analysis failed: {str(e)}'],
                'behavioral_anomalies': [],
                'ai_reasoning': 'Error during analysis - manual review recommended',
                'analysis_time_ms': 0,
                'should_block': False,
                'needs_review': True
            }
    
    async def get_user_risk_profile(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive risk profile for a user"""
        try:
            # Get behavioral profile
            behavioral_profile = await get_behavioral_profile(user_id)
            
            # Get recent fraud scores
            recent_scores = await self._get_recent_fraud_scores(user_id, days=30)
            
            # Get fraud alerts
            recent_alerts = await self._get_recent_alerts(user_id, days=30)
            
            # Calculate risk metrics
            risk_metrics = self._calculate_risk_metrics(recent_scores, recent_alerts)
            
            return {
                'user_id': user_id,
                'behavioral_profile': {
                    'trust_score': float(behavioral_profile.trust_score or 0.5) if behavioral_profile else 0.5,
                    'profile_completeness': float(behavioral_profile.profile_completeness or 0.0) if behavioral_profile else 0.0,
                    'avg_transaction_amount': float(behavioral_profile.avg_transaction_amount or 0) if behavioral_profile else 0,
                    'transaction_frequency': behavioral_profile.transaction_frequency if behavioral_profile else 0,
                    'common_merchants': behavioral_profile.common_merchants if behavioral_profile else [],
                    'common_locations': behavioral_profile.common_locations if behavioral_profile else [],
                    'active_hours': behavioral_profile.active_hours if behavioral_profile else [],
                    'updated_at': behavioral_profile.updated_at.isoformat() if behavioral_profile and behavioral_profile.updated_at else None
                },
                'risk_metrics': risk_metrics,
                'recent_activity': {
                    'fraud_scores_30d': len(recent_scores),
                    'alerts_30d': len(recent_alerts),
                    'avg_risk_score': sum(score['risk_score'] for score in recent_scores) / len(recent_scores) if recent_scores else 0.0,
                    'high_risk_transactions': len([s for s in recent_scores if s['risk_score'] > 0.8])
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error getting user risk profile: {str(e)}")
            return {
                'user_id': user_id,
                'error': str(e),
                'behavioral_profile': None,
                'risk_metrics': {},
                'recent_activity': {}
            }
    
    async def get_fraud_alerts(
        self, 
        user_id: Optional[str] = None,
        risk_level: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get fraud alerts with optional filtering"""
        try:
            alerts = await self._get_alerts_filtered(user_id, risk_level, limit)
            
            return [
                {
                    'id': alert.id,
                    'user_id': alert.user_id,
                    'transaction_id': alert.transaction_id,
                    'alert_type': alert.alert_type,
                    'risk_level': alert.risk_level,
                    'risk_score': float(alert.risk_score),
                    'description': alert.description,
                    'status': alert.status,
                    'created_at': alert.created_at.isoformat(),
                    'resolved_at': alert.resolved_at.isoformat() if alert.resolved_at else None,
                    'metadata': alert.metadata or {}
                }
                for alert in alerts
            ]
            
        except Exception as e:
            self.logger.error(f"Error getting fraud alerts: {str(e)}")
            return []
    
    async def resolve_fraud_alert(
        self, 
        alert_id: str,
        resolution: str,
        resolved_by: str,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Resolve a fraud alert"""
        try:
            # Update alert status
            alert = await self._update_alert_status(alert_id, 'RESOLVED', resolved_by, notes)
            
            if alert:
                # Log resolution
                await log_fraud_event(
                    user_id=alert.user_id,
                    transaction_id=alert.transaction_id,
                    event_type='ALERT_RESOLVED',
                    risk_score=float(alert.risk_score),
                    details={
                        'alert_id': alert_id,
                        'resolution': resolution,
                        'resolved_by': resolved_by,
                        'notes': notes
                    }
                )
                
                return {
                    'alert_id': alert_id,
                    'status': 'RESOLVED',
                    'resolved_at': alert.resolved_at.isoformat() if alert.resolved_at else None,
                    'resolved_by': resolved_by,
                    'resolution': resolution
                }
            else:
                return {'error': f'Alert {alert_id} not found'}
                
        except Exception as e:
            self.logger.error(f"Error resolving alert {alert_id}: {str(e)}")
            return {'error': str(e)}
    
    async def get_fraud_statistics(
        self, 
        days: int = 30
    ) -> Dict[str, Any]:
        """Get fraud detection statistics"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # Get fraud scores
            fraud_scores = await self._get_fraud_scores_since(cutoff_date)
            
            # Get alerts
            alerts = await self._get_alerts_since(cutoff_date)
            
            # Calculate statistics
            stats = {
                'period_days': days,
                'total_transactions_analyzed': len(fraud_scores),
                'total_alerts_generated': len(alerts),
                'alert_rate': len(alerts) / len(fraud_scores) if fraud_scores else 0.0,
                'risk_distribution': self._calculate_risk_distribution(fraud_scores),
                'alert_types': self._calculate_alert_distribution(alerts),
                'average_analysis_time_ms': sum(
                    score.get('analysis_time_ms', 0) for score in fraud_scores
                ) / len(fraud_scores) if fraud_scores else 0,
                'blocked_transactions': len([
                    score for score in fraud_scores 
                    if score.get('recommended_action') == 'BLOCK'
                ]),
                'reviewed_transactions': len([
                    score for score in fraud_scores
                    if score.get('recommended_action') == 'REVIEW'
                ])
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting fraud statistics: {str(e)}")
            return {'error': str(e)}
    
    async def update_fraud_rules(
        self, 
        rules: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Update fraud detection rules"""
        try:
            updated_rules = []
            
            for rule_data in rules:
                rule = FraudRule(
                    name=rule_data['name'],
                    rule_type=rule_data.get('type', 'CUSTOM'),
                    conditions=rule_data.get('conditions', {}),
                    threshold=float(rule_data.get('threshold', 0.5)),
                    action=rule_data.get('action', 'ALERT'),
                    is_active=rule_data.get('is_active', True),
                    description=rule_data.get('description', ''),
                    metadata=rule_data.get('metadata', {})
                )
                
                # Save rule to database (placeholder - implement database save)
                # saved_rule = await save_fraud_rule(rule)
                # updated_rules.append(saved_rule)
                
            return {
                'updated_rules': len(updated_rules),
                'rules': updated_rules
            }
            
        except Exception as e:
            self.logger.error(f"Error updating fraud rules: {str(e)}")
            return {'error': str(e)}
    
    async def _save_fraud_analysis(
        self,
        user_id: str,
        transaction: TransactionContext,
        result: FraudDetectionResult
    ) -> None:
        """Save fraud analysis results to database"""
        try:
            await create_fraud_score_entry(
                user_id=user_id,
                transaction_id=transaction.transaction_id,
                risk_score=result.fraud_score,
                risk_level=result.risk_level,
                confidence_score=result.confidence_score,
                risk_factors=result.risk_factors,
                behavioral_anomalies=result.behavioral_anomalies,
                recommended_action=result.recommended_action,
                metadata={
                    'analysis_time_ms': result.analysis_time_ms,
                    'ai_reasoning': result.ai_reasoning,
                    'risk_reasons': result.risk_reasons
                }
            )
        except Exception as e:
            self.logger.error(f"Error saving fraud analysis: {str(e)}")
    
    async def _create_fraud_alert(
        self,
        user_id: str,
        transaction: TransactionContext,
        result: FraudDetectionResult
    ) -> None:
        """Create fraud alert for high-risk transactions"""
        try:
            await create_fraud_alert(
                user_id=user_id,
                transaction_id=transaction.transaction_id,
                alert_type='HIGH_RISK_TRANSACTION',
                risk_level=result.risk_level,
                risk_score=result.fraud_score,
                description=f"High-risk transaction detected: {result.ai_reasoning}",
                metadata={
                    'amount': transaction.amount,
                    'merchant': transaction.merchant_name,
                    'risk_factors': result.risk_factors,
                    'behavioral_anomalies': result.behavioral_anomalies
                }
            )
        except Exception as e:
            self.logger.error(f"Error creating fraud alert: {str(e)}")
    
    async def _update_behavioral_profile(
        self,
        user_id: str,
        transaction: TransactionContext
    ) -> None:
        """Update user's behavioral profile with new transaction"""
        try:
            # This would implement profile update logic
            # For now, just log the update
            self.logger.info(f"Updating behavioral profile for user {user_id}")
            
            # In a full implementation:
            # 1. Get current profile
            # 2. Update with transaction data
            # 3. Recalculate patterns
            # 4. Save updated profile
            
        except Exception as e:
            self.logger.error(f"Error updating behavioral profile: {str(e)}")
    
    def _parse_timestamp(self, timestamp: Any) -> Optional[datetime]:
        """Parse timestamp from various formats"""
        if isinstance(timestamp, datetime):
            return timestamp
        elif isinstance(timestamp, str):
            try:
                return datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            except:
                pass
        return datetime.now()
    
    def _calculate_risk_metrics(
        self,
        recent_scores: List[Dict[str, Any]],
        recent_alerts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate risk metrics from recent activity"""
        if not recent_scores:
            return {
                'risk_trend': 'STABLE',
                'average_risk': 0.0,
                'risk_volatility': 0.0,
                'alert_frequency': 0.0
            }
        
        scores = [score['risk_score'] for score in recent_scores]
        avg_risk = sum(scores) / len(scores)
        
        # Calculate trend (last 7 days vs previous period)
        mid_point = len(scores) // 2
        if mid_point > 0:
            recent_avg = sum(scores[:mid_point]) / mid_point
            older_avg = sum(scores[mid_point:]) / (len(scores) - mid_point)
            
            if recent_avg > older_avg * 1.2:
                trend = 'INCREASING'
            elif recent_avg < older_avg * 0.8:
                trend = 'DECREASING'
            else:
                trend = 'STABLE'
        else:
            trend = 'STABLE'
        
        # Calculate volatility (standard deviation)
        if len(scores) > 1:
            variance = sum((score - avg_risk) ** 2 for score in scores) / len(scores)
            volatility = variance ** 0.5
        else:
            volatility = 0.0
        
        return {
            'risk_trend': trend,
            'average_risk': avg_risk,
            'risk_volatility': volatility,
            'alert_frequency': len(recent_alerts) / max(len(recent_scores), 1)
        }
    
    def _calculate_risk_distribution(
        self, 
        fraud_scores: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Calculate distribution of risk levels"""
        distribution = {'LOW': 0, 'MEDIUM': 0, 'HIGH': 0, 'CRITICAL': 0}
        
        for score in fraud_scores:
            risk_score = score.get('risk_score', 0.0)
            if risk_score >= 0.95:
                distribution['CRITICAL'] += 1
            elif risk_score >= 0.8:
                distribution['HIGH'] += 1
            elif risk_score >= 0.5:
                distribution['MEDIUM'] += 1
            else:
                distribution['LOW'] += 1
        
        return distribution
    
    def _calculate_alert_distribution(
        self,
        alerts: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """Calculate distribution of alert types"""
        distribution = {}
        
        for alert in alerts:
            alert_type = alert.get('alert_type', 'UNKNOWN')
            distribution[alert_type] = distribution.get(alert_type, 0) + 1
        
        return distribution
    
    # Placeholder methods for database operations
    # These would be implemented with actual database queries
    
    async def _get_recent_fraud_scores(self, user_id: str, days: int) -> List[Dict[str, Any]]:
        """Get recent fraud scores for a user"""
        # Placeholder implementation
        return []
    
    async def _get_recent_alerts(self, user_id: str, days: int) -> List[Dict[str, Any]]:
        """Get recent alerts for a user"""
        # Placeholder implementation
        return []
    
    async def _get_alerts_filtered(
        self,
        user_id: Optional[str],
        risk_level: Optional[str],
        limit: int
    ) -> List[Any]:
        """Get filtered alerts"""
        # Placeholder implementation
        return []
    
    async def _update_alert_status(
        self,
        alert_id: str,
        status: str,
        resolved_by: str,
        notes: Optional[str]
    ) -> Optional[Any]:
        """Update alert status"""
        # Placeholder implementation
        return None
    
    async def _get_fraud_scores_since(self, cutoff_date: datetime) -> List[Dict[str, Any]]:
        """Get fraud scores since date"""
        # Placeholder implementation
        return []
    
    async def _get_alerts_since(self, cutoff_date: datetime) -> List[Dict[str, Any]]:
        """Get alerts since date"""
        # Placeholder implementation
        return []