#!/usr/bin/env python3
"""
Test script for MCP Server
Validates connectivity with Bank of Anthos APIs
"""
import asyncio
import json
import os
import sys
import subprocess

# Add src to path
sys.path.insert(0, 'src')

from bank_api_client import BankOfAnthosAPI

async def test_bank_apis():
    """Test Bank of Anthos API connectivity"""
    print("🧪 Testing Bank of Anthos API connectivity...")
    
    # Configuration for local port-forwarding
    config = {
        'userservice_url': 'http://localhost:8080',
        'balancereader_url': 'http://localhost:8081', 
        'transactionhistory_url': 'http://localhost:8082',
        'contacts_url': 'http://localhost:8083'
    }
    
    api = BankOfAnthosAPI(config)
    
    try:
        print("\n📡 Checking service health...")
        health = await api.health_check_all()
        for service, status in health.items():
            status_icon = "✅" if status else "❌"
            print(f"  {status_icon} {service}: {'OK' if status else 'FAILED'}")
        
        print("\n👤 Testing user profile retrieval...")
        # Test with demo user (Bank of Anthos typically has testuser)
        profile = await api.get_user_profile('testuser')
        if profile:
            print(f"  ✅ User profile: {profile.username} ({profile.firstname} {profile.lastname})")
        else:
            print("  ❌ Could not retrieve user profile")
        
        print("\n💰 Testing balance retrieval...")
        # Try to get balance (may fail without proper account ID)
        if profile and profile.user_id:
            balance = await api.get_account_balance(profile.user_id)
            if balance is not None:
                print(f"  ✅ Account balance: ${balance}")
            else:
                print("  ⚠️  Balance not accessible (may require authentication)")
        
        print("\n📞 Testing contacts retrieval...")
        contacts = await api.get_user_contacts('testuser')
        if contacts:
            print(f"  ✅ Found {len(contacts)} contacts")
        else:
            print("  ⚠️  No contacts found or service unavailable")
        
        print("\n📊 Testing transaction history...")
        if profile and profile.user_id:
            transactions = await api.get_transaction_history(profile.user_id, 5)
            if transactions:
                print(f"  ✅ Found {len(transactions)} transactions")
                for tx in transactions[:2]:  # Show first 2
                    print(f"    - {tx.description}: ${tx.amount}")
            else:
                print("  ⚠️  No transactions found or service unavailable")
    
    finally:
        await api.close()
    
    return health

def start_port_forwards():
    """Start kubectl port forwarding for all services"""
    print("🚀 Setting up port forwarding...")
    
    services = [
        ('userservice', '8080:8080'),
        ('balancereader', '8081:8080'),
        ('transactionhistory', '8082:8080'),
        ('contacts', '8083:8080')
    ]
    
    processes = []
    for service, ports in services:
        try:
            cmd = ['kubectl', 'port-forward', f'service/{service}', ports]
            proc = subprocess.Popen(
                cmd, 
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL
            )
            processes.append(proc)
            print(f"  ✅ Port forwarding {service} on {ports}")
        except Exception as e:
            print(f"  ❌ Failed to set up port forwarding for {service}: {e}")
    
    print("⏳ Waiting for port forwards to be ready...")
    import time
    time.sleep(5)
    
    return processes

def cleanup_processes(processes):
    """Clean up port forwarding processes"""
    print("\n🧹 Cleaning up port forwarding...")
    for proc in processes:
        try:
            proc.terminate()
        except:
            pass

async def test_mcp_server():
    """Test MCP Server (if running)"""
    print("\n🖥️  Testing MCP Server...")
    
    import aiohttp
    
    try:
        async with aiohttp.ClientSession() as session:
            # Test health endpoint
            async with session.get('http://localhost:9000/health') as response:
                if response.status == 200:
                    data = await response.json()
                    print("  ✅ MCP Server health check passed")
                    print(f"    Services: {data.get('bank_services', {})}")
                else:
                    print("  ❌ MCP Server health check failed")
                    
            # Test MCP status
            async with session.get('http://localhost:9000/mcp/status') as response:
                if response.status == 200:
                    data = await response.json()
                    print("  ✅ MCP Status OK")
                    print(f"    Protocol: {data.get('protocol_name')} v{data.get('mcp_version')}")
                else:
                    print("  ❌ MCP Status failed")
                    
    except Exception as e:
        print(f"  ⚠️  MCP Server not running (expected if not started yet)")
        print(f"    Error: {e}")

async def main():
    """Main test function"""
    print("🏦 Bank of Anthos MCP Server Test Suite")
    print("=" * 50)
    
    # Start port forwarding
    processes = start_port_forwards()
    
    try:
        # Test Bank APIs
        health = await test_bank_apis()
        
        # Test MCP Server (optional)
        await test_mcp_server()
        
        print("\n📋 Test Summary:")
        print("=" * 30)
        all_healthy = all(health.values())
        if all_healthy:
            print("✅ All Bank of Anthos services are accessible")
            print("🚀 Ready to proceed with MCP Server development!")
        else:
            print("⚠️  Some services are not accessible")
            print("   This may be normal - some endpoints require authentication")
        
        print("\n🎯 Next Steps:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Set environment: export DEVELOPMENT_MODE=true") 
        print("3. Start MCP server: python src/mcp_server.py")
        print("4. Test MCP endpoints with curl or create AI agents")
        
    finally:
        cleanup_processes(processes)

if __name__ == "__main__":
    asyncio.run(main())