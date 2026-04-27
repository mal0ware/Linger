import json
import uuid

from httpx import AsyncClient


async def _register(client: AsyncClient, display_name: str = "Tester") -> tuple[str, str]:
    email = f"test-{uuid.uuid4().hex[:12]}@example.com"
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correcthorsebattery", "display_name": display_name},
    )
    body = r.json()
    return body["access_token"], body["user"]["id"]


async def _channel(client: AsyncClient, token: str) -> tuple[str, str]:
    name = f"ch-{uuid.uuid4().hex[:12]}"
    r = await client.post(
        "/api/v1/channels",
        json={"name": name},
        headers={"Authorization": f"Bearer {token}"},
    )
    return r.json()["id"], name


async def _send(client: AsyncClient, token: str, cid: str, body: str) -> None:
    r = await client.post(
        f"/api/v1/channels/{cid}/messages",
        json={"body": body},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201, r.text


async def test_export_json_happy_path(client: AsyncClient) -> None:
    token, _user_id = await _register(client, display_name="Alice")
    cid, name = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    for body in ["one", "two", "three"]:
        await _send(client, token, cid, body)

    r = await client.get(f"/api/v1/channels/{cid}/export?format=json", headers=headers)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/json")
    assert f'attachment; filename="{name}.json"' in r.headers["content-disposition"]

    payload = json.loads(r.content)
    assert payload["channel"]["id"] == cid
    assert payload["channel"]["name"] == name
    assert [m["body"] for m in payload["messages"]] == ["one", "two", "three"]
    for m in payload["messages"]:
        assert m["author_name"] == "Alice"


async def test_export_text_format(client: AsyncClient) -> None:
    token, _ = await _register(client, display_name="Bob")
    cid, name = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    await _send(client, token, cid, "hello there")
    await _send(client, token, cid, "second line")

    r = await client.get(f"/api/v1/channels/{cid}/export?format=text", headers=headers)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    text = r.text
    assert text.startswith(f"# #{name}\n")
    assert "Bob: hello there\n" in text
    assert "Bob: second line\n" in text
    assert text.index("hello there") < text.index("second line")  # chronological


async def test_export_markdown_format(client: AsyncClient) -> None:
    token, _ = await _register(client, display_name="Carol")
    cid, name = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    await _send(client, token, cid, "msg-a")
    await _send(client, token, cid, "msg-b")

    r = await client.get(f"/api/v1/channels/{cid}/export?format=markdown", headers=headers)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/markdown")
    text = r.text
    assert text.startswith(f"# #{name}\n")
    assert text.count("**Carol**") == 2
    assert "msg-a" in text and "msg-b" in text
    assert text.index("msg-a") < text.index("msg-b")


async def test_export_empty_channel(client: AsyncClient) -> None:
    token, _ = await _register(client)
    cid, name = await _channel(client, token)
    headers = {"Authorization": f"Bearer {token}"}

    r = await client.get(f"/api/v1/channels/{cid}/export?format=json", headers=headers)
    assert r.status_code == 200
    payload = json.loads(r.content)
    assert payload["channel"]["name"] == name
    assert payload["messages"] == []


async def test_export_unknown_channel_returns_404(client: AsyncClient) -> None:
    token, _ = await _register(client)
    fake = uuid.uuid4()
    r = await client.get(
        f"/api/v1/channels/{fake}/export?format=json",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 404


async def test_export_requires_auth(client: AsyncClient) -> None:
    r = await client.get(f"/api/v1/channels/{uuid.uuid4()}/export?format=json")
    assert r.status_code == 401


async def test_export_rejects_unknown_format(client: AsyncClient) -> None:
    token, _ = await _register(client)
    cid, _ = await _channel(client, token)
    r = await client.get(
        f"/api/v1/channels/{cid}/export?format=html",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422
