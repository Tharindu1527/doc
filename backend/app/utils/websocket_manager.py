# utils/websocket_manager.py
from fastapi import WebSocket
from typing import List, Dict
import json
import asyncio

class ConnectionManager:
    """Manages WebSocket connections for real-time communication"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_data: Dict[WebSocket, Dict] = {}
    
    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.connection_data[websocket] = {
            "connected_at": asyncio.get_event_loop().time(),
            "session_id": id(websocket),
            "user_id": None,  # Will be set when user authenticates
            "status": "connected"
        }
        print(f"WebSocket connected: {id(websocket)}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if websocket in self.connection_data:
            del self.connection_data[websocket]
        print(f"WebSocket disconnected: {id(websocket)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Send a message to a specific WebSocket connection"""
        try:
            await websocket.send_text(message)
        except Exception as e:
            print(f"Error sending message to {id(websocket)}: {str(e)}")
            self.disconnect(websocket)
    
    async def send_json(self, data: Dict, websocket: WebSocket):
        """Send JSON data to a specific WebSocket connection"""
        try:
            await websocket.send_text(json.dumps(data))
        except Exception as e:
            print(f"Error sending JSON to {id(websocket)}: {str(e)}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: str):
        """Send a message to all connected WebSocket clients"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                disconnected.append(connection)
        
        # Clean up disconnected clients
        for connection in disconnected:
            self.disconnect(connection)
    
    async def broadcast_json(self, data: Dict):
        """Send JSON data to all connected WebSocket clients"""
        message = json.dumps(data)
        await self.broadcast(message)
    
    def get_connection_count(self) -> int:
        """Get the number of active connections"""
        return len(self.active_connections)
    
    def get_connection_info(self, websocket: WebSocket) -> Dict:
        """Get information about a specific connection"""
        return self.connection_data.get(websocket, {})
    
    def set_user_id(self, websocket: WebSocket, user_id: str):
        """Associate a user ID with a WebSocket connection"""
        if websocket in self.connection_data:
            self.connection_data[websocket]["user_id"] = user_id