import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pubsub import publish_message
from app.db import get_db
from app.deps import get_current_user
from app.models.channel import Channel
from app.models.message import Message
from app.models.user import User
from app.schemas.message import MessageCreate, MessageOut

router = APIRouter()


@router.post(
    "/channels/{channel_id}/messages",
    response_model=MessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    channel_id: uuid.UUID,
    payload: MessageCreate,
    current: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Message:
    channel = await db.get(Channel, channel_id)
    if channel is None:
        raise HTTPException(status_code=404, detail="channel not found")

    message = Message(channel_id=channel_id, author_id=current.id, body=payload.body)
    db.add(message)
    await db.commit()
    await db.refresh(message)

    envelope = MessageOut.model_validate(message).model_dump(mode="json")
    await publish_message(str(channel_id), envelope)

    return message


@router.get("/channels/{channel_id}/messages", response_model=list[MessageOut])
async def list_messages(
    channel_id: uuid.UUID,
    current: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    before: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
) -> list[Message]:
    channel = await db.get(Channel, channel_id)
    if channel is None:
        raise HTTPException(status_code=404, detail="channel not found")

    stmt = select(Message).where(Message.channel_id == channel_id)

    if before is not None:
        anchor = await db.get(Message, before)
        if anchor is None or anchor.channel_id != channel_id:
            raise HTTPException(status_code=400, detail="invalid before cursor")
        stmt = stmt.where(
            tuple_(Message.created_at, Message.id) < (anchor.created_at, anchor.id)
        )

    stmt = stmt.order_by(Message.created_at.desc(), Message.id.desc()).limit(limit)
    result = await db.scalars(stmt)
    return list(result.all())
