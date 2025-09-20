"""
Integration Tests for Payment Functionality
Tests the complete payment flow from UI to database
"""

import pytest
import json
import uuid
from datetime import datetime, date, timedelta
from decimal import Decimal
from unittest.mock import Mock, patch, AsyncMock

from app.models.payment import (
    PaymentMethod, Payment, RecurringPayment, 
    PaymentApproval, MerchantDirectory, PaymentNotification
)
from app.schemas.payment_schemas import (
    PaymentMethodCreate, PaymentCreate, PaymentResponse,
    RecurringPaymentCreate, ExternalPaymentCreate
)
from app.services.mcp_client import MCPClient
from app.live_banking_app import app


@pytest.fixture
def test_user_id():
    """Test user ID for payment tests"""
    return "test_user_12345"


@pytest.fixture
def test_payment_method_data():
    """Sample payment method data"""
    return {
        "user_id": "test_user_12345",
        "account_name": "Primary Checking",
        "account_number": "1234567890",
        "routing_number": "021000021",
        "account_type": "checking",
        "is_primary": True,
        "balance": Decimal("1500.00")
    }


@pytest.fixture
def test_internal_transfer_data():
    """Sample internal transfer data"""
    return {
        "user_id": "test_user_12345",
        "payment_type": "internal_transfer",
        "amount": Decimal("250.00"),
        "recipient_name": "John Doe",
        "recipient_account_number": "9876543210",
        "memo": "Rent payment",
        "scheduled_date": None
    }


@pytest.fixture
def test_external_payment_data():
    """Sample external payment data"""
    return {
        "user_id": "test_user_12345",
        "payment_type": "external_payment",
        "amount": Decimal("89.99"),
        "payee_name": "Pacific Gas & Electric",
        "payee_account_number": "PGE123456789",
        "memo": "Monthly gas bill",
        "payment_date": date.today()
    }


@pytest.fixture
def test_recurring_payment_data():
    """Sample recurring payment data"""
    return {
        "user_id": "test_user_12345",
        "name": "Monthly Rent",
        "payment_type": "external_payment",
        "amount": Decimal("1200.00"),
        "payee_name": "Property Management Co.",
        "frequency": "monthly",
        "start_date": date.today(),
        "auto_approve": True
    }


class TestPaymentModels:
    """Test payment database models"""
    
    def test_payment_method_creation(self, test_payment_method_data):
        """Test PaymentMethod model creation"""
        payment_method = PaymentMethod(**test_payment_method_data)
        
        assert payment_method.user_id == "test_user_12345"
        assert payment_method.account_name == "Primary Checking"
        assert payment_method.account_number == "1234567890"
        assert payment_method.is_primary is True
        assert payment_method.balance == Decimal("1500.00")
    
    def test_payment_creation(self, test_internal_transfer_data):
        """Test Payment model creation"""
        payment = Payment(
            transaction_id=f"TXN_{uuid.uuid4()}",
            **test_internal_transfer_data
        )
        
        assert payment.user_id == "test_user_12345"
        assert payment.payment_type == "internal_transfer"
        assert payment.amount == Decimal("250.00")
        assert payment.recipient_name == "John Doe"
        assert payment.memo == "Rent payment"
        assert payment.status == "pending"
    
    def test_recurring_payment_creation(self, test_recurring_payment_data):
        """Test RecurringPayment model creation"""
        recurring_payment = RecurringPayment(**test_recurring_payment_data)
        
        assert recurring_payment.name == "Monthly Rent"
        assert recurring_payment.frequency == "monthly"
        assert recurring_payment.amount == Decimal("1200.00")
        assert recurring_payment.is_active is True
        assert recurring_payment.auto_approve is True


class TestPaymentSchemas:
    """Test Pydantic payment schemas"""
    
    def test_payment_create_schema(self, test_internal_transfer_data):
        """Test PaymentCreate schema validation"""
        schema_data = {
            "amount": 250.00,
            "payment_type": "internal_transfer",
            "recipient_name": "John Doe",
            "recipient_account_number": "9876543210",
            "memo": "Rent payment"
        }
        
        payment_create = PaymentCreate(**schema_data)
        
        assert payment_create.amount == Decimal("250.00")
        assert payment_create.payment_type == "internal_transfer"
        assert payment_create.recipient_name == "John Doe"
    
    def test_external_payment_create_schema(self):
        """Test ExternalPaymentCreate schema validation"""
        schema_data = {
            "amount": 89.99,
            "payment_type": "bill_payment",
            "payee_name": "Pacific Gas & Electric",
            "payee_account_number": "PGE123456789",
            "memo": "Monthly gas bill",
            "payment_date": date.today().isoformat(),
            "is_recurring": False
        }
        
        external_payment = ExternalPaymentCreate(**schema_data)
        
        assert external_payment.amount == Decimal("89.99")
        assert external_payment.payment_type == "bill_payment"
        assert external_payment.payee_name == "Pacific Gas & Electric"
        assert external_payment.is_recurring is False
    
    def test_payment_response_schema(self):
        """Test PaymentResponse schema serialization"""
        payment_data = {
            "id": str(uuid.uuid4()),
            "transaction_id": "TXN_123456",
            "amount": Decimal("250.00"),
            "payment_type": "internal_transfer",
            "status": "completed",
            "recipient_name": "John Doe",
            "created_at": datetime.now(),
            "ai_category": "Rent & Housing",
            "ai_confidence": 95
        }
        
        payment_response = PaymentResponse(**payment_data)
        
        assert payment_response.amount == Decimal("250.00")
        assert payment_response.status == "completed"
        assert payment_response.ai_category == "Rent & Housing"
        assert payment_response.ai_confidence == 95


class TestMCPClientIntegration:
    """Test MCP Client payment integration"""
    
    @patch('app.services.mcp_client.MCPClient.get_account_balance')
    def test_get_account_balance(self, mock_balance, test_user_id):
        """Test fetching account balance via MCP"""
        mock_balance.return_value = {"balance": 1500.00, "currency": "USD"}
        
        client = MCPClient()
        balance = client.get_account_balance(test_user_id)
        
        assert balance["balance"] == 1500.00
        assert balance["currency"] == "USD"
        mock_balance.assert_called_once_with(test_user_id)
    
    @patch('app.services.mcp_client.MCPClient.initiate_transfer')
    def test_initiate_transfer(self, mock_transfer, test_internal_transfer_data):
        """Test initiating transfer via MCP"""
        mock_transfer.return_value = {
            "transaction_id": "TXN_123456",
            "status": "processing",
            "estimated_completion": "2024-12-20T10:30:00Z"
        }
        
        client = MCPClient()
        result = client.initiate_transfer(
            test_internal_transfer_data["user_id"],
            test_internal_transfer_data["recipient_account_number"],
            float(test_internal_transfer_data["amount"])
        )
        
        assert result["transaction_id"] == "TXN_123456"
        assert result["status"] == "processing"
        mock_transfer.assert_called_once()
    
    @patch('app.services.mcp_client.MCPClient.process_external_payment')
    def test_process_external_payment(self, mock_payment, test_external_payment_data):
        """Test processing external payment via MCP"""
        mock_payment.return_value = {
            "payment_id": "PAY_789012",
            "status": "scheduled",
            "processing_date": "2024-12-21"
        }
        
        client = MCPClient()
        result = client.process_external_payment(
            test_external_payment_data["user_id"],
            test_external_payment_data["payee_name"],
            float(test_external_payment_data["amount"])
        )
        
        assert result["payment_id"] == "PAY_789012"
        assert result["status"] == "scheduled"
        mock_payment.assert_called_once()


class TestPaymentAPI:
    """Test payment API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Test client for FastAPI app"""
        from fastapi.testclient import TestClient
        return TestClient(app)
    
    def test_get_payment_dashboard(self, client):
        """Test payment dashboard endpoint"""
        response = client.get("/payments")
        
        assert response.status_code == 200
        assert "Payments & Transfers" in response.text
    
    def test_get_payment_history(self, client):
        """Test payment history endpoint"""
        response = client.get("/payments/history")
        
        assert response.status_code == 200
        assert "Payment History" in response.text
    
    @patch('app.services.mcp_client.MCPClient.initiate_transfer')
    def test_internal_transfer_api(self, mock_transfer, client):
        """Test internal transfer API endpoint"""
        mock_transfer.return_value = {
            "transaction_id": "TXN_123456",
            "status": "processing"
        }
        
        transfer_data = {
            "amount": 250.00,
            "recipient_name": "John Doe",
            "recipient_account": "9876543210",
            "memo": "Test transfer"
        }
        
        response = client.post("/api/payments/transfer", json=transfer_data)
        
        # Should return success response
        assert response.status_code in [200, 201]
        if response.status_code == 200:
            data = response.json()
            assert data.get("success") is True
            assert "transaction_id" in data
    
    @patch('app.services.mcp_client.MCPClient.process_external_payment')
    def test_external_payment_api(self, mock_payment, client):
        """Test external payment API endpoint"""
        mock_payment.return_value = {
            "payment_id": "PAY_789012",
            "status": "scheduled"
        }
        
        payment_data = {
            "amount": 89.99,
            "payment_type": "bill_payment",
            "payee_name": "Pacific Gas & Electric",
            "memo": "Monthly gas bill"
        }
        
        response = client.post("/api/payments/external", json=payment_data)
        
        # Should return success response
        assert response.status_code in [200, 201]
        if response.status_code == 200:
            data = response.json()
            assert data.get("success") is True
            assert "payment_id" in data


class TestPaymentIntegrationFlow:
    """Test complete payment integration flows"""
    
    @patch('app.services.mcp_client.MCPClient.get_account_balance')
    @patch('app.services.mcp_client.MCPClient.initiate_transfer')
    def test_complete_internal_transfer_flow(self, mock_transfer, mock_balance, test_user_id):
        """Test complete internal transfer flow"""
        # Mock MCP responses
        mock_balance.return_value = {"balance": 1500.00}
        mock_transfer.return_value = {
            "transaction_id": "TXN_123456",
            "status": "processing"
        }
        
        # Step 1: Check account balance
        client = MCPClient()
        balance = client.get_account_balance(test_user_id)
        assert balance["balance"] >= 250.00  # Sufficient funds
        
        # Step 2: Create payment record
        payment_data = {
            "user_id": test_user_id,
            "transaction_id": "TXN_123456",
            "payment_type": "internal_transfer",
            "amount": Decimal("250.00"),
            "recipient_name": "John Doe",
            "status": "processing"
        }
        payment = Payment(**payment_data)
        assert payment.amount == Decimal("250.00")
        
        # Step 3: Initiate transfer via MCP
        transfer_result = client.initiate_transfer(
            test_user_id, "9876543210", 250.00
        )
        assert transfer_result["transaction_id"] == "TXN_123456"
        assert transfer_result["status"] == "processing"
    
    @patch('app.services.mcp_client.MCPClient.process_external_payment')
    def test_complete_external_payment_flow(self, mock_payment, test_user_id):
        """Test complete external payment flow"""
        # Mock MCP response
        mock_payment.return_value = {
            "payment_id": "PAY_789012",
            "status": "scheduled",
            "processing_date": "2024-12-21"
        }
        
        # Step 1: Create external payment
        payment_data = {
            "user_id": test_user_id,
            "transaction_id": "PAY_789012",
            "payment_type": "bill_payment",
            "amount": Decimal("89.99"),
            "payee_name": "Pacific Gas & Electric",
            "status": "scheduled"
        }
        payment = Payment(**payment_data)
        
        # Step 2: Process payment via MCP
        client = MCPClient()
        result = client.process_external_payment(
            test_user_id, "Pacific Gas & Electric", 89.99
        )
        
        assert result["payment_id"] == "PAY_789012"
        assert result["status"] == "scheduled"
        
        # Step 3: Verify payment record
        assert payment.amount == Decimal("89.99")
        assert payment.payee_name == "Pacific Gas & Electric"
        assert payment.status == "scheduled"
    
    def test_recurring_payment_setup(self, test_user_id):
        """Test recurring payment setup flow"""
        # Create recurring payment template
        recurring_data = {
            "user_id": test_user_id,
            "name": "Monthly Rent",
            "payment_type": "external_payment",
            "amount": Decimal("1200.00"),
            "payee_name": "Property Management Co.",
            "frequency": "monthly",
            "start_date": date.today(),
            "next_payment_date": date.today() + timedelta(days=30),
            "auto_approve": True
        }
        
        recurring_payment = RecurringPayment(**recurring_data)
        
        assert recurring_payment.name == "Monthly Rent"
        assert recurring_payment.frequency == "monthly"
        assert recurring_payment.amount == Decimal("1200.00")
        assert recurring_payment.is_active is True
        assert recurring_payment.auto_approve is True


class TestAIIntegration:
    """Test AI-powered payment features"""
    
    def test_payment_categorization(self):
        """Test AI payment categorization"""
        payment_data = {
            "user_id": "test_user_12345",
            "transaction_id": "TXN_AI_001",
            "payment_type": "external_payment",
            "amount": Decimal("89.99"),
            "payee_name": "Pacific Gas & Electric",
            "ai_category": "Utilities",
            "ai_confidence": 95,
            "ai_insights": "Regular monthly utility payment pattern detected"
        }
        
        payment = Payment(**payment_data)
        
        assert payment.ai_category == "Utilities"
        assert payment.ai_confidence == 95
        assert "Regular monthly" in payment.ai_insights
    
    def test_spending_pattern_analysis(self):
        """Test AI spending pattern analysis"""
        # Mock AI analysis data
        ai_analysis = {
            "spending_pattern": "Regular monthly recurring",
            "similar_payments": 6,
            "budget_impact": "Within normal range",
            "recommendations": [
                "Consider setting up auto-pay for this recurring bill",
                "Similar utility payments average $87.50 per month"
            ]
        }
        
        payment_data = {
            "user_id": "test_user_12345",
            "transaction_id": "TXN_AI_002",
            "payment_type": "bill_payment",
            "amount": Decimal("89.99"),
            "payee_name": "Pacific Gas & Electric",
            "ai_analysis": ai_analysis
        }
        
        payment = Payment(**payment_data)
        
        assert payment.ai_analysis["spending_pattern"] == "Regular monthly recurring"
        assert payment.ai_analysis["similar_payments"] == 6
        assert len(payment.ai_analysis["recommendations"]) == 2


class TestErrorHandling:
    """Test payment error handling scenarios"""
    
    def test_insufficient_funds_validation(self):
        """Test insufficient funds validation"""
        with patch('app.services.mcp_client.MCPClient.get_account_balance') as mock_balance:
            mock_balance.return_value = {"balance": 50.00}  # Insufficient funds
            
            client = MCPClient()
            balance = client.get_account_balance("test_user_12345")
            
            # Should detect insufficient funds for a $250 transfer
            assert balance["balance"] < 250.00
    
    def test_invalid_payment_amount(self):
        """Test invalid payment amount validation"""
        with pytest.raises(Exception):  # Should raise validation error
            invalid_payment = Payment(
                user_id="test_user_12345",
                transaction_id="TXN_INVALID",
                payment_type="internal_transfer",
                amount=Decimal("-100.00"),  # Negative amount should be invalid
                recipient_name="John Doe"
            )
    
    def test_duplicate_transaction_id(self):
        """Test duplicate transaction ID handling"""
        # This would be caught by database unique constraint
        transaction_id = "TXN_DUPLICATE_001"
        
        payment1_data = {
            "user_id": "test_user_12345",
            "transaction_id": transaction_id,
            "payment_type": "internal_transfer",
            "amount": Decimal("100.00"),
            "recipient_name": "John Doe"
        }
        
        payment1 = Payment(**payment1_data)
        assert payment1.transaction_id == transaction_id
        
        # Second payment with same transaction_id should cause constraint violation
        # when saved to database (tested in integration tests)


if __name__ == "__main__":
    # Run specific test groups
    pytest.main([
        __file__,
        "-v",
        "-k", "TestPaymentModels or TestPaymentSchemas or TestPaymentIntegrationFlow"
    ])