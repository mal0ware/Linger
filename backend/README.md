# Linger backend

FastAPI + SQLAlchemy + Redis. Python 3.12.

## Layout

```
app/
  main.py        FastAPI entrypoint, mounts routers, sets up CORS
  config.py      Settings loaded from .env via pydantic-settings
  db.py          Async SQLAlchemy engine + session dependency
  core/
    security.py  Password hashing (Argon2id) and JWT encode/decode
    ws_manager.py Connection registry for WebSocket fan-out
  models/        SQLAlchemy ORM models (User, Channel, Message …) — coming v0.2+
  schemas/       Pydantic request/response shapes — coming v0.2+
  routers/
    auth.py      /api/v1/auth/*  — stubbed in v0.1
    messages.py  /api/v1/channels/{id}/messages  — stubbed in v0.1
    ws.py        /ws/{channel_id}  — echo only in v0.1
tests/
  test_health.py minimal smoke test
```

## Run it

```bash
python -m venv .venv
source .venv/Scripts/activate     # Git Bash
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Then open `http://localhost:8000/docs`.

## Tests

```bash
pytest
```

## Lint / format

```bash
ruff check .
ruff format .
```
