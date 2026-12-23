# Linger

A real-time chat app where you can take the conversation with you. Export a whole channel as JSON, plain text or Markdown, or save a run of messages as a block and share it with a signed link that expires.

A chat log is data. Getting it out should be one request.

**What works**

- Live messages over WebSockets, fanned out through Redis pub/sub
- History stored in Postgres with keyset pagination
- Streaming channel export
- Chat blocks with public share links (30 days by default)
- Accounts with Argon2id password hashing, JWT and a login rate limit
- 62 tests run in CI against real Postgres and Redis

**What doesn't yet**

This is a local dev project, paused at v0.7. Every signed-in user can see every channel. Share links can't be revoked. The web app shows the latest 50 messages. Don't put it on the public internet as it is.

**Stack:** Python, FastAPI, SQLAlchemy, Postgres, Redis, Next.js, TypeScript

## Versions

| Version | Goal | Done |
|---------|------|------|
| v0.1 | Repo scaffolding, FastAPI skeleton, Docker dev infra | shipped |
| v0.2 | Auth: register / login / refresh, Argon2id + JWT, login rate limit | shipped |
| v0.3 | Channels + REST messaging + keyset pagination | shipped |
| v0.4 | WebSocket realtime delivery (Redis pub/sub) | shipped |
| v0.5 | Next.js frontend MVP (login, channels, live messages) | shipped |
| v0.6 | Bulk channel export (JSON, plain text, Markdown, streaming) | shipped |
| v0.7 | Chat blocks with off-platform shareable signed URLs | shipped |
| v0.8 | Embedded feeds | research/spec phase, paused |

See `docs/ROADMAP.md` for the full plan and `docs/TODO.md` for the current state in detail.

## Run it

You need Docker Desktop, Python 3.12 and Node 20+.

```bash
docker compose up -d --wait

cd backend
python -m venv .venv
source .venv/Scripts/activate      # Linux or macOS: source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example ../.env         # then set JWT_SECRET in ../.env
alembic upgrade head
uvicorn app.main:app --reload
```

In a second terminal, from the repo root:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 and register. API docs are at http://localhost:8000/docs.

Run the backend checks locally (CI runs the same two commands):

```bash
cd backend
ruff check .
pytest        # needs the docker compose Postgres + Redis running
```

## Documentation

- `docs/PRD.md`: what we're building and why
- `docs/TECH_STACK.md`: choices and rationale, including a comparison to Discord's stack
- `docs/ARCHITECTURE.md`: components and data flow
- `docs/ROADMAP.md`: versioned milestones
- `docs/TODO.md`: concrete next actions

## License

MIT. See `LICENSE`.
