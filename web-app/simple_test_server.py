#!/usr/bin/env python3
"""
Simple test server to demonstrate the AI Banking templates
This bypasses all the complex backend integrations and shows the UI in action
"""
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import uvicorn

# Create app
app = FastAPI(title="AI Banking UI Demo")

# Static files (if they exist)
try:
    app.mount("/static", StaticFiles(directory="app/static"), name="static")
except RuntimeError:
    print("No static directory found - skipping static files")

# Templates
templates = Jinja2Templates(directory="app/templates")

# Mock user data
mock_user = {
    "username": "demo_user",
    "full_name": "Demo User",
    "email": "demo@example.com"
}

# Mock data for templates
mock_dashboard_data = {
    "total_balance": 12847.32,
    "monthly_income": 4200.00,
    "monthly_expenses": 3150.45,
    "savings_rate": 25,
    "accounts": [
        {"name": "Checking Account", "balance": 3247.83, "type": "checking"},
        {"name": "Savings Account", "balance": 8934.15, "type": "savings"},
        {"name": "Credit Card", "balance": -665.34, "type": "credit"}
    ],
    "recent_transactions": [
        {"id": 1, "description": "Starbucks Coffee", "amount": -5.47, "date": "2024-01-15", "category": "Food & Dining"},
        {"id": 2, "description": "Salary Deposit", "amount": 4200.00, "date": "2024-01-15", "category": "Income"},
        {"id": 3, "description": "Amazon Purchase", "amount": -67.32, "date": "2024-01-14", "category": "Shopping"},
        {"id": 4, "description": "Gas Station", "amount": -45.20, "date": "2024-01-14", "category": "Transportation"},
        {"id": 5, "description": "Netflix Subscription", "amount": -15.99, "date": "2024-01-13", "category": "Entertainment"}
    ],
    "recent_insights": [
        {"message": "Your coffee spending is 15% above average this month", "type": "warning"},
        {"message": "Great job! You're saving 25% of your income", "type": "positive"},
        {"message": "Consider setting up automatic investments", "type": "suggestion"}
    ],
    "ai_insights": [
        "Your coffee spending is 15% above average this month",
        "Great job! You're saving 25% of your income", 
        "Consider setting up automatic investments"
    ],
    "monthly_budget": {
        "total": 3000.00,
        "spent": 2150.45,
        "remaining": 849.55
    }
}

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Root page - redirect to login demo"""
    return templates.TemplateResponse("auth/login.html", {
        "request": request,
        "csrf_token": "demo_token"
    })

@app.post("/auth/login")
async def login_demo(request: Request):
    """Demo login handler - redirect to dashboard"""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/dashboard", status_code=303)

@app.get("/dashboard", response_class=HTMLResponse)  
async def dashboard(request: Request):
    """AI-powered dashboard demo"""
    context = {
        "request": request,
        "user": mock_user,
        "csrf_token": "demo_token",
        **mock_dashboard_data  # Include all dashboard mock data
    }
    return templates.TemplateResponse("dashboard/main.html", context)

@app.get("/accounts", response_class=HTMLResponse)
@app.get("/accounts/overview", response_class=HTMLResponse)
async def accounts_overview(request: Request):
    """Account overview demo"""
    return templates.TemplateResponse("accounts/overview.html", {
        "request": request,
        "user": mock_user,
        "csrf_token": "demo_token"
    })

@app.get("/transactions", response_class=HTMLResponse) 
@app.get("/transactions/list", response_class=HTMLResponse)
async def transactions_list(request: Request):
    """Transactions interface demo"""
    return templates.TemplateResponse("transactions/list.html", {
        "request": request,
        "user": mock_user,
        "csrf_token": "demo_token"
    })

@app.get("/insights", response_class=HTMLResponse)
@app.get("/insights/analysis", response_class=HTMLResponse)
async def insights_analysis(request: Request):
    """Spending analysis demo"""
    return templates.TemplateResponse("insights/analysis.html", {
        "request": request,
        "user": mock_user,
        "csrf_token": "demo_token"
    })

@app.get("/insights/recommendations", response_class=HTMLResponse)
async def insights_recommendations(request: Request):
    """AI recommendations demo"""
    return templates.TemplateResponse("insights/recommendations.html", {
        "request": request,
        "user": mock_user,
        "csrf_token": "demo_token"
    })

@app.get("/payments", response_class=HTMLResponse)
async def payments(request: Request):
    """Payments demo - simple placeholder"""
    return HTMLResponse("""
    <html>
    <head><title>Payments - AI Banking Platform</title></head>
    <body style="font-family: Arial, sans-serif; margin: 40px;">
        <h1>Payments Feature</h1>
        <p>This would be the payments interface. Currently showing as placeholder.</p>
        <a href="/dashboard">← Back to Dashboard</a>
    </body>
    </html>
    """)

@app.get("/demo", response_class=HTMLResponse)
async def demo_navigation(request: Request):
    """Demo navigation page"""
    return HTMLResponse("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>AI Banking Platform - Demo Navigation</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <script src="https://cdn.tailwindcss.com"></script>
        <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    </head>
    <body class="bg-gray-50 min-h-screen">
        <div class="max-w-4xl mx-auto py-12 px-4">
            <div class="text-center mb-12">
                <h1 class="text-4xl font-bold text-gray-900 mb-4">
                    🏦 AI Banking Platform Demo
                </h1>
                <p class="text-xl text-gray-600">Explore the complete AI-powered banking interface</p>
                <div class="mt-4 inline-flex items-center px-4 py-2 bg-green-100 text-green-700 rounded-full">
                    <i class="fas fa-check-circle mr-2"></i>
                    Phase 2.1 Complete - All Templates Functional
                </div>
            </div>
            
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                <a href="/" class="block bg-white rounded-lg shadow-lg hover:shadow-xl transition-all p-6 hover:scale-105">
                    <div class="text-blue-600 text-3xl mb-4"><i class="fas fa-sign-in-alt"></i></div>
                    <h3 class="text-xl font-semibold mb-2">Login Page</h3>
                    <p class="text-gray-600">Authentication interface demo</p>
                </a>
                
                <a href="/dashboard" class="block bg-white rounded-lg shadow-lg hover:shadow-xl transition-all p-6 hover:scale-105">
                    <div class="text-purple-600 text-3xl mb-4"><i class="fas fa-tachometer-alt"></i></div>
                    <h3 class="text-xl font-semibold mb-2">AI Dashboard</h3>
                    <p class="text-gray-600">Real-time insights, widgets, financial health</p>
                </a>
                
                <a href="/accounts" class="block bg-white rounded-lg shadow-lg hover:shadow-xl transition-all p-6 hover:scale-105">
                    <div class="text-green-600 text-3xl mb-4"><i class="fas fa-university"></i></div>
                    <h3 class="text-xl font-semibold mb-2">Account Overview</h3>
                    <p class="text-gray-600">Balance trends, health metrics, quick actions</p>
                </a>
                
                <a href="/transactions" class="block bg-white rounded-lg shadow-lg hover:shadow-xl transition-all p-6 hover:scale-105">
                    <div class="text-orange-600 text-3xl mb-4"><i class="fas fa-exchange-alt"></i></div>
                    <h3 class="text-xl font-semibold mb-2">Transactions</h3>
                    <p class="text-gray-600">AI categorization, filtering, search</p>
                </a>
                
                <a href="/insights" class="block bg-white rounded-lg shadow-lg hover:shadow-xl transition-all p-6 hover:scale-105">
                    <div class="text-red-600 text-3xl mb-4"><i class="fas fa-chart-line"></i></div>
                    <h3 class="text-xl font-semibold mb-2">Spending Analysis</h3>
                    <p class="text-gray-600">Interactive charts, category breakdowns</p>
                </a>
                
                <a href="/insights/recommendations" class="block bg-white rounded-lg shadow-lg hover:shadow-xl transition-all p-6 hover:scale-105">
                    <div class="text-indigo-600 text-3xl mb-4"><i class="fas fa-magic"></i></div>
                    <h3 class="text-xl font-semibold mb-2">AI Recommendations</h3>
                    <p class="text-gray-600">Interactive cards, progress tracking</p>
                </a>
            </div>
            
            <div class="mt-12 bg-white rounded-lg shadow-lg p-6">
                <h2 class="text-2xl font-bold mb-4">🎯 Demo Features</h2>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                        <h3 class="font-semibold text-green-600 mb-2">✅ Working Now:</h3>
                        <ul class="space-y-1 text-sm">
                            <li>• Complete responsive UI</li>
                            <li>• Interactive Alpine.js components</li>
                            <li>• Chart.js visualizations</li>
                            <li>• Mobile navigation</li>
                            <li>• AI interface elements</li>
                        </ul>
                    </div>
                    <div>
                        <h3 class="font-semibold text-blue-600 mb-2">🔄 Phase 2.2 Goal:</h3>
                        <ul class="space-y-1 text-sm">
                            <li>• Connect to Bank of Anthos APIs</li>
                            <li>• Real transaction data</li>
                            <li>• Live AI categorization</li>
                            <li>• Dynamic recommendations</li>
                            <li>• Real-time insights</li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    """)

@app.get("/health")
async def health():
    """Health check"""
    return {"status": "healthy", "service": "ai-banking-demo"}

if __name__ == "__main__":
    print("""
🏦 AI Banking Platform - Template Demo Server
============================================

Starting demo server to showcase the UI templates...

🌐 Open your browser to: http://localhost:8000

📖 Available Pages:
   • /              - Login page demo
   • /dashboard     - AI-powered dashboard
   • /accounts      - Account overview with health metrics
   • /transactions  - Interactive transaction interface
   • /insights      - Spending analysis with charts
   • /insights/recommendations - AI recommendation cards
   • /payments      - Simple payments placeholder

💡 This demo shows the frontend templates with mock data.
   Phase 2.2 will connect these to real AI and banking APIs.

""")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)