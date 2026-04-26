from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._channels: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, channel_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._channels[channel_id].add(websocket)

    def disconnect(self, channel_id: str, websocket: WebSocket) -> None:
        self._channels[channel_id].discard(websocket)
        if not self._channels[channel_id]:
            del self._channels[channel_id]

    async def broadcast(self, channel_id: str, message: dict) -> None:
        for ws in list(self._channels.get(channel_id, ())):
            try:
                await ws.send_json(message)
            except Exception:
                self.disconnect(channel_id, ws)


manager = ConnectionManager()
