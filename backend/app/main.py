from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.core.limiter import limiter
from app.routers import auth, blocks, channels, messages, users, ws

app = FastAPI(title="Linger", version="0.7.0")

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(channels.router, prefix="/api/v1/channels", tags=["channels"])
app.include_router(messages.router, prefix="/api/v1", tags=["messages"])
app.include_router(blocks.router, prefix="/api/v1", tags=["blocks"])
app.include_router(blocks.public_router, prefix="/api/v1/share", tags=["share"])
app.include_router(ws.router, tags=["ws"])


@app.get("/health")
async def health() -> dict[str, bool]:
    return {"ok": True}
