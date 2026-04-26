from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, messages, ws

app = FastAPI(title="Linger", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(messages.router, prefix="/api/v1", tags=["messages"])
app.include_router(ws.router, tags=["ws"])


@app.get("/health")
async def health() -> dict[str, bool]:
    return {"ok": True}
