from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import get_db, serialize_document
from app.ws_manager import ws_manager
from app.redis_manager import redis_manager
from app.routes.messages import router as messages_router
from app.models import WebSocketMessage

app = FastAPI(title=settings.APP_TITLE, version=settings.APP_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(messages_router)

@app.websocket("/ws/{room}")
async def websocket_chat(websocket: WebSocket, room: str):
    from datetime import datetime, timezone
    username = websocket.query_params.get("username", "anon")
    
    if not await redis_manager.check_rate_limit(f"ws:{username}"):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await ws_manager.connect(room, websocket, username)
    
    try:
        recent_messages = await redis_manager.get_recent_messages(room)
        if recent_messages:
            await websocket.send_json({"type": "history", "items": recent_messages})
        else:
            db = get_db()
            cursor = db["messages"].find({"room": room}).sort("_id", -1).limit(20)
            items = [serialize_document(d) async for d in cursor]
            items.reverse()
            await websocket.send_json({"type": "history", "items": items})

        while True:
            data = await websocket.receive_json()
            try:
                message_data = WebSocketMessage(**data)
                await redis_manager.set_user_online(room, username)
                await ws_manager.update_online_users(room)
                
                db = get_db()
                doc = {
                    "room": room,
                    "username": message_data.username,
                    "content": message_data.content,
                    "created_at": datetime.now(timezone.utc),
                }
                result = await db["messages"].insert_one(doc)
                doc["_id"] = result.inserted_id
                serialized_doc = serialize_document(doc)
                
                await redis_manager.add_recent_message(room, serialized_doc)
                await redis_manager.publish_message(room, serialized_doc)
                await ws_manager.broadcast(room, {"type": "message", "item": serialized_doc})
                
            except ValueError as e:
                await websocket.send_json({"type": "error", "detail": str(e)})
                
    except WebSocketDisconnect:
        ws_manager.disconnect(room, websocket, username)
        await ws_manager.update_online_users(room)

@app.on_event("startup")
async def startup_event():
    await redis_manager.init_redis()
    get_db()
    print("✅ Aplicação FastAPI Chat + Redis iniciada com sucesso!")

@app.on_event("shutdown")
async def shutdown_event():
    from app.database import close_db
    close_db()
    await redis_manager.close_redis()
    print("🔴 Aplicação FastAPI Chat + Redis encerrada.")

@app.get("/status")
async def system_status():
    return {
        "status": "online",
        "redis": "connected" if redis_manager.redis_client else "disconnected",
        "mongodb": "connected",
        "features": [
            "websocket_chat",
            "redis_cache", 
            "online_users",
            "rate_limiting",
            "pub_sub_messaging"
        ]
    }

@app.get("/")
async def root():
    return {
        "message": "FastAPI Chat API com Redis e MongoDB",
        "version": "2.0.0",
        "endpoints": {
            "websocket": "/ws/{room}",
            "get_messages": "GET /rooms/{room}/messages",
            "post_message": "POST /rooms/{room}/messages", 
            "status": "GET /status"
        }
    }