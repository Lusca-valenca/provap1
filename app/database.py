from typing import Optional, Dict, Any
from datetime import datetime, timezone
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import settings

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None

def get_db() -> AsyncIOMotorDatabase:
    global _client, _db
    if _db is None:
        if not settings.MONGO_URL:
            raise RuntimeError("MONGO_URL não configurada")
        _client = AsyncIOMotorClient(settings.MONGO_URL)
        _db = _client[settings.MONGO_DB]
    return _db

def close_db() -> None:
    global _client
    if _client:
        _client.close()

def serialize_document(doc: Dict[str, Any]) -> Dict[str, Any]:
    serialized = dict(doc)
    if "_id" in serialized:
        serialized["_id"] = str(serialized["_id"])
    if "created_at" in serialized and isinstance(serialized["created_at"], datetime):
        dt = serialized["created_at"]
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        serialized["created_at"] = dt.isoformat()
    return serialized

def validate_object_id(object_id_str: str) -> ObjectId:
    try:
        return ObjectId(object_id_str)
    except Exception:
        raise ValueError(f"ObjectId inválido: {object_id_str}")