from typing import Optional
from fastapi import APIRouter, Query, HTTPException, status
from app.database import get_db, serialize_document, validate_object_id
from app.models import MessageCreate, MessageResponse, MessagesResponse
from app.config import settings

router = APIRouter(prefix="/rooms/{room}/messages", tags=["messages"])

@router.get("/", response_model=MessagesResponse)
async def get_messages(
    room: str,
    limit: int = Query(default=20, ge=settings.MESSAGES_LIMIT_MIN, le=settings.MESSAGES_LIMIT_MAX),
    before_id: Optional[str] = Query(default=None)
) -> MessagesResponse:
    query = {"room": room}
    
    if before_id:
        try:
            object_id = validate_object_id(before_id)
            query["_id"] = {"$lt": object_id}
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    
    db = get_db()
    cursor = db["messages"].find(query).sort("_id", -1).limit(limit)
    
    docs = [serialize_document(d) async for d in cursor]
    docs.reverse()
    
    next_cursor = docs[0]["_id"] if docs else None
    
    return MessagesResponse(items=docs, next_cursor=next_cursor)

@router.post("/", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def create_message(room: str, message: MessageCreate) -> MessageResponse:
    from datetime import datetime, timezone
    
    db = get_db()
    
    message_data = {
        "room": room,
        "username": message.username,
        "content": message.content,
        "created_at": datetime.now(timezone.utc)
    }
    
    result = await db["messages"].insert_one(message_data)
    message_data["_id"] = result.inserted_id
    
    serialized_message = serialize_document(message_data)
    return MessageResponse(**serialized_message)