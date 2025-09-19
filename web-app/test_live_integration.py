#!/usr/bin/env python3
"""
Test Live AI Services Integration
Tests connectivity to the deployed MCP server and AI agent
"""
import asyncio
import aiohttp
import json
from datetime import datetime

# Live service endpoints
MCP_SERVER_URL = "http://34.29.142.69"
AI_AGENT_URL = "http://34.46.157.136"

async def test_mcp_server():
    """Test MCP server connectivity and basic endpoints"""
    print("🔗 Testing MCP Server...")
    
    async with aiohttp.ClientSession() as session:
        try:
            # Health check
            async with session.get(f"{MCP_SERVER_URL}/health") as resp:
                health_data = await resp.json()
                print(f"✅ MCP Health: {health_data}")
                
            # Status check
            async with session.get(f"{MCP_SERVER_URL}/mcp/status") as resp:
                status_data = await resp.json()
                print(f"✅ MCP Status: {status_data}")
                
            # Try with different usernames to see if any work
            test_users = ["alice", "bob", "charlie", "demo", "admin", "user1"]
            
            for username in test_users:
                print(f"\n🔍 Testing username: {username}")
                
                # Test user profile
                async with session.post(f"{MCP_SERVER_URL}/mcp/user/profile", 
                                      json={"username": username}) as resp:
                    profile_data = await resp.json()
                    if not profile_data.get("error"):
                        print(f"✅ Found user profile: {profile_data}")
                        return username  # Return first working user
                    else:
                        print(f"❌ User {username}: {profile_data.get('error', 'Unknown error')}")
                        
        except Exception as e:
            print(f"❌ MCP Server error: {e}")
            return None

async def test_ai_agent():
    """Test AI agent connectivity and capabilities"""
    print("\n🤖 Testing AI Agent...")
    
    async with aiohttp.ClientSession() as session:
        try:
            # Health check
            async with session.get(f"{AI_AGENT_URL}/health") as resp:
                health_data = await resp.json()
                print(f"✅ AI Agent Health: {health_data}")
                
            # Capabilities check
            async with session.get(f"{AI_AGENT_URL}/agent/capabilities") as resp:
                capabilities = await resp.json()
                print(f"✅ AI Agent Capabilities: {capabilities}")
                
            # Test categorization with demo user
            test_request = {
                "username": "demo",
                "limit": 10
            }
            
            async with session.post(f"{AI_AGENT_URL}/agent/categorize", 
                                  json=test_request) as resp:
                categorization = await resp.json()
                print(f"✅ AI Categorization Test: {categorization}")
                
        except Exception as e:
            print(f"❌ AI Agent error: {e}")

async def test_integration_flow(username: str):
    """Test complete integration flow with a working username"""
    print(f"\n🌟 Testing Integration Flow with user: {username}")
    
    async with aiohttp.ClientSession() as session:
        try:
            # Step 1: Get user data from MCP
            print("Step 1: Fetching user data from MCP...")
            async with session.post(f"{MCP_SERVER_URL}/mcp/banking/user-data", 
                                  json={"username": username, "account_id": "1234567890"}) as resp:
                user_data = await resp.json()
                print(f"MCP User Data: {user_data}")
                
            # Step 2: Get AI analysis
            print("Step 2: Getting AI analysis...")
            async with session.post(f"{AI_AGENT_URL}/agent/analyze", 
                                  json={"username": username, "days_back": 30}) as resp:
                ai_analysis = await resp.json()
                print(f"AI Analysis: {ai_analysis}")
                
            # Step 3: Test full analysis
            print("Step 3: Getting full AI analysis...")
            async with session.post(f"{AI_AGENT_URL}/agent/full-analysis", 
                                  json={"username": username}) as resp:
                full_analysis = await resp.json()
                print(f"Full AI Analysis: {full_analysis}")
                
        except Exception as e:
            print(f"❌ Integration flow error: {e}")

async def main():
    """Main test function"""
    print("🚀 Testing Live AI Banking Services Integration")
    print("=" * 50)
    
    # Test MCP server and find a working username
    working_username = await test_mcp_server()
    
    # Test AI agent
    await test_ai_agent()
    
    # If we found a working username, test the full integration flow
    if working_username:
        await test_integration_flow(working_username)
    else:
        print("\n⚠️  No working username found - testing with demo data")
        await test_integration_flow("demo")
    
    print("\n✅ Integration testing complete!")

if __name__ == "__main__":
    asyncio.run(main())