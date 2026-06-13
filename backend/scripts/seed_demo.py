"""Seed the local database with demo data.

Usage (from backend/, venv active, Postgres up, migrations applied):

    python scripts/seed_demo.py

Creates three demo users (shared password: "linger-demo"), a #market-watch
channel, and a short conversation. Idempotent — run it as often as you like.
"""

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.seed import DEMO_CHANNEL, DEMO_PASSWORD, DEMO_USERS, seed_demo


async def main() -> None:
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    sessionmaker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    try:
        async with sessionmaker() as db:
            result = await seed_demo(db)
    finally:
        await engine.dispose()

    print(f"users created:    {result.users_created} (of {len(DEMO_USERS)})")
    print(f"channel created:  {result.channel_created} (#{DEMO_CHANNEL})")
    print(f"messages created: {result.messages_created}")
    print()
    print(f"Log in as {DEMO_USERS[0][0]} / {DEMO_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(main())
