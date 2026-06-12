# Linger — Roadmap

**Status:** v0.7 shipped · **Active:** v0.8 (research/spec phase) · **Last updated:** 2026-05-28

Versions, not dates. We ship a version when its acceptance criteria are met. Move on, do not rush.

---

## v0.1 — Repo & dev infra ✅

**Goal:** the repo exists, the planning docs exist, anyone cloning it can read the design and bring up dependencies.

**Acceptance:**
- [x] Repo scaffolded
- [x] PRD, Tech Stack, Architecture, Roadmap, TODO documents drafted
- [x] `docker compose up -d` brings Postgres and Redis up
- [x] FastAPI app starts and `/health` returns `{"ok": true}`
- [x] First commit pushed to GitHub
- [x] CI workflow runs lint + tests on every push (`.github/workflows/ci.yml`)

---

## v0.2 — Users & auth ✅

**Goal:** a user can register and log in.

**Acceptance:**
- [x] `User` SQLAlchemy model + Alembic migration
- [x] `POST /api/v1/auth/register` with Pydantic input validation
- [x] Passwords hashed with Argon2id, never stored or logged in plaintext
- [x] `POST /api/v1/auth/login` returns access + refresh tokens
- [x] `POST /api/v1/auth/refresh` issues new access token
- [x] `GET /api/v1/users/me` returns the authenticated user
- [x] Rate limit on `/login` (5 attempts/minute per IP, via slowapi)
- [x] Tests cover happy path + wrong password + expired token

---

## v0.3 — Channels & REST messaging ✅

**Goal:** a logged-in user can create a channel, post a message, and read message history.

**Acceptance:**
- [x] `Channel` and `Message` models + migrations
- [x] `POST /api/v1/channels`, `GET /api/v1/channels`
- [x] `POST /api/v1/channels/{id}/messages`
- [x] `GET /api/v1/channels/{id}/messages?before=<id>&limit=50` (keyset pagination)
- [x] Messages are immutable in v1 (no edit, no delete)
- [x] Tests cover send, fetch, pagination

---

## v0.4 — Real-time delivery ✅

**Goal:** a message sent by one client appears on every other connected client in under 250 ms.

**Acceptance:**
- [x] `WS /ws/{channel_id}?token=...` endpoint
- [x] On send: the REST handler `INSERT`s and then `PUBLISH`es to Redis
- [x] WebSocket handler `SUBSCRIBE`s and forwards each publish to its client
- [x] Auth via JWT in query string (we will move to a more secure handshake later)
- [x] Reconnect / dropped-connection handling on the server
- [x] Tests using `httpx` + `websockets` confirm fan-out works across two clients

---

## v0.5 — Frontend MVP ✅

**Goal:** a usable web client.

**Acceptance:**
- [x] Next.js project bootstrapped under `frontend/` (Next.js 16)
- [x] Login page, registration page, single channel view
- [x] WebSocket client reconnects automatically
- [x] Sent messages appear in the sender's view immediately (optimistic), confirmed by server response
- [x] Plain CSS or Tailwind, no fancy theme yet

---

## v0.6 — Bulk export ✅

**Goal:** retrieve a complete channel transcript without paging.

**Acceptance:**
- [x] `GET /api/v1/channels/{id}/export?format=json|text|markdown` streams full history
- [x] Streaming response (no buffering the whole channel into memory)
- [x] Tested against a channel with 50k+ messages

---

## v0.7 — Chat blocks ✅

**Goal:** a user can name a contiguous range of messages and share that named range.

**Acceptance:**
- [x] `chat_blocks` table: id, channel_id, start_message_id, end_message_id, name, created_by
- [x] `POST /api/v1/channels/{id}/blocks` to create
- [x] `GET /api/v1/blocks/{block_id}` returns messages in range
- [x] Each block has a public-ish URL (signed token, expirable) for sharing
- [x] Frontend: select two messages → "Save as block"
- [x] `/share/{token}` page renders the block without requiring login

---

## v0.8 — Embedded feeds (active — research/spec phase)

**Goal:** decide the model. Build a single proof-of-concept adapter (e.g., RSS).

**Open design questions:**
- Are feed messages a different table or a `kind` column?
- How does the adapter authenticate to publish into a channel?
- Are feeds owned by a user, by a channel, or global?

This version may be a design doc only.

---

## Beyond v0.8

- Soft delete + edit history
- Direct messages
- Full-text search
- Mobile (React Native)
- E2EE (probably never, see PRD §8)
