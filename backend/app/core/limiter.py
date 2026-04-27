from slowapi import Limiter
from slowapi.util import get_remote_address

# v0.2: in-memory store. v0.4 will switch this to Redis once we add it for
# WebSocket pub/sub, so multi-instance deploys share the limit counter.
limiter = Limiter(key_func=get_remote_address)
