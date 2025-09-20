"""
AI Fraud Detection Engine
Core fraud detection logic using Google Gemini AI for transaction risk scoring
"""

import logging
import asyncio
import json
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
from dataclasses import dataclass

from app.clients.ai_client import AIClient
from app.models.fraud_detection import (
    FraudScore, BehavioralProfile, FraudAlert, FraudRule, 
    create_fraud_score_entry, create_fraud_alert, log_fraud_event
)
from app.models.payment import Payment
from app.schemas.ai_schemas import RiskAssessment


@dataclass
class TransactionContext:
    """Context information for fraud detection"""
    user_id: str
    transaction_id: str
    amount: float
    transaction_type: str
    merchant_name: Optional[str] = None
    location: Optional[str] = None
    timestamp: Optional[datetime] = None
    payment_method: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


@dataclass
class FraudDetectionResult:
    """Result of fraud detection analysis"""
    fraud_score: float  # 0.0 to 1.0
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    confidence_score: float  # AI confidence 0.0 to 1.0
    risk_factors: List[str]
    risk_reasons: List[str]
    recommended_action: str  # ALLOW, REVIEW, BLOCK
    behavioral_anomalies: List[str]
    ai_reasoning: str
    analysis_time_ms: int


class FraudDetectionEngine:
    """
    AI-powered fraud detection engine using Google Gemini AI
    Provides real-time transaction risk scoring and behavioral analysis
    """
    
    def __init__(self, ai_client: Optional[AIClient] = None):
        self.ai_client = ai_client or AIClient()
        self.logger = logging.getLogger(__name__)
        
        # Risk thresholds
        self.risk_thresholds = {
            'LOW': 0.2,
            'MEDIUM': 0.5,
            'HIGH': 0.8,
            'CRITICAL': 0.95
        }
        
        # Auto-block threshold
        self.auto_block_threshold = 0.85
        
        self.logger.info("Initialized AI Fraud Detection Engine")
    
    async def analyze_transaction(
        self, 
        transaction: TransactionContext,
        behavioral_profile: Optional[BehavioralProfile] = None,
        recent_transactions: Optional[List[Dict[str, Any]]] = None
    ) -> FraudDetectionResult:
        """
        Analyze a transaction for fraud risk using AI
        
        Args:
            transaction: Transaction context information
            behavioral_profile: User's behavioral profile for baseline comparison
            recent_transactions: Recent transactions for velocity analysis
            
        Returns:
            FraudDetectionResult with AI analysis and recommendations
        """
        start_time = datetime.now()
        
        try:
            self.logger.info(f"Analyzing transaction {transaction.transaction_id} for fraud")
            
            # Step 1: Velocity analysis
            velocity_risk = await self._analyze_velocity(transaction, recent_transactions)
            
            # Step 2: Behavioral analysis
            behavioral_risk = await self._analyze_behavioral_patterns(transaction, behavioral_profile)
            
            # Step 3: AI risk assessment
            ai_risk_result = await self._ai_risk_assessment(transaction, velocity_risk, behavioral_risk)
            
            # Step 4: Combine risk factors
            combined_result = self._combine_risk_factors(
                transaction, velocity_risk, behavioral_risk, ai_risk_result
            )
            
            # Step 5: Determine actions
            combined_result.recommended_action = self._determine_action(combined_result.fraud_score)
            
            # Calculate analysis time
            analysis_time = (datetime.now() - start_time).total_seconds() * 1000
            combined_result.analysis_time_ms = int(analysis_time)
            
            self.logger.info(
                f"Fraud analysis complete: {combined_result.fraud_score:.3f} "
                f"({combined_result.risk_level}) - {combined_result.recommended_action}"
            )
            
            return combined_result
            
        except Exception as e:
            self.logger.error(f"Error in fraud analysis: {str(e)}")
            
            # Return safe default on error
            return FraudDetectionResult(
                fraud_score=0.5,  # Medium risk when uncertain
                risk_level="MEDIUM",
                confidence_score=0.1,
                risk_factors=["ANALYSIS_ERROR"],
                risk_reasons=[f"Error during analysis: {str(e)}"],
                recommended_action="REVIEW",
                behavioral_anomalies=[],
                ai_reasoning="Analysis failed, manual review required",
                analysis_time_ms=int((datetime.now() - start_time).total_seconds() * 1000)
            )
    
    async def _analyze_velocity(
        self, 
        transaction: TransactionContext,
        recent_transactions: Optional[List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """Analyze transaction velocity patterns"""
        if not recent_transactions:
            return {
                'velocity_score': 0.0,
                'risk_factors': [],
                'analysis': "No recent transaction history available"
            }
        
        now = transaction.timestamp or datetime.now()
        
        # Analyze last 24 hours
        last_24h = [
            tx for tx in recent_transactions 
            if self._parse_timestamp(tx.get('timestamp')) > now - timedelta(hours=24)
        ]
        
        # Analyze last hour  
        last_1h = [
            tx for tx in recent_transactions
            if self._parse_timestamp(tx.get('timestamp')) > now - timedelta(hours=1)
        ]
        
        risk_factors = []
        velocity_score = 0.0
        
        # High frequency in short time
        if len(last_1h) >= 5:
            risk_factors.append("HIGH_FREQUENCY_1H")
            velocity_score += 0.4
        
        if len(last_24h) >= 20:
            risk_factors.append("HIGH_FREQUENCY_24H")
            velocity_score += 0.3
            
        # Large amounts in short time
        total_24h = sum(float(tx.get('amount', 0)) for tx in last_24h)
        if total_24h > 10000:  # $10k in 24h
            risk_factors.append("HIGH_AMOUNT_VELOCITY")
            velocity_score += 0.3
            
        # Multiple different merchants
        merchants_24h = set(tx.get('merchant_name', 'UNKNOWN') for tx in last_24h)
        if len(merchants_24h) >= 10:
            risk_factors.append("MULTIPLE_MERCHANTS")
            velocity_score += 0.2
            
        return {
            'velocity_score': min(velocity_score, 1.0),
            'risk_factors': risk_factors,
            'transactions_1h': len(last_1h),
            'transactions_24h': len(last_24h),
            'total_amount_24h': total_24h,
            'unique_merchants_24h': len(merchants_24h)
        }
    
    async def _analyze_behavioral_patterns(
        self,
        transaction: TransactionContext,
        behavioral_profile: Optional[BehavioralProfile]
    ) -> Dict[str, Any]:
        """Analyze behavioral deviation from user's normal patterns"""
        if not behavioral_profile:
            return {
                'behavioral_score': 0.1,  # Low risk if no profile
                'anomalies': [],
                'analysis': "No behavioral profile available"
            }
        
        anomalies = []
        behavioral_score = 0.0
        
        # Amount deviation
        if behavioral_profile.avg_transaction_amount:
            avg_amount = float(behavioral_profile.avg_transaction_amount)
            amount_ratio = transaction.amount / avg_amount
            
            if amount_ratio > 10:  # 10x normal amount
                anomalies.append("AMOUNT_SIGNIFICANTLY_HIGHER")
                behavioral_score += 0.3
            elif amount_ratio > 5:  # 5x normal amount
                anomalies.append("AMOUNT_MODERATELY_HIGHER")
                behavioral_score += 0.2
                
        # Time-based anomalies
        if transaction.timestamp and behavioral_profile.active_hours:
            hour = transaction.timestamp.hour
            active_hours = behavioral_profile.active_hours or []
            
            if hour not in active_hours:
                anomalies.append("UNUSUAL_TRANSACTION_TIME")
                behavioral_score += 0.2
                
        # Location anomalies
        if (transaction.location and 
            behavioral_profile.common_locations and 
            transaction.location not in behavioral_profile.common_locations):
            anomalies.append("UNUSUAL_LOCATION")
            behavioral_score += 0.3
            
        # Merchant anomalies
        if (transaction.merchant_name and 
            behavioral_profile.common_merchants and 
            transaction.merchant_name not in behavioral_profile.common_merchants):
            anomalies.append("NEW_MERCHANT")
            behavioral_score += 0.1
            
        # Trust score consideration
        trust_score = float(behavioral_profile.trust_score or 0.5)
        if trust_score < 0.3:
            anomalies.append("LOW_TRUST_SCORE")
            behavioral_score += 0.2
            
        return {
            'behavioral_score': min(behavioral_score, 1.0),
            'anomalies': anomalies,
            'trust_score': trust_score,
            'profile_completeness': float(behavioral_profile.profile_completeness or 0.0)
        }
    
    async def _ai_risk_assessment(
        self,
        transaction: TransactionContext,
        velocity_analysis: Dict[str, Any],
        behavioral_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use Gemini AI for comprehensive risk assessment"""
        
        prompt = self._create_fraud_detection_prompt(
            transaction, velocity_analysis, behavioral_analysis
        )
        
        try:
            # Get AI analysis
            ai_response = await self.ai_client.analyze_with_prompt(prompt)
            
            # Parse AI response
            risk_data = self._parse_ai_fraud_response(ai_response)
            
            return risk_data
            
        except Exception as e:
            self.logger.error(f"AI risk assessment failed: {str(e)}")
            
            return {
                'ai_fraud_score': 0.3,
                'ai_confidence': 0.1,
                'ai_reasoning': f"AI analysis failed: {str(e)}",
                'ai_risk_factors': ["AI_ANALYSIS_ERROR"]
            }
    
    def _create_fraud_detection_prompt(
        self,
        transaction: TransactionContext,
        velocity_analysis: Dict[str, Any],
        behavioral_analysis: Dict[str, Any]
    ) -> str:
        """Create comprehensive fraud detection prompt for Gemini AI"""
        
        return f"""You are an expert fraud detection AI analyst for a banking system. 
Analyze this transaction for potential fraud and provide a detailed risk assessment.

TRANSACTION DETAILS:
- Transaction ID: {transaction.transaction_id}
- User ID: {transaction.user_id}
- Amount: ${transaction.amount:,.2f}
- Transaction Type: {transaction.transaction_type}
- Merchant: {transaction.merchant_name or 'Unknown'}
- Location: {transaction.location or 'Unknown'}
- Timestamp: {transaction.timestamp or 'Current'}
- Payment Method: {transaction.payment_method or 'Unknown'}

VELOCITY ANALYSIS:
- Velocity Risk Score: {velocity_analysis.get('velocity_score', 0):.2f}
- Transactions in last 1h: {velocity_analysis.get('transactions_1h', 0)}
- Transactions in last 24h: {velocity_analysis.get('transactions_24h', 0)}
- Total amount in 24h: ${velocity_analysis.get('total_amount_24h', 0):,.2f}
- Velocity Risk Factors: {', '.join(velocity_analysis.get('risk_factors', []))}

BEHAVIORAL ANALYSIS:
- Behavioral Risk Score: {behavioral_analysis.get('behavioral_score', 0):.2f}
- Trust Score: {behavioral_analysis.get('trust_score', 0.5):.2f}
- Behavioral Anomalies: {', '.join(behavioral_analysis.get('anomalies', []))}
- Profile Completeness: {behavioral_analysis.get('profile_completeness', 0):.2f}

ANALYSIS REQUIRED:
1. Overall fraud risk assessment (0.0 to 1.0 scale)
2. Primary risk factors contributing to the score
3. Specific red flags or concerning patterns
4. Confidence level in your assessment
5. Recommended action (ALLOW, REVIEW, BLOCK)

RESPONSE FORMAT (JSON):
{{
    "fraud_score": 0.75,
    "confidence": 0.85,
    "primary_risk_factors": ["FACTOR1", "FACTOR2"],
    "red_flags": ["FLAG1", "FLAG2"],
    "reasoning": "Detailed explanation of the risk assessment",
    "recommended_action": "REVIEW",
    "additional_checks": ["CHECK1", "CHECK2"]
}}

GUIDELINES:
- Be conservative - err on the side of caution for potential fraud
- Consider the combination of velocity, behavioral, and contextual factors
- Fraud scores: 0.0-0.2=LOW, 0.2-0.5=MEDIUM, 0.5-0.8=HIGH, 0.8+=CRITICAL
- Factor in the user's trust score and behavioral profile completeness
- Consider if this could be legitimate activity (travel, emergency, etc.)
- Be specific about which factors contribute most to the risk score

Analyze this transaction and respond with ONLY the JSON object:"""

    def _parse_ai_fraud_response(self, ai_response: str) -> Dict[str, Any]:
        """Parse Gemini AI fraud assessment response"""
        try:
            # Try to extract JSON from response
            response_text = ai_response.strip()
            
            # Look for JSON object in response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_text = response_text[start_idx:end_idx]
                parsed = json.loads(json_text)
                
                return {
                    'ai_fraud_score': float(parsed.get('fraud_score', 0.5)),
                    'ai_confidence': float(parsed.get('confidence', 0.5)),
                    'ai_reasoning': str(parsed.get('reasoning', 'AI analysis completed')),
                    'ai_risk_factors': parsed.get('primary_risk_factors', []),
                    'ai_red_flags': parsed.get('red_flags', []),
                    'ai_recommended_action': parsed.get('recommended_action', 'REVIEW'),
                    'ai_additional_checks': parsed.get('additional_checks', [])
                }
            else:
                raise ValueError("No valid JSON found in AI response")
                
        except Exception as e:
            self.logger.error(f"Failed to parse AI response: {str(e)}")
            
            # Fallback analysis based on keywords
            response_lower = ai_response.lower()
            
            if any(word in response_lower for word in ['high risk', 'fraud', 'suspicious', 'block']):
                fraud_score = 0.8
            elif any(word in response_lower for word in ['medium', 'caution', 'review']):
                fraud_score = 0.5
            else:
                fraud_score = 0.2
                
            return {
                'ai_fraud_score': fraud_score,
                'ai_confidence': 0.3,
                'ai_reasoning': f"Fallback analysis: {ai_response[:200]}...",
                'ai_risk_factors': ['PARSING_ERROR'],
                'ai_red_flags': [],
                'ai_recommended_action': 'REVIEW'
            }
    
    def _combine_risk_factors(
        self,
        transaction: TransactionContext,
        velocity_analysis: Dict[str, Any],
        behavioral_analysis: Dict[str, Any],
        ai_analysis: Dict[str, Any]
    ) -> FraudDetectionResult:
        """Combine all risk factors into final fraud score"""
        
        # Weight the different components
        velocity_weight = 0.3
        behavioral_weight = 0.3
        ai_weight = 0.4
        
        # Calculate weighted fraud score
        velocity_score = velocity_analysis.get('velocity_score', 0.0)
        behavioral_score = behavioral_analysis.get('behavioral_score', 0.0)
        ai_score = ai_analysis.get('ai_fraud_score', 0.5)
        
        combined_fraud_score = (
            velocity_score * velocity_weight +
            behavioral_score * behavioral_weight +
            ai_score * ai_weight
        )
        
        # Determine risk level
        risk_level = self._determine_risk_level(combined_fraud_score)
        
        # Combine all risk factors
        all_risk_factors = []
        all_risk_factors.extend(velocity_analysis.get('risk_factors', []))
        all_risk_factors.extend(behavioral_analysis.get('anomalies', []))
        all_risk_factors.extend(ai_analysis.get('ai_risk_factors', []))
        
        # Combine risk reasons
        risk_reasons = []
        if velocity_analysis.get('risk_factors'):
            risk_reasons.append(f"Velocity: {', '.join(velocity_analysis['risk_factors'])}")
        if behavioral_analysis.get('anomalies'):
            risk_reasons.append(f"Behavioral: {', '.join(behavioral_analysis['anomalies'])}")
        if ai_analysis.get('ai_red_flags'):
            risk_reasons.append(f"AI Flags: {', '.join(ai_analysis['ai_red_flags'])}")
            
        return FraudDetectionResult(
            fraud_score=combined_fraud_score,
            risk_level=risk_level,
            confidence_score=ai_analysis.get('ai_confidence', 0.5),
            risk_factors=all_risk_factors,
            risk_reasons=risk_reasons,
            recommended_action="",  # Will be set later
            behavioral_anomalies=behavioral_analysis.get('anomalies', []),
            ai_reasoning=ai_analysis.get('ai_reasoning', ''),
            analysis_time_ms=0  # Will be set later
        )
    
    def _determine_risk_level(self, fraud_score: float) -> str:
        """Determine risk level based on fraud score"""
        if fraud_score >= self.risk_thresholds['CRITICAL']:
            return 'CRITICAL'
        elif fraud_score >= self.risk_thresholds['HIGH']:
            return 'HIGH'
        elif fraud_score >= self.risk_thresholds['MEDIUM']:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def _determine_action(self, fraud_score: float) -> str:
        """Determine recommended action based on fraud score"""
        if fraud_score >= self.auto_block_threshold:
            return 'BLOCK'
        elif fraud_score >= self.risk_thresholds['HIGH']:
            return 'REVIEW'
        else:
            return 'ALLOW'
    
    def _parse_timestamp(self, timestamp_str: Any) -> datetime:
        """Parse timestamp from various formats"""
        if isinstance(timestamp_str, datetime):
            return timestamp_str
        
        if isinstance(timestamp_str, str):
            try:
                return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            except:
                pass
        
        # Default to current time if parsing fails
        return datetime.now()
    
    async def update_behavioral_profile(
        self, 
        user_id: str, 
        transaction: TransactionContext
    ) -> BehavioralProfile:
        """Update user's behavioral profile with new transaction data"""
        # This would integrate with database to update behavioral profiles
        # For now, return a placeholder implementation
        
        self.logger.info(f"Updating behavioral profile for user {user_id}")
        
        # In a full implementation, this would:
        # 1. Fetch current behavioral profile
        # 2. Update patterns with new transaction data
        # 3. Save updated profile to database
        # 4. Return updated profile
        
        return BehavioralProfile(user_id=user_id)
    
    async def generate_fraud_rules(
        self, 
        historical_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Use AI to generate fraud detection rules from historical data"""
        
        prompt = f"""Based on historical transaction fraud data, generate effective fraud detection rules.

HISTORICAL DATA SUMMARY:
- Total transactions analyzed: {len(historical_data)}
- Sample transactions: {json.dumps(historical_data[:5], indent=2, default=str)}

TASK: Generate 5-7 effective fraud detection rules that would catch fraudulent patterns while minimizing false positives.

RESPONSE FORMAT (JSON):
{{
    "rules": [
        {{
            "name": "High Velocity Alert",
            "type": "VELOCITY",
            "conditions": {{"transactions_per_hour": 5}},
            "threshold": 0.7,
            "action": "ALERT"
        }}
    ]
}}

Generate rules focusing on velocity, amounts, timing, and behavioral patterns:"""
        
        try:
            ai_response = await self.ai_client.analyze_with_prompt(prompt)
            # Parse and return rules
            return self._parse_ai_rules_response(ai_response)
        except Exception as e:
            self.logger.error(f"Failed to generate AI rules: {str(e)}")
            return []
    
    def _parse_ai_rules_response(self, ai_response: str) -> List[Dict[str, Any]]:
        """Parse AI-generated fraud rules response"""
        try:
            # Extract JSON from response
            start_idx = ai_response.find('{')
            end_idx = ai_response.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_text = ai_response[start_idx:end_idx]
                parsed = json.loads(json_text)
                return parsed.get('rules', [])
        except:
            pass
        
        return []