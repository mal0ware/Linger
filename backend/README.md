# Linger backend

FastAPI + SQLAlchemy + Redis. Python 3.12.

## Layout

```
app/
  main.py        FastAPI entrypoint, mounts routers, sets up CORS
  config.py      Settings loaded from .env via pydantic-settings
  db.py          Async SQLAlchemy engine + session dependency
  deps.py        Shared dependencies (current user)
  core/
    security.py    Password hashing (Argon2id) and JWT encode/decode
    share_token.py Signed, expiring tokens for shared blocks
    limiter.py     In-memory login rate limit
    pubsub.py      Redis pub/sub for WebSocket fan-out
  models/        SQLAlchemy models: User, Channel, Message, ChatBlock
  schemas/       Pydantic request/response shapes
  routers/
    auth.py      /api/v1/auth/*
    users.py     /api/v1/users/*
    channels.py  /api/v1/channels/*, including export
    messages.py  /api/v1/channels/{id}/messages
    blocks.py    chat blocks, block export, and the public share endpoint
    ws.py        /ws/{channel_id}
tests/           62 tests; they need Postgres and Redis running
```

## Run it

Start Postgres and Redis first (`docker compose up -d --wait` from the repo root), and copy `.env.example` to `.env` there.

```bash
python -m venv .venv
source .venv/Scripts/activate     # Git Bash
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Then open `http://localhost:8000/docs`.

## Tests

```bash
pytest        # needs Postgres and Redis running
```

## Lint / format

```bash
ruff check .
ruff format .
```
