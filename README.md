# Linger

A secure, real-time chat platform aimed at researchers, analysts, and teams who treat conversations as data.

Linger borrows the live-chat ergonomics of Discord and the data-density of a Bloomberg terminal: messages stream in real time over WebSockets, every message is persisted server-side, and entire conversations can be retrieved or exported in bulk without the scroll-and-wait pain of consumer chat apps. Future versions will let users mark contiguous **chat blocks** as first-class shareable artifacts and embed external real-time feeds inline.

This repository is in active development. v0.1 is a backend skeleton.

---

## Status

| Version | Goal | Done |
|---------|------|------|
| v0.1 | Repo scaffolding, FastAPI skeleton, Docker dev infra | in progress |
| v0.2 | User registration + JWT login | not started |
| v0.3 | Channels + REST messaging + persistence | not started |
| v0.4 | WebSocket realtime delivery (Redis pub/sub) | not started |
| v0.5 | Minimal Next.js frontend | not started |

See `docs/ROADMAP.md` for the full plan.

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
uvicorn app.main:app --reload

# Backend now running at http://localhost:8000
# Auto-generated API docs at http://localhost:8000/docs
```

Frontend bootstrap is described in `frontend/README.md`.

---

## Documentation

- `docs/PRD.md` — what we're building and why
- `docs/TECH_STACK.md` — choices and rationale, including a comparison to Discord's stack
- `docs/ARCHITECTURE.md` — components and data flow
- `docs/ROADMAP.md` — versioned milestones
- `docs/TODO.md` — concrete next actions

---

## License

TBD. Add before first public commit.
