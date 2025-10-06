from typing import Dict, Set
from fastapi import WebSocket
from app.redis_manager import redis_manager

class WebSocketManager:
    def __init__(self):
        self.rooms: Dict[str, Set[WebSocket]] = {}

    async def connect(self, room: str, websocket: WebSocket, username: str) -> None:
        await websocket.accept()
        if room not in self.rooms:
            self.rooms[room] = set()
        self.rooms[room].add(websocket)
        await redis_manager.set_user_online(room, username)
        online_users = await redis_manager.get_online_users(room)
        await self._send_online_users(room, online_users)

    def disconnect(self, room: str, websocket: WebSocket, username: str) -> None:
        if room in self.rooms and websocket in self.rooms[room]:
            self.rooms[room].remove(websocket)
            if not self.rooms[room]:
                del self.rooms[room]

    async def broadcast(self, room: str, payload: dict) -> None:
        if room not in self.rooms:
            return
        disconnected = []
        for websocket in list(self.rooms[room]):
            try:
                await websocket.send_json(payload)
            except Exception:
                disconnected.append(websocket)
        for websocket in disconnected:
            self.disconnect(room, websocket, "unknown")

    async def _send_online_users(self, room: str, users: list) -> None:
        await self.broadcast(room, {
            "type": "online_users",
            "users": users
        })

    async def update_online_users(self, room: str) -> None:
        online_users = await redis_manager.get_online_users(room)
        await self._send_online_users(room, online_users)

ws_manager = WebSocketManager()