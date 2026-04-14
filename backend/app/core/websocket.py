"""WebSocket connection manager for realtime progress updates."""
import json
from fastapi import WebSocket


class ConnectionManager:
    """Manages WebSocket connections per user for broadcasting progress events."""

    def __init__(self):
        self.active_connections: dict[int, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)

    def disconnect(self, websocket: WebSocket, user_id: int):
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

    async def send_to_user(self, user_id: int, data: dict):
        """Send a message to all WebSocket connections of a specific user."""
        connections = self.active_connections.get(user_id, [])
        disconnected = []
        for ws in connections:
            try:
                await ws.send_json(data)
            except Exception:
                disconnected.append(ws)
        # Clean up dead connections
        for ws in disconnected:
            self.disconnect(ws, user_id)

    async def broadcast(self, data: dict):
        """Broadcast a message to all connected users."""
        for user_id in list(self.active_connections.keys()):
            await self.send_to_user(user_id, data)


# Singleton instance
ws_manager = ConnectionManager()
