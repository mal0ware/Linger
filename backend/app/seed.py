"""Idempotent demo data seeding.

Creates a small, realistic dataset for local demos and screenshots:
three users, one channel, and a short multi-party conversation.

Safe to run repeatedly — existing rows are reused, and messages are only
inserted when the demo channel is empty.

Run via:  python scripts/seed_demo.py  (from backend/, with the venv active)
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.channel import Channel
from app.models.message import Message
from app.models.user import User

DEMO_PASSWORD = "linger-demo"  # noqa: S105 — intentionally public demo credential

# (email, display_name) — every demo user shares DEMO_PASSWORD.
DEMO_USERS: list[tuple[str, str]] = [
    ("demo@linger.dev", "Demo Analyst"),
    ("mira@linger.dev", "Mira Chen"),
    ("tomas@linger.dev", "Tomas Beck"),
]

DEMO_CHANNEL = "market-watch"

# (author_email, body) — inserted in order with staggered timestamps.
DEMO_MESSAGES: list[tuple[str, str]] = [
    (
        "mira@linger.dev",
        "Morning. 10y yield gapped 6bp at the open — anyone have the auction recap?",
    ),
    ("tomas@linger.dev", "Tail was 1.2bp, bid-to-cover 2.31. Weakest since March."),
    ("demo@linger.dev", "Dealers took 18%. That's the third soft auction in a row."),
    ("mira@linger.dev", "Saving this range as a block for the morning note."),
    ("tomas@linger.dev", "ES futures barely reacted. Equity desk hasn't priced it."),
    ("demo@linger.dev", "Or they're waiting on the CPI print. Thursday 8:30."),
    (
        "mira@linger.dev",
        "Exported yesterday's channel to markdown for the weekly recap — link is in the doc.",
    ),
    (
        "tomas@linger.dev",
        "Once feeds land, the auction results will publish straight into this channel.",
    ),
    ("demo@linger.dev", "That's the goal. Terminal in, chat out."),
]


@dataclass
class SeedResult:
    users_created: int
    channel_created: bool
    messages_created: int


async def seed_demo(db: AsyncSession) -> SeedResult:
    """Create demo users, channel, and conversation. Idempotent."""
    users_created = 0
    users_by_email: dict[str, User] = {}

    for email, display_name in DEMO_USERS:
        user = await db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                password_hash=hash_password(DEMO_PASSWORD),
                display_name=display_name,
            )
            db.add(user)
            await db.flush()
            users_created += 1
        users_by_email[email] = user

    channel = await db.scalar(select(Channel).where(Channel.name == DEMO_CHANNEL))
    channel_created = channel is None
    if channel is None:
        channel = Channel(name=DEMO_CHANNEL, created_by=users_by_email[DEMO_USERS[0][0]].id)
        db.add(channel)
        await db.flush()

    messages_created = 0
    existing = await db.scalar(
        select(func.count()).select_from(Message).where(Message.channel_id == channel.id)
    )
    if not existing:
        base = datetime.now(tz=timezone.utc) - timedelta(minutes=4 * len(DEMO_MESSAGES))
        for i, (author_email, body) in enumerate(DEMO_MESSAGES):
            db.add(
                Message(
                    channel_id=channel.id,
                    author_id=users_by_email[author_email].id,
                    body=body,
                    created_at=base + timedelta(minutes=4 * i),
                )
            )
            messages_created += 1

    await db.commit()
    return SeedResult(
        users_created=users_created,
        channel_created=channel_created,
        messages_created=messages_created,
    )
