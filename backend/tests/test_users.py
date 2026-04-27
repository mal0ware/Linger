import uuid

from httpx import AsyncClient


def _unique_email() -> str:
    return f"test-{uuid.uuid4().hex[:12]}@example.com"


async def _register(client: AsyncClient) -> dict:
    email = _unique_email()
    return (
        await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": "correcthorsebattery", "display_name": "Tester"},
        )
    ).json()


async def test_me_returns_current_user(client: AsyncClient) -> None:
    reg = await _register(client)

    r = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {reg['access_token']}"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["email"] == reg["user"]["email"]
    assert body["display_name"] == "Tester"
    assert body["id"] == reg["user"]["id"]
    assert "password_hash" not in body


async def test_me_rejects_missing_token(client: AsyncClient) -> None:
    r = await client.get("/api/v1/users/me")
    assert r.status_code == 401


async def test_me_rejects_invalid_token(client: AsyncClient) -> None:
    r = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer not.a.real.token"},
    )
    assert r.status_code == 401


async def test_me_rejects_refresh_token_used_as_access(client: AsyncClient) -> None:
    reg = await _register(client)

    r = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {reg['refresh_token']}"},
    )
    assert r.status_code == 401
