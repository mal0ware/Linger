# Linger

A secure, real-time chat platform aimed at researchers, analysts, and teams who treat conversations as data.

Linger borrows the live-chat ergonomics of Discord and the data-density of a Bloomberg terminal: messages stream in real time over WebSockets, every message is persisted server-side, and entire conversations can be retrieved or exported in bulk without the scroll-and-wait pain of consumer chat apps. Contiguous message ranges can be saved as first-class **chat blocks** and shared off-platform via signed URLs.

**Status: paused at v0.7.** v0.1–v0.7 shipped; v0.8 (embedded feeds) is in the research/spec phase and development is not currently active.

---

## Status

| Version | Goal | Done |
|---------|------|------|
| v0.1 | Repo scaffolding, FastAPI skeleton, Docker dev infra | shipped |
| v0.2 | Auth: register / login / refresh, Argon2id + JWT, login rate limit | shipped |
| v0.3 | Channels + REST messaging + keyset pagination | shipped |
| v0.4 | WebSocket realtime delivery (Redis pub/sub) | shipped |
| v0.5 | Next.js frontend MVP (login, channels, live messages) | shipped |
| v0.6 | Bulk channel export (JSON, plain text, Markdown, streaming) | shipped |
| v0.7 | Chat blocks with off-platform shareable signed URLs | shipped |
| v0.8 | Embedded feeds | research/spec phase — paused |

See `docs/ROADMAP.md` for the full plan and `docs/TODO.md` for the current state in detail.

---

## Quickstart (dev)

You need: Docker Desktop, Python 3.12, Node 20+.

```bash
# 1. Bring up Postgres + Redis
docker compose up -d

# 2. Backend
cd backend
python -m venv .venv
source .venv/Scripts/activate     # Git Bash on Windows
# or:  source .venv/bin/activate   # Linux / macOS / WSL bash
pip install -e ".[dev]"
cp ../.env.example ../.env
alembic upgrade head
uvicorn app.main:app --reload

# Backend now running at http://localhost:8000
# Auto-generated API docs at http://localhost:8000/docs
```

Frontend bootstrap is described in `frontend/README.md`.

Run the backend checks locally (CI runs the same two commands):

```bash
cd backend
ruff check .
pytest        # needs the docker compose Postgres + Redis running
```

---

## Documentation

- `docs/PRD.md` — what we're building and why
- `docs/TECH_STACK.md` — choices and rationale, including a comparison to Discord's stack
- `docs/ARCHITECTURE.md` — components and data flow
- `docs/ROADMAP.md` — versioned milestones
- `docs/TODO.md` — concrete next actions

---

## License

MIT — see `LICENSE`.
