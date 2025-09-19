"""
MCP Server - Model Context Protocol Gateway
Provides standardized API for AI agents to access Bank of Anthos data
"""
import asyncio
import logging
import yaml
import os
from typing import Dict, Any
from aiohttp import web, ClientSession
from dataclasses import asdict

from bank_api_client import BankOfAnthosAPI


class MCPServer:
    """
    Model Context Protocol Server
    Gateway between AI agents and Bank of Anthos APIs
    """
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = self._load_config(config_path)
        self.bank_api = None
        self.app = web.Application()
        self._setup_routes()
        self._setup_logging()
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Override with development settings if specified
        if os.getenv('DEVELOPMENT_MODE', 'false').lower() == 'true':
            if 'development' in config:
                config['bank_of_anthos'].update(config['development'])
                
        return config
    
    def _setup_logging(self):
        """Setup structured logging"""
        logging.basicConfig(
            level=getattr(logging, self.config['logging']['level']),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
        
    def _setup_routes(self):
        """Setup HTTP routes for MCP endpoints"""
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/mcp/status', self.mcp_status)
        
        # User and Profile endpoints
        self.app.router.add_post('/mcp/user/profile', self.get_user_profile)
        self.app.router.add_post('/mcp/user/balance', self.get_user_balance)
        self.app.router.add_post('/mcp/user/contacts', self.get_user_contacts)
        
        # Transaction endpoints
        self.app.router.add_post('/mcp/transactions/history', self.get_transaction_history)
        
        # Banking data endpoints for AI agents
        self.app.router.add_post('/mcp/banking/user-data', self.get_user_banking_data)
        self.app.router.add_post('/mcp/banking/transaction-analysis', self.get_transaction_analysis_data)
        
    async def startup(self):
        """Initialize services on startup"""
        self.logger.info("Starting MCP Server...")
        
        # Initialize Bank API client
        self.bank_api = BankOfAnthosAPI(self.config['bank_of_anthos'])
        
        # Test connectivity
        health = await self.bank_api.health_check_all()
        self.logger.info(f"Bank of Anthos services health: {health}")
        
    async def cleanup(self):
        """Cleanup on shutdown"""
        self.logger.info("Shutting down MCP Server...")
        if self.bank_api:
            await self.bank_api.close()
    
    # Health and Status Endpoints
    async def health_check(self, request):
        """Health check endpoint"""
        if self.bank_api:
            bank_health = await self.bank_api.health_check_all()
            return web.json_response({
                'status': 'healthy',
                'service': 'mcp-server',
                'bank_services': bank_health
            })
        return web.json_response({'status': 'starting'})
    
    async def mcp_status(self, request):
        """MCP protocol status"""
        return web.json_response({
            'mcp_version': self.config['mcp']['version'],
            'protocol_name': self.config['mcp']['protocol_name'],
            'status': 'active',
            'endpoints': [
                '/mcp/user/profile',
                '/mcp/user/balance', 
                '/mcp/user/contacts',
                '/mcp/transactions/history',
                '/mcp/banking/user-data',
                '/mcp/banking/transaction-analysis'
            ]
        })
    
    # User Profile Endpoints
    async def get_user_profile(self, request):
        """Get user profile via MCP"""
        try:
            data = await request.json()
            username = data.get('username')
            
            if not username:
                return web.json_response(
                    {'error': 'username required'}, 
                    status=400
                )
            
            profile = await self.bank_api.get_user_profile(username)
            if profile:
                return web.json_response({
                    'success': True,
                    'data': asdict(profile)
                })
            else:
                return web.json_response(
                    {'error': 'User not found'}, 
                    status=404
                )
                
        except Exception as e:
            self.logger.error(f"Error in get_user_profile: {e}")
            return web.json_response(
                {'error': str(e)}, 
                status=500
            )
    
    async def get_user_balance(self, request):
        """Get user balance via MCP"""
        try:
            data = await request.json()
            account_id = data.get('account_id')
            
            if not account_id:
                return web.json_response(
                    {'error': 'account_id required'}, 
                    status=400
                )
            
            balance = await self.bank_api.get_account_balance(account_id)
            if balance is not None:
                return web.json_response({
                    'success': True,
                    'data': {'account_id': account_id, 'balance': balance}
                })
            else:
                return web.json_response(
                    {'error': 'Balance not found'}, 
                    status=404
                )
                
        except Exception as e:
            self.logger.error(f"Error in get_user_balance: {e}")
            return web.json_response(
                {'error': str(e)}, 
                status=500
            )
    
    async def get_user_contacts(self, request):
        """Get user contacts via MCP"""
        try:
            data = await request.json()
            username = data.get('username')
            
            if not username:
                return web.json_response(
                    {'error': 'username required'}, 
                    status=400
                )
            
            contacts = await self.bank_api.get_user_contacts(username)
            return web.json_response({
                'success': True,
                'data': {'username': username, 'contacts': contacts}
            })
                
        except Exception as e:
            self.logger.error(f"Error in get_user_contacts: {e}")
            return web.json_response(
                {'error': str(e)}, 
                status=500
            )
    
    async def get_transaction_history(self, request):
        """Get transaction history via MCP"""
        try:
            data = await request.json()
            account_id = data.get('account_id')
            limit = data.get('limit', 100)
            
            if not account_id:
                return web.json_response(
                    {'error': 'account_id required'}, 
                    status=400
                )
            
            transactions = await self.bank_api.get_transaction_history(account_id, limit)
            return web.json_response({
                'success': True,
                'data': {
                    'account_id': account_id,
                    'transactions': [asdict(tx) for tx in transactions]
                }
            })
                
        except Exception as e:
            self.logger.error(f"Error in get_transaction_history: {e}")
            return web.json_response(
                {'error': str(e)}, 
                status=500
            )
    
    # Composite endpoints for AI agents
    async def get_user_banking_data(self, request):
        """Get comprehensive user banking data for AI analysis"""
        try:
            data = await request.json()
            username = data.get('username')
            account_id = data.get('account_id')
            
            if not username or not account_id:
                return web.json_response(
                    {'error': 'username and account_id required'}, 
                    status=400
                )
            
            # Gather all user data concurrently
            profile_task = self.bank_api.get_user_profile(username)
            balance_task = self.bank_api.get_account_balance(account_id)
            contacts_task = self.bank_api.get_user_contacts(username)
            
            profile, balance, contacts = await asyncio.gather(
                profile_task, balance_task, contacts_task
            )
            
            return web.json_response({
                'success': True,
                'data': {
                    'profile': asdict(profile) if profile else None,
                    'balance': balance,
                    'contacts': contacts,
                    'timestamp': str(asyncio.get_event_loop().time())
                }
            })
                
        except Exception as e:
            self.logger.error(f"Error in get_user_banking_data: {e}")
            return web.json_response(
                {'error': str(e)}, 
                status=500
            )
    
    async def get_transaction_analysis_data(self, request):
        """Get transaction data optimized for AI analysis"""
        try:
            data = await request.json()
            account_id = data.get('account_id')
            limit = data.get('limit', 50)
            
            if not account_id:
                return web.json_response(
                    {'error': 'account_id required'}, 
                    status=400
                )
            
            # Get transactions and balance
            transactions_task = self.bank_api.get_transaction_history(account_id, limit)
            balance_task = self.bank_api.get_account_balance(account_id)
            
            transactions, balance = await asyncio.gather(
                transactions_task, balance_task
            )
            
            # Prepare data for AI analysis
            analysis_data = {
                'account_id': account_id,
                'current_balance': balance,
                'transaction_count': len(transactions),
                'transactions': [asdict(tx) for tx in transactions],
                'analysis_metadata': {
                    'data_retrieved_at': str(asyncio.get_event_loop().time()),
                    'transaction_limit': limit,
                    'ready_for_ai_analysis': True
                }
            }
            
            return web.json_response({
                'success': True,
                'data': analysis_data
            })
                
        except Exception as e:
            self.logger.error(f"Error in get_transaction_analysis_data: {e}")
            return web.json_response(
                {'error': str(e)}, 
                status=500
            )

    def run(self):
        """Run the MCP server"""
        host = self.config['server']['host']
        port = self.config['server']['port']
        
        # Setup startup and cleanup
        self.app.on_startup.append(lambda app: self.startup())
        self.app.on_cleanup.append(lambda app: self.cleanup())
        
        self.logger.info(f"Starting MCP Server on {host}:{port}")
        web.run_app(self.app, host=host, port=port)


if __name__ == "__main__":
    server = MCPServer()
    server.run()