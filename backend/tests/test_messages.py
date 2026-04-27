import json
import uuid

import redis.asyncio as redis_async
from httpx import AsyncClient

from app.config import settings


async def _register(client: AsyncClient) -> str:
    email = f"test-{uuid.uuid4().hex[:12]}@example.com"
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correcthorsebattery", "display_name": "T"},
    )
    return r.json()["access_token"]


async def _channel(client: AsyncClient, token: str) -> str:
    name = f"ch-{uuid.uuid4().hex[:12]}"
    r = await client.post(
        "/api/v1/channels",
        json={"name": name},
        headers={"Authorization": f"Bearer {token}"},
    )
    return r.json()["id"]


async def test_send_message_happy_path(client: AsyncClient) -> None:
    token = await _register(client)
    cid = await _channel(client, token)

    r = await client.post(
        f"/api/v1/channels/{cid}/messages",
        json={"body": "hello world"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["body"] == "hello world"
    assert body["channel_id"] == cid
    assert body["author_id"]
    assert body["id"]
    assert body["created_at"]


async def test_send_message_to_unknown_channel_returns_404(client: AsyncClient) -> None:
    token = await _register(client)
    fake = str(uuid.uuid4())

    r = await client.post(
        f"/api/v1/channels/{fake}/messages",
        json={"body": "x"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 404


async def test_send_message_requires_auth(client: AsyncClient) -> None:
    r = await client.post(
        f"/api/v1/channels/{uuid.uuid4()}/messages", json={"body": "x"}
    )
    assert r.status_code == 401


async def test_send_message_validates_length(client: AsyncClient) -> None:
    token = await _register(client)
    cid = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    r_empty = await client.post(
        f"/api/v1/channels/{cid}/messages", json={"body": ""}, headers=headers
    )
    assert r_empty.status_code == 422

    r_long = await client.post(
        f"/api/v1/channels/{cid}/messages",
        json={"body": "x" * 2001},
        headers=headers,
    )
    assert r_long.status_code == 422


async def test_list_messages_returns_newest_first(client: AsyncClient) -> None:
    token = await _register(client)
    cid = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    for body in ["one", "two", "three"]:
        await client.post(
            f"/api/v1/channels/{cid}/messages", json={"body": body}, headers=headers
        )

    r = await client.get(f"/api/v1/channels/{cid}/messages", headers=headers)
    assert r.status_code == 200
    bodies = [m["body"] for m in r.json()]
    assert bodies == ["three", "two", "one"]


async def test_list_messages_pagination_with_before_cursor(client: AsyncClient) -> None:
    token = await _register(client)
    cid = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(20):
        await client.post(
            f"/api/v1/channels/{cid}/messages",
            json={"body": f"msg-{i:02d}"},
            headers=headers,
        )

    page1 = (
        await client.get(f"/api/v1/channels/{cid}/messages?limit=5", headers=headers)
    ).json()
    assert [m["body"] for m in page1] == ["msg-19", "msg-18", "msg-17", "msg-16", "msg-15"]

    cursor = page1[-1]["id"]
    page2 = (
        await client.get(
            f"/api/v1/channels/{cid}/messages?limit=5&before={cursor}", headers=headers
        )
    ).json()
    assert [m["body"] for m in page2] == ["msg-14", "msg-13", "msg-12", "msg-11", "msg-10"]


async def test_list_messages_isolated_per_channel(client: AsyncClient) -> None:
    token = await _register(client)
    headers = {"Authorization": f"Bearer {token}"}
    cid_a = await _channel(client, token)
    cid_b = await _channel(client, token)

    await client.post(
        f"/api/v1/channels/{cid_a}/messages", json={"body": "in a"}, headers=headers
    )
    await client.post(
        f"/api/v1/channels/{cid_b}/messages", json={"body": "in b"}, headers=headers
    )

    msgs_a = (
        await client.get(f"/api/v1/channels/{cid_a}/messages", headers=headers)
    ).json()
    msgs_b = (
        await client.get(f"/api/v1/channels/{cid_b}/messages", headers=headers)
    ).json()

    assert [m["body"] for m in msgs_a] == ["in a"]
    assert [m["body"] for m in msgs_b] == ["in b"]


async def test_list_messages_rejects_invalid_cursor(client: AsyncClient) -> None:
    token = await _register(client)
    cid = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.get(
        f"/api/v1/channels/{cid}/messages?before={uuid.uuid4()}", headers=headers
    )
    assert r.status_code == 400


async def test_list_messages_limit_bounds(client: AsyncClient) -> None:
    token = await _register(client)
    cid = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    r_zero = await client.get(f"/api/v1/channels/{cid}/messages?limit=0", headers=headers)
    assert r_zero.status_code == 422

    r_too_big = await client.get(
        f"/api/v1/channels/{cid}/messages?limit=101", headers=headers
    )
    assert r_too_big.status_code == 422


async def test_send_message_publishes_to_redis(client: AsyncClient) -> None:
    """REST send -> Redis PUBLISH on channel:{cid}. Subscribes via raw redis client
    in the test, sends via REST, expects to receive the envelope."""
    token = await _register(client)
    cid = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    r = redis_async.from_url(settings.redis_url, decode_responses=True)
    pubsub = r.pubsub()
    await pubsub.subscribe(f"channel:{cid}")

    # The first message back is the subscribe ack; drain it.
    confirm = await pubsub.get_message(timeout=2.0)
    assert confirm is not None and confirm["type"] == "subscribe"

    await client.post(
        f"/api/v1/channels/{cid}/messages",
        json={"body": "broadcast me"},
        headers=headers,
    )

    msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=5.0)
    assert msg is not None, "did not receive a publish within 5s"
    assert msg["type"] == "message"
    payload = json.loads(msg["data"])
    assert payload["body"] == "broadcast me"
    assert payload["channel_id"] == cid

    await pubsub.aclose()
    await r.aclose()
