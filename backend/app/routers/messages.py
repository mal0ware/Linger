import json
import uuid
from collections.abc import AsyncIterator
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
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


async def _stream_messages_with_authors(
    db: AsyncSession, channel_id: uuid.UUID
) -> AsyncIterator[tuple[Message, str]]:
    stmt = (
        select(Message, User.display_name)
        .join(User, Message.author_id == User.id)
        .where(Message.channel_id == channel_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .execution_options(yield_per=100)
    )
    result = await db.stream(stmt)
    async for row in result:
        yield row[0], row[1]


# The exporters are container-agnostic: they take a title / metadata envelope plus an
# async iterator of (message, author_name) rows, so both channel export (all messages)
# and block export (a bounded range) reuse the same formatters.

MessageRows = AsyncIterator[tuple[Message, str]]


async def _export_json(
    title: str, meta_key: str, meta: dict[str, str], rows: MessageRows
) -> AsyncIterator[bytes]:
    yield b"{" + json.dumps(meta_key).encode() + b":"
    yield json.dumps(meta).encode()
    yield b',"messages":['
    first = True
    async for msg, author_name in rows:
        prefix = b"" if first else b","
        first = False
        yield prefix + json.dumps(
            {
                "id": str(msg.id),
                "author_id": str(msg.author_id),
                "author_name": author_name,
                "body": msg.body,
                "created_at": msg.created_at.isoformat(),
            }
        ).encode()
    yield b"]}\n"


async def _export_text(
    title: str, meta_key: str, meta: dict[str, str], rows: MessageRows
) -> AsyncIterator[bytes]:
    yield f"# {title}\n\n".encode()
    async for msg, author_name in rows:
        line = f"[{msg.created_at.isoformat()}] {author_name}: {msg.body}\n"
        yield line.encode()


async def _export_markdown(
    title: str, meta_key: str, meta: dict[str, str], rows: MessageRows
) -> AsyncIterator[bytes]:
    yield f"# {title}\n\n".encode()
    async for msg, author_name in rows:
        block = (
            f"**{author_name}** · `{msg.created_at.isoformat()}`\n\n"
            f"{msg.body}\n\n---\n\n"
        )
        yield block.encode()


EXPORT_FORMATS = {
    "json": ("application/json", "json", _export_json),
    "text": ("text/plain; charset=utf-8", "txt", _export_text),
    "markdown": ("text/markdown; charset=utf-8", "md", _export_markdown),
}

ExportFormat = Literal["json", "text", "markdown"]


@router.get("/channels/{channel_id}/export")
async def export_channel(
    channel_id: uuid.UUID,
    current: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    format: Annotated[ExportFormat, Query()] = "json",
) -> StreamingResponse:
    channel = await db.get(Channel, channel_id)
    if channel is None:
        raise HTTPException(status_code=404, detail="channel not found")

    media_type, ext, streamer = EXPORT_FORMATS[format]
    meta = {
        "id": str(channel.id),
        "name": channel.name,
        "created_at": channel.created_at.isoformat(),
    }
    filename = f"{channel.name}.{ext}"
    return StreamingResponse(
        streamer(
            f"#{channel.name}", "channel", meta, _stream_messages_with_authors(db, channel.id)
        ),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
