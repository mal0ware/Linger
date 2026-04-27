import json
from collections.abc import AsyncIterator

import redis.asyncio as redis

from app.config import settings


def _channel_key(channel_id: str) -> str:
    return f"channel:{channel_id}"


def _client() -> redis.Redis:
    return redis.from_url(settings.redis_url, decode_responses=True)


async def publish_message(channel_id: str, payload: dict) -> int:
    """PUBLISH a message envelope to channel:{channel_id}. Returns # subscribers reached."""
    client = _client()
    try:
        return await client.publish(_channel_key(channel_id), json.dumps(payload))
    finally:
        await client.aclose()


async def channel_subscriber(channel_id: str) -> AsyncIterator[dict]:
    """Yield JSON-decoded envelopes published to channel:{channel_id}.

    Cleans up the Redis subscription on async-iterator exit (normal completion,
    GC, or task cancellation).
    """
    client = _client()
    pubsub = client.pubsub()
    await pubsub.subscribe(_channel_key(channel_id))
    try:
        while True:
            msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if msg is not None and msg["type"] == "message":
                yield json.loads(msg["data"])
    finally:
        try:
            await pubsub.unsubscribe(_channel_key(channel_id))
        finally:
            await pubsub.aclose()
            await client.aclose()
