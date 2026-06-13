from collections.abc import AsyncIterator

import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.models.channel import Channel
from app.models.message import Message
from app.models.user import User
from app.seed import DEMO_CHANNEL, DEMO_MESSAGES, DEMO_PASSWORD, DEMO_USERS, seed_demo


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    try:
        async with sessionmaker() as session:
            yield session
    finally:
        await engine.dispose()


async def test_seed_creates_users_channel_and_messages(db: AsyncSession) -> None:
    await seed_demo(db)

    for email, display_name in DEMO_USERS:
        user = await db.scalar(select(User).where(User.email == email))
        assert user is not None, f"missing demo user {email}"
        assert user.display_name == display_name

    channel = await db.scalar(select(Channel).where(Channel.name == DEMO_CHANNEL))
    assert channel is not None

    count = await db.scalar(
        select(func.count()).select_from(Message).where(Message.channel_id == channel.id)
    )
    assert count >= len(DEMO_MESSAGES)


async def test_seed_is_idempotent(db: AsyncSession) -> None:
    await seed_demo(db)  # ensure data exists
    second = await seed_demo(db)

    assert second.users_created == 0
    assert second.channel_created is False
    assert second.messages_created == 0


async def test_seeded_user_can_log_in(client: AsyncClient, db: AsyncSession) -> None:
    await seed_demo(db)

    email = DEMO_USERS[0][0]
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": DEMO_PASSWORD},
    )
    assert r.status_code == 200, r.text
    assert r.json()["user"]["email"] == email
