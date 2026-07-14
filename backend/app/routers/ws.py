import asyncio
import contextlib
import uuid

import jwt
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.pubsub import channel_subscriber
from app.core.security import decode_token

router = APIRouter()

# WebSocket close codes 4000-4999 are reserved for application use (RFC 6455).
# 4401 is our convention for "auth required/failed" — analogous to HTTP 401.
WS_CLOSE_AUTH = 4401


def _user_id_from_token(token: str | None) -> uuid.UUID | None:
    if not token:
        return None
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        return None
    if payload.get("type") != "access":
        return None
    try:
        return uuid.UUID(payload["sub"])
    except (KeyError, ValueError):
        return None


@router.websocket("/ws/{channel_id}")
async def channel_socket(
    websocket: WebSocket,
    channel_id: uuid.UUID,
    token: str | None = Query(default=None),
) -> None:
    user_id = _user_id_from_token(token)
    if user_id is None:
        await websocket.close(code=WS_CLOSE_AUTH, reason="missing or invalid token")
        return

    await websocket.accept()

    async def forward() -> None:
        async for envelope in channel_subscriber(str(channel_id)):
            try:
                await websocket.send_json(envelope)
            except Exception:
                break

    forwarder = asyncio.create_task(forward())
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        forwarder.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await forwarder
