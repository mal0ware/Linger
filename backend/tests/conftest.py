from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.core.limiter import limiter
from app.db import get_db
from app.main import app


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> None:
    storage = getattr(limiter.limiter, "storage", None) or getattr(
        limiter.limiter, "_storage", None
    )
    if storage is not None and hasattr(storage, "reset"):
        storage.reset()


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    test_engine = create_async_engine(settings.database_url, poolclass=NullPool)
    TestSession = async_sessionmaker(test_engine, expire_on_commit=False, class_=AsyncSession)

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with TestSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac
    finally:
        app.dependency_overrides.clear()
        await test_engine.dispose()
