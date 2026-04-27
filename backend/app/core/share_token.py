from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings


def create_share_token(block_id: str, ttl_days: int) -> tuple[str, datetime]:
    """Issue a JWT for off-platform read access to one chat block."""
    now = datetime.now(tz=timezone.utc)
    exp = now + timedelta(days=ttl_days)
    payload = {
        "type": "share",
        "block_id": block_id,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, exp


def decode_share_token(token: str) -> str:
    """Return the block_id encoded in the token. Raises jwt.PyJWTError on
    invalid/expired/wrong-type tokens."""
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    if payload.get("type") != "share":
        raise jwt.InvalidTokenError("not a share token")
    block_id = payload.get("block_id")
    if not isinstance(block_id, str):
        raise jwt.InvalidTokenError("missing block_id claim")
    return block_id
