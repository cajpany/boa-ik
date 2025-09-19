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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "live_banking_app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )