import uuid

from httpx import AsyncClient

from app.core.security import decode_token


def _unique_email() -> str:
    return f"test-{uuid.uuid4().hex[:12]}@example.com"


async def test_register_returns_tokens_and_user(client: AsyncClient) -> None:
    email = _unique_email()
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correcthorsebattery", "display_name": "Tester"},
    )
    assert r.status_code == 201, r.text
    body = r.json()

    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == email
    assert body["user"]["display_name"] == "Tester"
    assert "password_hash" not in body["user"]

    access_claims = decode_token(body["access_token"])
    refresh_claims = decode_token(body["refresh_token"])
    assert access_claims["type"] == "access"
    assert refresh_claims["type"] == "refresh"
    assert access_claims["sub"] == refresh_claims["sub"] == body["user"]["id"]


async def test_register_rejects_duplicate_email(client: AsyncClient) -> None:
    email = _unique_email()
    creds = {"email": email, "password": "correcthorsebattery", "display_name": "Tester"}

    r1 = await client.post("/api/v1/auth/register", json=creds)
    assert r1.status_code == 201

    r2 = await client.post("/api/v1/auth/register", json=creds)
    assert r2.status_code == 409
    assert r2.json()["detail"] == "email already registered"


async def test_register_rejects_short_password(client: AsyncClient) -> None:
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": _unique_email(), "password": "short", "display_name": "Tester"},
    )
    assert r.status_code == 422


async def test_login_happy_path(client: AsyncClient) -> None:
    email = _unique_email()
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correcthorsebattery", "display_name": "Tester"},
    )

    r = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "correcthorsebattery"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["access_token"]
    assert body["user"]["email"] == email


async def test_login_wrong_password_returns_401(client: AsyncClient) -> None:
    email = _unique_email()
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "correcthorsebattery", "display_name": "Tester"},
    )

    r = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": "wrongwrongwrong"}
    )
    assert r.status_code == 401


async def test_login_unknown_email_returns_401(client: AsyncClient) -> None:
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": _unique_email(), "password": "doesntmatter"},
    )
    assert r.status_code == 401


async def test_refresh_returns_new_access_token(client: AsyncClient) -> None:
    email = _unique_email()
    reg = (
        await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": "correcthorsebattery", "display_name": "Tester"},
        )
    ).json()

    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": reg["refresh_token"]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert decode_token(body["access_token"])["type"] == "access"


async def test_refresh_rejects_access_token_used_as_refresh(client: AsyncClient) -> None:
    email = _unique_email()
    reg = (
        await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": "correcthorsebattery", "display_name": "Tester"},
        )
    ).json()

    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": reg["access_token"]})
    assert r.status_code == 401


async def test_login_rate_limited_after_5_attempts(client: AsyncClient) -> None:
    creds = {"email": _unique_email(), "password": "wrong-but-doesnt-matter"}
    statuses = []
    for _ in range(7):
        r = await client.post("/api/v1/auth/login", json=creds)
        statuses.append(r.status_code)

    assert statuses[:5] == [401, 401, 401, 401, 401], statuses
    assert statuses[5] == 429, statuses
