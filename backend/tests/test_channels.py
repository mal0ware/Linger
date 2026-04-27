import uuid

from httpx import AsyncClient


async def _register(client: AsyncClient) -> str:
    email = f"test-{uuid.uuid4().hex[:12]}@example.com"
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correcthorsebattery", "display_name": "T"},
    )
    return r.json()["access_token"]


def _ch_name() -> str:
    return f"ch-{uuid.uuid4().hex[:10]}"


async def test_create_channel_happy_path(client: AsyncClient) -> None:
    token = await _register(client)
    name = _ch_name()

    r = await client.post(
        "/api/v1/channels",
        json={"name": name},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["name"] == name
    assert body["id"]
    assert body["created_by"]
    assert body["created_at"]


async def test_create_channel_lowercases_input(client: AsyncClient) -> None:
    token = await _register(client)
    upper = f"CH-{uuid.uuid4().hex[:10].upper()}"

    r = await client.post(
        "/api/v1/channels",
        json={"name": upper},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["name"] == upper.lower()


async def test_create_channel_rejects_invalid_chars(client: AsyncClient) -> None:
    token = await _register(client)
    r = await client.post(
        "/api/v1/channels",
        json={"name": "spaces and bangs!"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422


async def test_create_channel_rejects_too_long(client: AsyncClient) -> None:
    token = await _register(client)
    r = await client.post(
        "/api/v1/channels",
        json={"name": "x" * 101},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422


async def test_create_channel_rejects_duplicate(client: AsyncClient) -> None:
    token = await _register(client)
    name = _ch_name()
    headers = {"Authorization": f"Bearer {token}"}

    r1 = await client.post("/api/v1/channels", json={"name": name}, headers=headers)
    assert r1.status_code == 201

    r2 = await client.post("/api/v1/channels", json={"name": name}, headers=headers)
    assert r2.status_code == 409


async def test_create_channel_requires_auth(client: AsyncClient) -> None:
    r = await client.post("/api/v1/channels", json={"name": _ch_name()})
    assert r.status_code == 401


async def test_list_channels_returns_created_one(client: AsyncClient) -> None:
    token = await _register(client)
    name = _ch_name()
    headers = {"Authorization": f"Bearer {token}"}

    await client.post("/api/v1/channels", json={"name": name}, headers=headers)

    r = await client.get("/api/v1/channels", headers=headers)
    assert r.status_code == 200
    names = {c["name"] for c in r.json()}
    assert name in names


async def test_list_channels_requires_auth(client: AsyncClient) -> None:
    r = await client.get("/api/v1/channels")
    assert r.status_code == 401
