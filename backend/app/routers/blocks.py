import datetime
import uuid
from collections.abc import AsyncIterator
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.share_token import create_share_token, decode_share_token
from app.db import get_db
from app.deps import get_current_user
from app.models.block import ChatBlock
from app.models.channel import Channel
from app.models.message import Message
from app.models.user import User
from app.routers.messages import EXPORT_FORMATS, ExportFormat
from app.schemas.block import (
    BlockCreate,
    BlockOut,
    BlockWithMessages,
    ShareCreate,
    ShareOut,
)
from app.schemas.message import MessageOut

router = APIRouter()
public_router = APIRouter()

Bound = tuple[datetime.datetime, uuid.UUID]


def _range_bounds(start: Message, end: Message) -> tuple[Bound, Bound]:
    # Order the boundaries so range works regardless of which one the user picked first.
    a = (start.created_at, start.id)
    b = (end.created_at, end.id)
    return (a, b) if a <= b else (b, a)


async def _load_block_with_messages(
    db: AsyncSession, block: ChatBlock
) -> BlockWithMessages:
    start = await db.get(Message, block.start_message_id)
    end = await db.get(Message, block.end_message_id)

    messages: list[Message] = []
    if start is not None and end is not None:
        lo, hi = _range_bounds(start, end)

        stmt = (
            select(Message)
            .where(Message.channel_id == block.channel_id)
            .where(tuple_(Message.created_at, Message.id) >= lo)
            .where(tuple_(Message.created_at, Message.id) <= hi)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
        result = await db.scalars(stmt)
        messages = list(result.all())

    return BlockWithMessages(
        id=block.id,
        channel_id=block.channel_id,
        name=block.name,
        start_message_id=block.start_message_id,
        end_message_id=block.end_message_id,
        created_by=block.created_by,
        created_at=block.created_at,
        messages=[MessageOut.model_validate(m) for m in messages],
    )


@router.post(
    "/channels/{channel_id}/blocks",
    response_model=BlockOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_block(
    channel_id: uuid.UUID,
    payload: BlockCreate,
    current: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ChatBlock:
    channel = await db.get(Channel, channel_id)
    if channel is None:
        raise HTTPException(status_code=404, detail="channel not found")

    start = await db.get(Message, payload.start_message_id)
    end = await db.get(Message, payload.end_message_id)
    if start is None or end is None:
        raise HTTPException(status_code=400, detail="start or end message not found")
    if start.channel_id != channel_id or end.channel_id != channel_id:
        raise HTTPException(
            status_code=400, detail="start and end messages must belong to this channel"
        )

    block = ChatBlock(
        channel_id=channel_id,
        name=payload.name,
        start_message_id=payload.start_message_id,
        end_message_id=payload.end_message_id,
        created_by=current.id,
    )
    db.add(block)
    await db.commit()
    await db.refresh(block)
    return block


@router.get("/channels/{channel_id}/blocks", response_model=list[BlockOut])
async def list_blocks(
    channel_id: uuid.UUID,
    current: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ChatBlock]:
    channel = await db.get(Channel, channel_id)
    if channel is None:
        raise HTTPException(status_code=404, detail="channel not found")

    stmt = (
        select(ChatBlock)
        .where(ChatBlock.channel_id == channel_id)
        .order_by(ChatBlock.created_at.desc())
    )
    result = await db.scalars(stmt)
    return list(result.all())


@router.get("/blocks/{block_id}", response_model=BlockWithMessages)
async def get_block(
    block_id: uuid.UUID,
    current: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BlockWithMessages:
    block = await db.get(ChatBlock, block_id)
    if block is None:
        raise HTTPException(status_code=404, detail="block not found")
    return await _load_block_with_messages(db, block)


async def _stream_block_messages_with_authors(
    db: AsyncSession, block: ChatBlock
) -> AsyncIterator[tuple[Message, str]]:
    start = await db.get(Message, block.start_message_id)
    end = await db.get(Message, block.end_message_id)
    if start is None or end is None:
        return

    lo, hi = _range_bounds(start, end)
    stmt = (
        select(Message, User.display_name)
        .join(User, Message.author_id == User.id)
        .where(Message.channel_id == block.channel_id)
        .where(tuple_(Message.created_at, Message.id) >= lo)
        .where(tuple_(Message.created_at, Message.id) <= hi)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .execution_options(yield_per=100)
    )
    result = await db.stream(stmt)
    async for row in result:
        yield row[0], row[1]


def _safe_filename(name: str) -> str:
    # Block names are free-form (unlike channel names), so strip anything that could
    # break the Content-Disposition header or the filesystem.
    cleaned = "".join(c if c.isalnum() or c in "-_. " else "_" for c in name).strip()
    return cleaned or "block"


@router.get("/blocks/{block_id}/export")
async def export_block(
    block_id: uuid.UUID,
    current: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    format: Annotated[ExportFormat, Query()] = "json",
) -> StreamingResponse:
    block = await db.get(ChatBlock, block_id)
    if block is None:
        raise HTTPException(status_code=404, detail="block not found")

    media_type, ext, streamer = EXPORT_FORMATS[format]
    meta = {
        "id": str(block.id),
        "channel_id": str(block.channel_id),
        "name": block.name,
        "created_at": block.created_at.isoformat(),
    }
    filename = f"{_safe_filename(block.name)}.{ext}"
    return StreamingResponse(
        streamer(block.name, "block", meta, _stream_block_messages_with_authors(db, block)),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/blocks/{block_id}/share", response_model=ShareOut)
async def create_share(
    block_id: uuid.UUID,
    payload: ShareCreate,
    current: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ShareOut:
    block = await db.get(ChatBlock, block_id)
    if block is None:
        raise HTTPException(status_code=404, detail="block not found")

    token, exp = create_share_token(str(block_id), payload.expires_in_days)
    return ShareOut(token=token, expires_at=exp)


# --- Public router: no auth dependency. Mounted under /api/v1/share. ---


@public_router.get("/{token}", response_model=BlockWithMessages)
async def view_shared_block(
    token: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> BlockWithMessages:
    try:
        block_id_str = decode_share_token(token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="invalid or expired share token") from None

    try:
        block_id = uuid.UUID(block_id_str)
    except ValueError:
        raise HTTPException(status_code=401, detail="malformed share token") from None

    block = await db.get(ChatBlock, block_id)
    if block is None:
        raise HTTPException(status_code=404, detail="block not found")

    return await _load_block_with_messages(db, block)
