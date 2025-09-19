#!/usr/bin/env python3
"""
Live AI Banking Web Application
Integrates with live MCP server and AI agent services
"""
import asyncio
from fastapi import FastAPI, Request, Form, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
import aiohttp
import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Live service endpoints (from ENDPOINTS.md)
MCP_SERVER_URL = "http://34.29.142.69"
AI_AGENT_URL = "http://34.46.157.136"
BANK_FRONTEND_URL = "http://34.44.90.53"

app = FastAPI(title="Live AI Banking Platform", version="2.0.0")

# Add session middleware for authentication
app.add_middleware(
    SessionMiddleware,
    secret_key="your-secret-key-change-in-production-2024",
    max_age=3600
)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Templates
templates = Jinja2Templates(directory="app/templates")

class LiveBankingClient:
    """Client for interacting with live banking services"""
    
    def __init__(self):
        self.mcp_url = MCP_SERVER_URL
        self.ai_url = AI_AGENT_URL
        
    async def make_request(self, url: str, method: str = "GET", data: Dict = None) -> Dict[str, Any]:
        """Make HTTP request with error handling"""
        async with aiohttp.ClientSession() as session:
            try:
                if method.upper() == "GET":
                    async with session.get(url) as resp:
                        return await resp.json()
                else:
                    async with session.post(url, json=data) as resp:
                        return await resp.json()
            except Exception as e:
                logger.error(f"Request failed to {url}: {e}")
                return {"error": str(e), "success": False}
    
    async def health_check(self) -> Dict[str, Any]:
        """Check health of all services"""
        mcp_health = await self.make_request(f"{self.mcp_url}/health")
        ai_health = await self.make_request(f"{self.ai_url}/health")
        
        return {
            "mcp_server": mcp_health.get("status") == "healthy",
            "ai_agent": ai_health.get("status") == "healthy",
            "bank_services": mcp_health.get("bank_services", {}),
            "ai_capabilities": ai_health.get("capabilities", [])
        }
    
    async def get_user_data(self, username: str) -> Dict[str, Any]:
        """Get user data from MCP server"""
        return await self.make_request(
            f"{self.mcp_url}/mcp/banking/user-data",
            "POST", 
            {"username": username, "account_id": "1234567890"}
        )
    
    async def get_ai_analysis(self, username: str, analysis_type: str = "full") -> Dict[str, Any]:
        """Get AI analysis from AI agent"""
        endpoint_map = {
            "categorize": "/agent/categorize",
            "analyze": "/agent/analyze", 
            "budget": "/agent/budget",
            "full": "/agent/full-analysis"
        }
        
        endpoint = endpoint_map.get(analysis_type, "/agent/full-analysis")
        return await self.make_request(
            f"{self.ai_url}{endpoint}",
            "POST",
            {"username": username, "limit": 50}
        )

# Global client instance
banking_client = LiveBankingClient()

# WebSocket Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except:
                # Connection might be closed
                pass

manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Root endpoint - show login or redirect to dashboard"""
    user = request.session.get("user")
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    
    return templates.TemplateResponse("simple_login.html", {
        "request": request,
        "bank_frontend_url": BANK_FRONTEND_URL
    })

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Login page"""
    return templates.TemplateResponse("simple_login.html", {
        "request": request,
        "bank_frontend_url": BANK_FRONTEND_URL
    })

@app.post("/login")
async def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    """Handle login submission"""
    # For demo purposes, accept any username/password combination
    # In production, this would validate against the actual Bank of Anthos auth
    
    if username and password:
        # Store user session
        request.session["user"] = {
            "username": username,
            "login_time": datetime.now().isoformat()
        }
        
        return RedirectResponse(url="/dashboard", status_code=302)
    else:
        return templates.TemplateResponse("simple_login.html", {
            "request": request,
            "error": "Please enter username and password",
            "bank_frontend_url": BANK_FRONTEND_URL
        })

@app.get("/logout")
async def logout(request: Request):
    """Logout user"""
    request.session.clear()
    return RedirectResponse(url="/login", status_code=302)

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard with live data integration"""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    username = user["username"]
    
    try:
        # Get data from live services in parallel
        health_task = banking_client.health_check()
        user_data_task = banking_client.get_user_data(username)
        ai_analysis_task = banking_client.get_ai_analysis(username, "full")
        
        health_status, user_data, ai_analysis = await asyncio.gather(
            health_task, user_data_task, ai_analysis_task
        )
        
        # Prepare dashboard data with fallbacks
        dashboard_data = {
            "request": request,
            "user": user,
            "username": username,
            
            # Service status
            "mcp_status": "connected" if health_status.get("mcp_server") else "error",
            "ai_status": "active" if health_status.get("ai_agent") else "error",
            "bank_services": health_status.get("bank_services", {}),
            
            # User financial data (from MCP)
            "user_data": user_data.get("data", {}),
            "balance": user_data.get("data", {}).get("balance") or 0,
            "accounts": user_data.get("data", {}).get("accounts", []),
            "contacts": user_data.get("data", {}).get("contacts", []),
            
            # AI analysis data
            "ai_analysis": ai_analysis.get("analysis", {}),
            "ai_insights": ai_analysis.get("analysis", {}).get("spending_insights", []),
            "budget_recommendations": ai_analysis.get("analysis", {}).get("budget_recommendations", []),
            "categorized_transactions": ai_analysis.get("analysis", {}).get("categorized_transactions", []),
            
            # Processing metadata
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "ai_processing_time": ai_analysis.get("processing_time", 0),
        }
        
        return templates.TemplateResponse("dashboard/live_dashboard.html", dashboard_data)
        
    except Exception as e:
        logger.error(f"Dashboard error for {username}: {e}")
        
        # Fallback dashboard
        return templates.TemplateResponse("dashboard/live_dashboard.html", {
            "request": request,
            "user": user,
            "username": username,
            "error": f"Unable to load live data: {str(e)}",
            "mcp_status": "error",
            "ai_status": "error",
            "balance": 0,
            "accounts": [],
            "contacts": [],
            "ai_insights": [],
            "budget_recommendations": [],
            "categorized_transactions": [],
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

@app.get("/ai-demo", response_class=HTMLResponse)
async def ai_demo(request: Request):
    """AI capabilities demonstration"""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    username = user["username"]
    
    # Get AI capabilities
    capabilities = await banking_client.make_request(f"{AI_AGENT_URL}/agent/capabilities")
    
    # Test all AI endpoints
    ai_results = {}
    for analysis_type in ["categorize", "analyze", "budget", "full"]:
        result = await banking_client.get_ai_analysis(username, analysis_type)
        ai_results[analysis_type] = result
    
        return templates.TemplateResponse("ai_demo.html", {
            "request": request,
            "user": user,
            "username": username,
            "capabilities": capabilities,
            "ai_results": ai_results,
            "ai_agent_url": AI_AGENT_URL
        })

@app.get("/analytics", response_class=HTMLResponse)
async def analytics_dashboard(request: Request):
    """Advanced Analytics Dashboard"""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    username = user["username"]
    
    try:
        # Get comprehensive data for analytics
        health_task = banking_client.health_check()
        user_data_task = banking_client.get_user_data(username)
        ai_analysis_task = banking_client.get_ai_analysis(username, "full")
        
        health_status, user_data, ai_analysis = await asyncio.gather(
            health_task, user_data_task, ai_analysis_task
        )
        
        # Generate mock analytics data for demonstration
        analytics_data = await generate_analytics_data(username, user_data, ai_analysis)
        
        return templates.TemplateResponse("analytics/overview.html", {
            "request": request,
            "user": user,
            "username": username,
            "analytics": analytics_data,
            "health_status": health_status,
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        
    except Exception as e:
        logger.error(f"Analytics dashboard error for {username}: {e}")
        
        # Fallback with basic analytics
        fallback_analytics = await generate_fallback_analytics(username)
        
        return templates.TemplateResponse("analytics/overview.html", {
            "request": request,
            "user": user,
            "username": username,
            "analytics": fallback_analytics,
            "error": f"Limited analytics data available: {str(e)}",
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

async def generate_analytics_data(username: str, user_data: Dict, ai_analysis: Dict) -> Dict[str, Any]:
    """Generate comprehensive analytics data"""
    import random
    from datetime import datetime, timedelta
    
    # Mock spending trend data (last 12 months)
    spending_trends = []
    base_date = datetime.now() - timedelta(days=365)
    for i in range(12):
        month_date = base_date + timedelta(days=30 * i)
        spending_trends.append({
            "month": month_date.strftime("%b %Y"),
            "spending": random.randint(800, 2500),
            "income": random.randint(2000, 4000),
            "savings": random.randint(200, 800)
        })
    
    # Category breakdown (current month)
    categories = [
        {"name": "Food & Dining", "amount": random.randint(200, 600), "color": "#FF6384"},
        {"name": "Groceries", "amount": random.randint(150, 400), "color": "#36A2EB"},
        {"name": "Transportation", "amount": random.randint(100, 300), "color": "#FFCE56"},
        {"name": "Shopping", "amount": random.randint(100, 500), "color": "#4BC0C0"},
        {"name": "Utilities", "amount": random.randint(150, 250), "color": "#9966FF"},
        {"name": "Entertainment", "amount": random.randint(50, 200), "color": "#FF9F40"}
    ]
    
    # Budget vs Actual
    budget_data = [
        {"category": "Food & Dining", "budget": 500, "actual": random.randint(400, 600), "variance": 0},
        {"category": "Transportation", "budget": 200, "actual": random.randint(150, 250), "variance": 0},
        {"category": "Shopping", "budget": 300, "actual": random.randint(250, 400), "variance": 0},
        {"category": "Utilities", "budget": 200, "actual": random.randint(180, 220), "variance": 0}
    ]
    
    # Calculate variances
    for item in budget_data:
        item["variance"] = ((item["actual"] - item["budget"]) / item["budget"]) * 100
    
    # Financial goals
    goals = [
        {"name": "Emergency Fund", "target": 5000, "current": random.randint(2000, 4500), "deadline": "Dec 2025"},
        {"name": "Vacation Savings", "target": 2000, "current": random.randint(500, 1800), "deadline": "Jun 2025"},
        {"name": "Investment Fund", "target": 10000, "current": random.randint(3000, 8000), "deadline": "Dec 2026"}
    ]
    
    # Add progress percentages
    for goal in goals:
        goal["progress"] = (goal["current"] / goal["target"]) * 100
    
    return {
        "spending_trends": spending_trends,
        "category_breakdown": categories,
        "budget_vs_actual": budget_data,
        "financial_goals": goals,
        "total_spending_this_month": sum(cat["amount"] for cat in categories),
        "total_budget": sum(item["budget"] for item in budget_data),
        "savings_rate": random.randint(15, 35),  # Percentage
        "financial_score": random.randint(650, 850),  # Credit score style
        "month_over_month": generate_mom_comparison()
    }

async def generate_fallback_analytics(username: str) -> Dict[str, Any]:
    """Generate fallback analytics when live data unavailable"""
    return {
        "spending_trends": [{"month": "Current", "spending": 0, "income": 0, "savings": 0}],
        "category_breakdown": [],
        "budget_vs_actual": [],
        "financial_goals": [],
        "total_spending_this_month": 0,
        "total_budget": 0,
        "savings_rate": 0,
        "financial_score": 700,
        "month_over_month": {"spending_change": 0, "income_change": 0, "savings_change": 0}
    }

def generate_mom_comparison() -> Dict[str, Any]:
    """Generate month-over-month comparison data"""
    import random
    
    # Previous month vs current month comparisons
    spending_change = random.randint(-20, 15)  # -20% to +15%
    income_change = random.randint(-5, 10)     # -5% to +10% 
    savings_change = random.randint(-30, 50)   # -30% to +50%
    
    return {
        "spending_change": spending_change,
        "income_change": income_change, 
        "savings_change": savings_change,
        "spending_trend": "up" if spending_change > 0 else "down" if spending_change < 0 else "stable",
        "income_trend": "up" if income_change > 0 else "down" if income_change < 0 else "stable",
        "savings_trend": "up" if savings_change > 0 else "down" if savings_change < 0 else "stable"
    }

@app.get("/health")
async def health_check():
    """Health check for the web application"""
    health_status = await banking_client.health_check()
    
    return {
        "status": "healthy",
        "service": "live-ai-banking-webapp",
        "timestamp": datetime.now().isoformat(),
        "dependencies": health_status
    }

@app.post("/api/ai-chat")
async def ai_chat(request: Request, question: str = Form(...)):
    """AI Chat endpoint for financial questions"""
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    username = user["username"]
    
    try:
        # Get user context for better AI responses
        user_data = await banking_client.get_user_data(username)
        
        # Construct AI prompt with context
        prompt = f"""You are a helpful financial AI assistant for a banking app. 
User: {username}
Balance: ${user_data.get('data', {}).get('balance', 0)}
Question: {question}

Provide a helpful, concise financial response. If the question is about spending, budgeting, or financial advice, be specific and actionable. Keep responses under 200 words."""
        
        # Use the AI agent for responses
        response = await banking_client.make_request(
            f"{AI_AGENT_URL}/agent/chat",
            "POST",
            {"prompt": prompt, "username": username}
        )
        
        # Fallback to a simple response if AI chat isn't available
        if not response.get("success"):
            ai_response = f"I'm an AI financial assistant. Regarding '{question}' - I'd be happy to help with financial advice, budgeting tips, or spending analysis. However, I need more specific information to provide detailed guidance. You can also check your AI Demo page for comprehensive financial insights!"
        else:
            ai_response = response.get("response", "I'm here to help with your financial questions!")
        
        return {
            "success": True,
            "response": ai_response,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"AI Chat error: {e}")
        return {
            "success": True,
            "response": f"I'm your AI financial assistant! While I'm having some technical difficulties right now, I'd love to help with questions about budgeting, spending analysis, or financial planning. Try asking about your account balance, spending patterns, or budget recommendations!",
            "timestamp": datetime.now().isoformat()
        }

@app.get("/api/status")
async def api_status():
    """Detailed API status"""
    health_status = await banking_client.health_check()
    
    return {
        "app_status": "running",
        "live_services": {
            "mcp_server": {
                "url": MCP_SERVER_URL,
                "status": "healthy" if health_status.get("mcp_server") else "error"
            },
            "ai_agent": {
                "url": AI_AGENT_URL, 
                "status": "healthy" if health_status.get("ai_agent") else "error"
            },
            "bank_frontend": {
                "url": BANK_FRONTEND_URL,
                "status": "available"
            }
        },
        "capabilities": health_status.get("ai_capabilities", []),
        "bank_services": health_status.get("bank_services", {}),
        "timestamp": datetime.now().isoformat()
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket)
    
    try:
        # Send initial connection message
        await manager.send_personal_message(
            json.dumps({
                "type": "connection",
                "message": "Connected to live AI banking updates",
                "timestamp": datetime.now().isoformat()
            }), 
            websocket
        )
        
        # Send periodic health updates
        while True:
            try:
                # Get current health status
                health_status = await banking_client.health_check()
                
                # Send health update
                await manager.send_personal_message(
                    json.dumps({
                        "type": "health_update",
                        "data": {
                            "mcp_server": health_status.get("mcp_server"),
                            "ai_agent": health_status.get("ai_agent"),
                            "timestamp": datetime.now().isoformat()
                        }
                    }),
                    websocket
                )
                
                # Wait 30 seconds before next update
                await asyncio.sleep(30)
                
            except Exception as e:
                logger.error(f"Error in WebSocket loop: {e}")
                break
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

@app.post("/api/broadcast")
async def broadcast_message(message: str = Form(...)):
    """Broadcast a message to all connected WebSocket clients"""
    await manager.broadcast({
        "type": "notification",
        "message": message,
        "timestamp": datetime.now().isoformat()
    })
    
    return {"success": True, "message": "Message broadcasted"}

@app.post("/api/generate-report")
async def generate_report(request: Request, report_type: str = Form(...), date_range: str = Form(...)):
    """Generate custom financial reports"""
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    username = user["username"]
    
    try:
        # Generate report data based on parameters
        report_data = await generate_custom_report(username, report_type, date_range)
        
        # Create CSV content
        csv_content = create_csv_report(report_data, report_type)
        
        return {
            "success": True,
            "report_type": report_type,
            "date_range": date_range,
            "csv_data": csv_content,
            "filename": f"{username}_{report_type}_report_{datetime.now().strftime('%Y%m%d')}.csv",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Report generation error: {e}")
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

async def generate_custom_report(username: str, report_type: str, date_range: str) -> Dict[str, Any]:
    """Generate custom report data"""
    import random
    from datetime import datetime, timedelta
    
    # Mock data generation based on report type
    if report_type == "spending_summary":
        return {
            "categories": [
                {"category": "Food & Dining", "amount": random.randint(200, 600), "transactions": random.randint(15, 40)},
                {"category": "Groceries", "amount": random.randint(150, 400), "transactions": random.randint(8, 20)},
                {"category": "Transportation", "amount": random.randint(100, 300), "transactions": random.randint(5, 15)},
                {"category": "Shopping", "amount": random.randint(100, 500), "transactions": random.randint(3, 12)},
                {"category": "Utilities", "amount": random.randint(150, 250), "transactions": random.randint(2, 8)}
            ]
        }
    elif report_type == "income_analysis":
        return {
            "income_sources": [
                {"source": "Salary", "amount": random.randint(2500, 4000), "frequency": "Monthly"},
                {"source": "Freelance", "amount": random.randint(200, 800), "frequency": "Variable"},
                {"source": "Investments", "amount": random.randint(50, 300), "frequency": "Monthly"}
            ]
        }
    else:  # budget_performance
        return {
            "budget_items": [
                {"category": "Food & Dining", "budget": 500, "actual": random.randint(400, 600), "variance": 0},
                {"category": "Transportation", "budget": 200, "actual": random.randint(150, 250), "variance": 0},
                {"category": "Shopping", "budget": 300, "actual": random.randint(250, 400), "variance": 0},
                {"category": "Utilities", "budget": 200, "actual": random.randint(180, 220), "variance": 0}
            ]
        }

def create_csv_report(data: Dict[str, Any], report_type: str) -> str:
    """Create CSV content from report data"""
    import io
    import csv
    
    output = io.StringIO()
    
    if report_type == "spending_summary":
        writer = csv.writer(output)
        writer.writerow(["Category", "Amount", "Transactions", "Avg per Transaction"])
        for item in data["categories"]:
            avg_txn = item["amount"] / item["transactions"] if item["transactions"] > 0 else 0
            writer.writerow([item["category"], f"${item['amount']:.2f}", item["transactions"], f"${avg_txn:.2f}"])
    
    elif report_type == "income_analysis":
        writer = csv.writer(output)
        writer.writerow(["Source", "Amount", "Frequency"])
        for item in data["income_sources"]:
            writer.writerow([item["source"], f"${item['amount']:.2f}", item["frequency"]])
    
    else:  # budget_performance
        writer = csv.writer(output)
        writer.writerow(["Category", "Budget", "Actual", "Variance", "Variance %"])
        for item in data["budget_items"]:
            variance = item["actual"] - item["budget"]
            variance_pct = (variance / item["budget"]) * 100 if item["budget"] > 0 else 0
            writer.writerow([item["category"], f"${item['budget']:.2f}", f"${item['actual']:.2f}", 
                           f"${variance:.2f}", f"{variance_pct:.1f}%"])
    
        return output.getvalue()

# Phase 3.2: Predictive Analytics Features

@app.get("/predictions", response_class=HTMLResponse)
async def predictions_dashboard(request: Request):
    """Predictive Analytics Dashboard - Phase 3.2"""
    user = request.session.get("user")
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    username = user["username"]
    
    try:
        # Get comprehensive data for predictive analytics
        health_task = banking_client.health_check()
        user_data_task = banking_client.get_user_data(username)
        ai_analysis_task = banking_client.get_ai_analysis(username, "full")
        
        health_status, user_data, ai_analysis = await asyncio.gather(
            health_task, user_data_task, ai_analysis_task
        )
        
        # Generate predictive analytics data
        predictions_data = await generate_predictive_analytics(username, user_data, ai_analysis)
        
        return templates.TemplateResponse("predictions/dashboard.html", {
            "request": request,
            "user": user,
            "username": username,
            "predictions": predictions_data,
            "health_status": health_status,
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        
    except Exception as e:
        logger.error(f"Predictions dashboard error for {username}: {e}")
        
        # Fallback with basic predictions
        fallback_predictions = await generate_fallback_predictions(username)
        
        return templates.TemplateResponse("predictions/dashboard.html", {
            "request": request,
            "user": user,
            "username": username,
            "predictions": fallback_predictions,
            "error": f"Limited predictive data available: {str(e)}",
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

async def generate_predictive_analytics(username: str, user_data: Dict, ai_analysis: Dict) -> Dict[str, Any]:
    """Generate comprehensive predictive analytics data using AI"""
    import random
    from datetime import datetime, timedelta
    
    # Get AI-powered predictions from our agent
    try:
        ai_predictions = await banking_client.make_request(
            f"{AI_AGENT_URL}/agent/predict",
            "POST",
            {
                "username": username,
                "historical_data": user_data.get("data", {}),
                "analysis_context": ai_analysis.get("analysis", {}),
                "prediction_types": ["spending_forecast", "budget_optimization", "anomaly_detection"]
            }
        )
    except Exception as e:
        logger.warning(f"AI predictions unavailable, using fallback: {e}")
        ai_predictions = {"success": False}
    
    # Monthly Spending Forecasts (next 3 months)
    current_date = datetime.now()
    spending_forecasts = []
    
    # Historical baseline (simulate with random data influenced by trends)
    historical_avg = random.randint(1200, 2200)
    seasonal_factor = [1.1, 0.95, 1.05]  # Holiday, post-holiday, spring
    
    for i in range(3):
        forecast_date = current_date + timedelta(days=30 * (i + 1))
        
        # Apply seasonal adjustments and trends
        base_forecast = historical_avg * seasonal_factor[i]
        confidence_variance = random.randint(50, 150)
        
        forecast = {
            "month": forecast_date.strftime("%b %Y"),
            "predicted_spending": int(base_forecast),
            "confidence_low": int(base_forecast - confidence_variance),
            "confidence_high": int(base_forecast + confidence_variance),
            "confidence_level": random.randint(75, 95),
            "key_drivers": [
                f"Historical {forecast_date.strftime('%B')} patterns",
                "Seasonal spending trends", 
                "Recent transaction velocity"
            ],
            "category_breakdown": {
                "Food & Dining": int(base_forecast * 0.25),
                "Groceries": int(base_forecast * 0.20),
                "Transportation": int(base_forecast * 0.15),
                "Shopping": int(base_forecast * 0.20),
                "Utilities": int(base_forecast * 0.12),
                "Other": int(base_forecast * 0.08)
            }
        }
        spending_forecasts.append(forecast)
    
    # Budget Optimization Suggestions
    budget_optimizations = [
        {
            "category": "Food & Dining", 
            "current_budget": 500,
            "predicted_need": spending_forecasts[0]["category_breakdown"]["Food & Dining"],
            "optimization": "Consider meal planning to reduce dining out by 15%",
            "potential_savings": random.randint(50, 100),
            "difficulty": "Easy"
        },
        {
            "category": "Transportation",
            "current_budget": 200,
            "predicted_need": spending_forecasts[0]["category_breakdown"]["Transportation"],
            "optimization": "Optimize routes and consider carpooling options",
            "potential_savings": random.randint(25, 60),
            "difficulty": "Medium"
        },
        {
            "category": "Shopping",
            "current_budget": 300,
            "predicted_need": spending_forecasts[0]["category_breakdown"]["Shopping"],
            "optimization": "Wait for seasonal sales and use price comparison apps",
            "potential_savings": random.randint(40, 90),
            "difficulty": "Easy"
        }
    ]
    
    # Calculate optimization impact
    for opt in budget_optimizations:
        opt["variance"] = opt["predicted_need"] - opt["current_budget"]
        opt["optimized_budget"] = opt["predicted_need"] - opt["potential_savings"]
    
    # Anomaly Detection Patterns
    anomaly_patterns = [
        {
            "pattern_type": "Unusual Large Transaction",
            "threshold": "$500+",
            "description": "Transactions significantly above your typical spending",
            "last_detected": (datetime.now() - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d"),
            "frequency": "2-3 times per month",
            "action": "Review and categorize these transactions"
        },
        {
            "pattern_type": "Weekend Spending Spike",
            "threshold": "150% of weekday average",
            "description": "Higher spending patterns during weekends",
            "last_detected": (datetime.now() - timedelta(days=random.randint(1, 7))).strftime("%Y-%m-%d"),
            "frequency": "Most weekends",
            "action": "Consider weekend budget planning"
        },
        {
            "pattern_type": "Monthly Cycle Pattern",
            "threshold": "End-of-month surge",
            "description": "Higher spending in final week of each month",
            "last_detected": (datetime.now() - timedelta(days=random.randint(1, 15))).strftime("%Y-%m-%d"),
            "frequency": "Monthly pattern",
            "action": "Distribute spending more evenly throughout the month"
        }
    ]
    
    # Financial Health Score with AI Insights
    health_factors = {
        "spending_consistency": random.randint(70, 90),
        "budget_adherence": random.randint(65, 85), 
        "savings_rate": random.randint(15, 35),
        "debt_to_income": random.randint(80, 95),  # Higher is better (less debt)
        "emergency_fund": random.randint(40, 80)
    }
    
    overall_score = sum(health_factors.values()) / len(health_factors)
    
    # Determine score category and recommendations
    if overall_score >= 85:
        score_category = "Excellent"
        score_color = "green"
        recommendations = ["Maintain current financial habits", "Consider increasing investment contributions", "Explore advanced savings strategies"]
    elif overall_score >= 70:
        score_category = "Good"
        score_color = "blue"
        recommendations = ["Focus on consistent budgeting", "Build emergency fund to 6 months expenses", "Reduce discretionary spending by 10%"]
    elif overall_score >= 55:
        score_category = "Fair"
        score_color = "yellow"
        recommendations = ["Create and stick to a detailed budget", "Address high-spending categories", "Build emergency savings immediately"]
    else:
        score_category = "Needs Improvement"
        score_color = "red"
        recommendations = ["Urgent: Create spending plan", "Identify and eliminate unnecessary expenses", "Consider financial counseling"]
    
    return {
        "spending_forecasts": spending_forecasts,
        "budget_optimizations": budget_optimizations,
        "anomaly_patterns": anomaly_patterns,
        "financial_health": {
            "overall_score": int(overall_score),
            "category": score_category,
            "color": score_color,
            "factors": health_factors,
            "recommendations": recommendations
        },
        "forecast_summary": {
            "next_month_total": spending_forecasts[0]["predicted_spending"],
            "three_month_total": sum(f["predicted_spending"] for f in spending_forecasts),
            "potential_savings": sum(opt["potential_savings"] for opt in budget_optimizations),
            "confidence_avg": sum(f["confidence_level"] for f in spending_forecasts) / len(spending_forecasts)
        },
        "ai_insights": ai_predictions.get("insights", [
            "Spending patterns show consistency with minor seasonal variations",
            "Budget optimization could save 12-18% monthly", 
            "Consider automating savings to reach financial goals faster"
        ])
    }

async def generate_fallback_predictions(username: str) -> Dict[str, Any]:
    """Generate fallback predictions when live AI unavailable"""
    return {
        "spending_forecasts": [
            {"month": "Next Month", "predicted_spending": 1500, "confidence_low": 1400, "confidence_high": 1600, "confidence_level": 75}
        ],
        "budget_optimizations": [],
        "anomaly_patterns": [],
        "financial_health": {"overall_score": 70, "category": "Good", "color": "blue", "factors": {}, "recommendations": []},
        "forecast_summary": {"next_month_total": 1500, "three_month_total": 4500, "potential_savings": 0, "confidence_avg": 75},
        "ai_insights": ["Predictive analytics temporarily unavailable"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "live_banking_app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )