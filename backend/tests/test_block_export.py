import json
import uuid
from typing import Any

from httpx import AsyncClient


async def _register(client: AsyncClient, display_name: str = "Tester") -> str:
    email = f"test-{uuid.uuid4().hex[:12]}@example.com"
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correcthorsebattery", "display_name": display_name},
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


async def _block(
    client: AsyncClient,
    token: str,
    cid: str,
    start_id: str,
    end_id: str,
    name: str = "my-block",
) -> dict[str, Any]:
    r = await client.post(
        f"/api/v1/channels/{cid}/blocks",
        json={"name": name, "start_message_id": start_id, "end_message_id": end_id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201, r.text
    return r.json()


async def test_block_export_json_is_bounded_to_range(client: AsyncClient) -> None:
    token = await _register(client, display_name="Alice")
    cid, msgs = await _channel_with_messages(client, token, 5)
    block = await _block(client, token, cid, msgs[1]["id"], msgs[3]["id"])
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.get(f"/api/v1/blocks/{block['id']}/export?format=json", headers=headers)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/json")
    assert 'attachment; filename="my-block.json"' in r.headers["content-disposition"]

    payload = json.loads(r.content)
    assert payload["block"]["id"] == block["id"]
    assert payload["block"]["channel_id"] == cid
    assert payload["block"]["name"] == "my-block"
    # Only the messages inside [start..end], chronological — not the whole channel.
    assert [m["body"] for m in payload["messages"]] == ["msg-01", "msg-02", "msg-03"]
    for m in payload["messages"]:
        assert m["author_name"] == "Alice"


async def test_block_export_text_format(client: AsyncClient) -> None:
    token = await _register(client, display_name="Bob")
    cid, msgs = await _channel_with_messages(client, token, 3)
    block = await _block(client, token, cid, msgs[0]["id"], msgs[1]["id"], name="notes")
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.get(f"/api/v1/blocks/{block['id']}/export?format=text", headers=headers)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    text = r.text
    assert text.startswith("# notes\n")
    assert "Bob: msg-00\n" in text
    assert "Bob: msg-01\n" in text
    assert "msg-02" not in text  # outside the block range
    assert text.index("msg-00") < text.index("msg-01")  # chronological


async def test_block_export_markdown_format(client: AsyncClient) -> None:
    token = await _register(client, display_name="Carol")
    cid, msgs = await _channel_with_messages(client, token, 3)
    block = await _block(client, token, cid, msgs[0]["id"], msgs[2]["id"], name="digest")
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.get(
        f"/api/v1/blocks/{block['id']}/export?format=markdown", headers=headers
    )
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/markdown")
    text = r.text
    assert text.startswith("# digest\n")
    assert text.count("**Carol**") == 3
    assert text.index("msg-00") < text.index("msg-01") < text.index("msg-02")


async def test_block_export_reversed_boundaries(client: AsyncClient) -> None:
    token = await _register(client)
    cid, msgs = await _channel_with_messages(client, token, 4)
    # User picked the end message first; export must still return chronological order.
    block = await _block(client, token, cid, msgs[3]["id"], msgs[1]["id"])
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.get(f"/api/v1/blocks/{block['id']}/export?format=json", headers=headers)
    assert r.status_code == 200
    payload = json.loads(r.content)
    assert [m["body"] for m in payload["messages"]] == ["msg-01", "msg-02", "msg-03"]


async def test_block_export_sanitizes_filename(client: AsyncClient) -> None:
    token = await _register(client)
    cid, msgs = await _channel_with_messages(client, token, 2)
    block = await _block(
        client, token, cid, msgs[0]["id"], msgs[1]["id"], name='we said: "hello/world"'
    )
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.get(f"/api/v1/blocks/{block['id']}/export?format=text", headers=headers)
    assert r.status_code == 200
    disposition = r.headers["content-disposition"]
    assert 'filename="we said_ _hello_world_.txt"' in disposition


async def test_block_export_unknown_block_returns_404(client: AsyncClient) -> None:
    token = await _register(client)
    r = await client.get(
        f"/api/v1/blocks/{uuid.uuid4()}/export?format=json",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 404


async def test_block_export_requires_auth(client: AsyncClient) -> None:
    r = await client.get(f"/api/v1/blocks/{uuid.uuid4()}/export?format=json")
    assert r.status_code == 401


async def test_block_export_rejects_unknown_format(client: AsyncClient) -> None:
    token = await _register(client)
    cid, msgs = await _channel_with_messages(client, token, 2)
    block = await _block(client, token, cid, msgs[0]["id"], msgs[1]["id"])
    r = await client.get(
        f"/api/v1/blocks/{block['id']}/export?format=html",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422
