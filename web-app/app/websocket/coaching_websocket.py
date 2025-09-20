"""
Real-time Financial Coaching WebSocket Support
WebSocket endpoints for streaming AI coaching conversations
"""

import logging
import json
from typing import Dict, Any
from fastapi import WebSocket, WebSocketDisconnect
from app.services.financial_coach_service import FinancialCoachService


class CoachingWebSocketManager:
    """Manager for coaching WebSocket connections"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.coach_service = FinancialCoachService()
        self.logger = logging.getLogger(__name__)
    
    async def connect(self, websocket: WebSocket, user_id: str, session_id: str):
        """Connect user to coaching WebSocket"""
        await websocket.accept()
        connection_key = f"{user_id}:{session_id}"
        self.active_connections[connection_key] = websocket
        self.logger.info(f"User {user_id} connected to coaching session {session_id}")
    
    def disconnect(self, user_id: str, session_id: str):
        """Disconnect user from coaching WebSocket"""
        connection_key = f"{user_id}:{session_id}"
        if connection_key in self.active_connections:
            del self.active_connections[connection_key]
            self.logger.info(f"User {user_id} disconnected from coaching session {session_id}")
    
    async def send_message(self, user_id: str, session_id: str, message: dict):
        """Send message to user via WebSocket"""
        connection_key = f"{user_id}:{session_id}"
        if connection_key in self.active_connections:
            websocket = self.active_connections[connection_key]
            await websocket.send_text(json.dumps(message))
    
    async def handle_coaching_message(
        self, 
        websocket: WebSocket, 
        user_id: str, 
        session_id: str, 
        message_data: dict
    ):
        """Handle incoming coaching message and stream AI response"""
        try:
            # Process message with coaching service
            result = await self.coach_service.send_message(
                session_id=session_id,
                user_id=user_id,
                message=message_data['message'],
                message_type=message_data.get('message_type', 'TEXT')
            )
            
            # Send streaming response
            await websocket.send_text(json.dumps({
                'type': 'coaching_response',
                'data': result
            }))
            
        except Exception as e:
            self.logger.error(f"Error handling coaching message: {str(e)}")
            await websocket.send_text(json.dumps({
                'type': 'error',
                'message': 'Error processing your message'
            }))


# Global WebSocket manager instance
coaching_ws_manager = CoachingWebSocketManager()


async def coaching_websocket_endpoint(websocket: WebSocket, user_id: str, session_id: str):
    """WebSocket endpoint for real-time coaching"""
    await coaching_ws_manager.connect(websocket, user_id, session_id)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Handle different message types
            if message_data.get('type') == 'coaching_message':
                await coaching_ws_manager.handle_coaching_message(
                    websocket, user_id, session_id, message_data
                )
            elif message_data.get('type') == 'ping':
                await websocket.send_text(json.dumps({'type': 'pong'}))
            
    except WebSocketDisconnect:
        coaching_ws_manager.disconnect(user_id, session_id)
    except Exception as e:
        logging.error(f"WebSocket error: {str(e)}")
        coaching_ws_manager.disconnect(user_id, session_id)