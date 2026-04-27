import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from httpx import AsyncClient

from app.config import settings


def _email() -> str:
    return f"test-{uuid.uuid4().hex[:12]}@example.com"


async def _register(client: AsyncClient) -> str:
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": _email(), "password": "correcthorsebattery", "display_name": "T"},
    )
    return r.json()["access_token"]


async def _channel_with_messages(
    client: AsyncClient, token: str, n: int = 5
) -> tuple[str, list[dict[str, Any]]]:
    headers = {"Authorization": f"Bearer {token}"}
    cid = (
        await client.post(
            "/api/v1/channels",
            json={"name": f"ch-{uuid.uuid4().hex[:10]}"},
            headers=headers,
        )
    ).json()["id"]
    msgs = []
    for i in range(n):
        r = await client.post(
            f"/api/v1/channels/{cid}/messages",
            json={"body": f"msg-{i:02d}"},
            headers=headers,
        )
        msgs.append(r.json())
    return cid, msgs


async def test_create_block_happy_path(client: AsyncClient) -> None:
    token = await _register(client)
    cid, msgs = await _channel_with_messages(client, token, 5)
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.post(
        f"/api/v1/channels/{cid}/blocks",
        json={
            "name": "first-three",
            "start_message_id": msgs[0]["id"],
            "end_message_id": msgs[2]["id"],
        },
        headers=headers,
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["name"] == "first-three"
    assert body["channel_id"] == cid
    assert body["start_message_id"] == msgs[0]["id"]
    assert body["end_message_id"] == msgs[2]["id"]


async def test_create_block_rejects_unknown_channel(client: AsyncClient) -> None:
    token = await _register(client)
    _cid, msgs = await _channel_with_messages(client, token, 2)

    r = await client.post(
        f"/api/v1/channels/{uuid.uuid4()}/blocks",
        json={
            "name": "x",
            "start_message_id": msgs[0]["id"],
            "end_message_id": msgs[1]["id"],
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 404


async def test_create_block_rejects_cross_channel_messages(client: AsyncClient) -> None:
    token = await _register(client)
    cid_a, msgs_a = await _channel_with_messages(client, token, 2)
    _cid_b, msgs_b = await _channel_with_messages(client, token, 2)

    r = await client.post(
        f"/api/v1/channels/{cid_a}/blocks",
        json={
            "name": "wrong-channel",
            "start_message_id": msgs_a[0]["id"],
            "end_message_id": msgs_b[0]["id"],
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 400


async def test_get_block_returns_messages_in_range(client: AsyncClient) -> None:
    token = await _register(client)
    cid, msgs = await _channel_with_messages(client, token, 8)
    headers = {"Authorization": f"Bearer {token}"}

    block = (
        await client.post(
            f"/api/v1/channels/{cid}/blocks",
            json={
                "name": "middle",
                "start_message_id": msgs[2]["id"],
                "end_message_id": msgs[5]["id"],
            },
            headers=headers,
        )
    ).json()

    r = await client.get(f"/api/v1/blocks/{block['id']}", headers=headers)
    assert r.status_code == 200
    body = r.json()
    bodies = [m["body"] for m in body["messages"]]
    assert bodies == ["msg-02", "msg-03", "msg-04", "msg-05"]


async def test_get_block_handles_reversed_endpoints(client: AsyncClient) -> None:
    """If the user picked end first, start second, the range still works."""
    token = await _register(client)
    cid, msgs = await _channel_with_messages(client, token, 5)
    headers = {"Authorization": f"Bearer {token}"}

    block = (
        await client.post(
            f"/api/v1/channels/{cid}/blocks",
            json={
                "name": "reversed",
                "start_message_id": msgs[3]["id"],
                "end_message_id": msgs[1]["id"],
            },
            headers=headers,
        )
    ).json()

    r = await client.get(f"/api/v1/blocks/{block['id']}", headers=headers)
    assert [m["body"] for m in r.json()["messages"]] == ["msg-01", "msg-02", "msg-03"]


async def test_list_blocks(client: AsyncClient) -> None:
    token = await _register(client)
    cid, msgs = await _channel_with_messages(client, token, 4)
    headers = {"Authorization": f"Bearer {token}"}

    for name, lo, hi in [("a", 0, 1), ("b", 1, 2), ("c", 2, 3)]:
        await client.post(
            f"/api/v1/channels/{cid}/blocks",
            json={
                "name": name,
                "start_message_id": msgs[lo]["id"],
                "end_message_id": msgs[hi]["id"],
            },
            headers=headers,
        )

    r = await client.get(f"/api/v1/channels/{cid}/blocks", headers=headers)
    assert r.status_code == 200
    names = {b["name"] for b in r.json()}
    assert names == {"a", "b", "c"}


async def test_create_share_and_view_via_public_endpoint(client: AsyncClient) -> None:
    token = await _register(client)
    cid, msgs = await _channel_with_messages(client, token, 3)
    headers = {"Authorization": f"Bearer {token}"}

    block = (
        await client.post(
            f"/api/v1/channels/{cid}/blocks",
            json={
                "name": "shareable",
                "start_message_id": msgs[0]["id"],
                "end_message_id": msgs[2]["id"],
            },
            headers=headers,
        )
    ).json()

    share = (
        await client.post(
            f"/api/v1/blocks/{block['id']}/share",
            json={"expires_in_days": 7},
            headers=headers,
        )
    ).json()
    assert share["token"]
    assert share["expires_at"]

    # Public endpoint — no Authorization header
    r = await client.get(f"/api/v1/share/{share['token']}")
    assert r.status_code == 200
    body = r.json()
    assert body["name"] == "shareable"
    assert [m["body"] for m in body["messages"]] == ["msg-00", "msg-01", "msg-02"]


async def test_public_share_rejects_invalid_token(client: AsyncClient) -> None:
    r = await client.get("/api/v1/share/not.a.real.token")
    assert r.status_code == 401


async def test_public_share_rejects_expired_token(client: AsyncClient) -> None:
    token = await _register(client)
    cid, msgs = await _channel_with_messages(client, token, 2)
    headers = {"Authorization": f"Bearer {token}"}

    block = (
        await client.post(
            f"/api/v1/channels/{cid}/blocks",
            json={
                "name": "x",
                "start_message_id": msgs[0]["id"],
                "end_message_id": msgs[1]["id"],
            },
            headers=headers,
        )
    ).json()

    # Hand-craft an already-expired share token
    expired = jwt.encode(
        {
            "type": "share",
            "block_id": block["id"],
            "iat": int((datetime.now(tz=timezone.utc) - timedelta(days=2)).timestamp()),
            "exp": int((datetime.now(tz=timezone.utc) - timedelta(days=1)).timestamp()),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    r = await client.get(f"/api/v1/share/{expired}")
    assert r.status_code == 401


async def test_public_share_rejects_non_share_jwt(client: AsyncClient) -> None:
    token = await _register(client)
    r = await client.get(f"/api/v1/share/{token}")
    assert r.status_code == 401


async def test_block_endpoints_require_auth(client: AsyncClient) -> None:
    r = await client.get(f"/api/v1/blocks/{uuid.uuid4()}")
    assert r.status_code == 401
    r = await client.get(f"/api/v1/channels/{uuid.uuid4()}/blocks")
    assert r.status_code == 401
    r = await client.post(
        f"/api/v1/channels/{uuid.uuid4()}/blocks",
        json={
            "name": "x",
            "start_message_id": str(uuid.uuid4()),
            "end_message_id": str(uuid.uuid4()),
        },
    )
    assert r.status_code == 401
