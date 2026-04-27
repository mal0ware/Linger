import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.message import MessageOut


class BlockCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    start_message_id: uuid.UUID
    end_message_id: uuid.UUID


class BlockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    channel_id: uuid.UUID
    name: str
    start_message_id: uuid.UUID
    end_message_id: uuid.UUID
    created_by: uuid.UUID
    created_at: datetime


class BlockWithMessages(BaseModel):
    id: uuid.UUID
    channel_id: uuid.UUID
    name: str
    start_message_id: uuid.UUID
    end_message_id: uuid.UUID
    created_by: uuid.UUID
    created_at: datetime
    messages: list[MessageOut]


class ShareCreate(BaseModel):
    expires_in_days: int = Field(default=30, ge=1, le=365)


class ShareOut(BaseModel):
    token: str
    expires_at: datetime
