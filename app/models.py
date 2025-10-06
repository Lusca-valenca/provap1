from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, validator


class MessageBase(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    content: str = Field(..., min_length=1, max_length=1000)
    
    @validator('content')
    def content_cannot_be_empty(cls, v):
        if not v.strip():
            raise ValueError('O conteúdo não pode estar vazio')
        return v.strip()


class MessageCreate(MessageBase):
    room: str = Field(..., min_length=1)


class MessageResponse(MessageBase):
    id: str = Field(..., alias="_id")
    room: str
    created_at: datetime
    
    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            datetime: lambda dt: dt.isoformat()
        }


class MessageInDB(MessageBase):
    room: str
    created_at: datetime


class MessagesResponse(BaseModel):
    items: list[MessageResponse]
    next_cursor: Optional[str] = None


class WebSocketMessage(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    content: str = Field(..., min_length=1, max_length=1000)
    
    @validator('content')
    def content_cannot_be_empty(cls, v):
        if not v.strip():
            raise ValueError('O conteúdo não pode estar vazio')
        return v.strip()