from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.ws_manager import manager

router = APIRouter()


@router.websocket("/ws/{channel_id}")
async def channel_socket(websocket: WebSocket, channel_id: str) -> None:
    # v0.1: in-process echo only — no auth, no Redis, no persistence.
    # v0.4 wires JWT auth + Redis pub/sub + cross-instance fan-out.
    await manager.connect(channel_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            await manager.broadcast(channel_id, {"channel_id": channel_id, "echo": data})
    except WebSocketDisconnect:
        manager.disconnect(channel_id, websocket)
