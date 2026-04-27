import uuid

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.core.security import create_access_token, create_refresh_token
from app.main import app


def _sync() -> TestClient:
    return TestClient(app)


def test_ws_rejects_missing_token() -> None:
    cid = str(uuid.uuid4())
    with pytest.raises(WebSocketDisconnect) as exc:
        with _sync().websocket_connect(f"/ws/{cid}"):
            pass
    assert exc.value.code == 4401


def test_ws_rejects_invalid_token() -> None:
    cid = str(uuid.uuid4())
    with pytest.raises(WebSocketDisconnect) as exc:
        with _sync().websocket_connect(f"/ws/{cid}?token=not.a.real.token"):
            pass
    assert exc.value.code == 4401


def test_ws_rejects_refresh_token_used_as_access() -> None:
    refresh = create_refresh_token(str(uuid.uuid4()))
    cid = str(uuid.uuid4())
    with pytest.raises(WebSocketDisconnect) as exc:
        with _sync().websocket_connect(f"/ws/{cid}?token={refresh}"):
            pass
    assert exc.value.code == 4401


def test_ws_accepts_valid_access_token() -> None:
    access = create_access_token(str(uuid.uuid4()))
    cid = str(uuid.uuid4())
    with _sync().websocket_connect(f"/ws/{cid}?token={access}") as ws:
        ws.close()
