# Linger

A secure, real-time chat platform aimed at researchers, analysts, and teams who treat conversations as data.

Linger borrows the live-chat ergonomics of Discord and the data-density of a Bloomberg terminal: messages stream in real time over WebSockets, every message is persisted server-side, entire conversations can be retrieved or exported in bulk without scroll-and-wait, and contiguous **chat blocks** can be named and shared via signed off-platform URLs.

**Current version:** v0.7 — chat blocks with off-platform shareable signed URLs.

---

## Screenshots

| Sign in | Live channel |
|---------|--------------|
| ![Linger sign-in screen](docs/screenshots/login.png) | ![Linger channel view](docs/screenshots/chat.png) |

Both shots are captured from the running stack — the production Next.js build talking to the live FastAPI backend over real Postgres and Redis, with no request stubbing. The channel view shows the demo dataset produced by [`backend/scripts/seed_demo.py`](backend/scripts/seed_demo.py) (a `#market-watch` channel and a short multi-party conversation) plus a message posted through the UI and delivered live over the WebSocket. Regenerate end to end with [`frontend/scripts/capture_screenshots.mjs`](frontend/scripts/capture_screenshots.mjs) against a running backend + frontend.

---

## What's shipped

| Version | What it gave you |
|---------|------------------|
| v0.1 | Repo scaffolding, FastAPI skeleton, Docker dev infra |
| v0.2 | Auth — register / login / refresh / users-me, Argon2id + JWT |
| v0.3 | Channels + REST messaging with keyset pagination |
| v0.4 | Real-time WebSocket delivery via Redis pub/sub |
| v0.5 | Next.js 16 frontend MVP (login + channels + live messages) |
| v0.6 | Bulk channel export — JSON, plain text, Markdown |
| v0.7 | **Chat blocks** — name a contiguous message range, share it via a signed expirable URL |

Next up: **v0.8 — embedded external real-time feeds** (research/spec phase). See [`docs/ROADMAP.md`](docs/ROADMAP.md) for the full plan.

---

## Stack

- **Backend:** FastAPI · Python 3.12 · SQLAlchemy 2.x · Alembic migrations
- **Datastores:** Postgres 16 · Redis 7
- **Auth:** Argon2id password hashing · JWT access + refresh tokens
- **Real-time:** WebSockets with Redis pub/sub for fan-out
- **Frontend:** Next.js 16 · React · TypeScript

---

## Quickstart (dev)

You need Docker Desktop, Python 3.12, and Node 20+.

```bash
# 1. Bring up Postgres + Redis
docker compose up -d

# 2. Backend
cd backend
python -m venv .venv
source .venv/Scripts/activate     # Git Bash on Windows
# or:  source .venv/bin/activate  # Linux / macOS / WSL bash
pip install -e ".[dev]"
cp ../.env.example ../.env
alembic upgrade head
python scripts/seed_demo.py          # optional: demo user, channel, conversation
uvicorn app.main:app --reload
# Backend at http://localhost:8000  ·  Docs at http://localhost:8000/docs
# Demo login (after seeding): demo@linger.dev / linger-demo

# 3. Frontend (separate terminal)
cd frontend
npm install
npm run dev
# Frontend at http://localhost:3000
```

See [`frontend/README.md`](frontend/README.md) for frontend-specific details.

---

## API surface

The full API spec is auto-generated at `/docs` once the backend is running. Quick map of what's there:

| Router | Endpoints | Purpose |
|--------|-----------|---------|
| `auth` | `POST /register`, `POST /login`, `POST /refresh` | Account creation + token issuance |
| `users` | `GET /me`, etc. | Authenticated user lookup |
| `channels` | `POST /channels`, `GET /channels` | Channel CRUD |
| `messages` | `POST /channels/{id}/messages`, `GET /channels/{id}/messages?before=&limit=` | Send + paginated history |
| `blocks` | `POST /channels/{id}/blocks`, `GET /blocks/{id}` | Create + retrieve named chat blocks |
| `ws` | `WS /ws/{channel_id}?token=` | Real-time message delivery |
| *export* | `GET /channels/{id}/export?format=json\|text\|markdown` | Streaming bulk export |

Shared block URLs (`/share/{token}`) are public-ish with signed expirable tokens — no login required by the recipient.

---

## Project layout

```
backend/
  app/
    core/       # config, db session, security, ws hub
    models/     # SQLAlchemy: User, Channel, Message, Block
    routers/    # auth, users, channels, messages, blocks, ws
    schemas/    # Pydantic request/response models
  alembic/      # schema migrations
  tests/        # pytest — one test file per router
frontend/
  src/app/      # Next.js App Router pages: /, /login, /register, /c/[id], /c/[id]/b/[blockId], /share/[token]
  src/lib/      # API client, auth helpers, WS reconnect
docs/
  PRD.md            # what we're building and why
  TECH_STACK.md     # choices and rationale
  ARCHITECTURE.md   # components + data flow
  ROADMAP.md        # versioned milestones
  TODO.md           # concrete next actions
docker-compose.yml  # Postgres + Redis for local dev
```

---

## Testing

```bash
cd backend
pytest
```

Test coverage exists for every router: `test_auth`, `test_blocks`, `test_channels`, `test_export`, `test_health`, `test_messages`, `test_users`, `test_ws`.

---

## Documentation

- [`docs/PRD.md`](docs/PRD.md) — product requirements and motivation
- [`docs/TECH_STACK.md`](docs/TECH_STACK.md) — stack choices and rationale, including a comparison to Discord's stack
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — components and data flow
- [`docs/ROADMAP.md`](docs/ROADMAP.md) — versioned milestones
- [`docs/TODO.md`](docs/TODO.md) — concrete next actions

---

## License

MIT. See [`LICENSE`](LICENSE).
