# Linger — Roadmap

**Status:** Draft v0.1 · **Last updated:** 2026-04-26

Versions, not dates. We ship a version when its acceptance criteria are met. Move on, do not rush.

---

## v0.1 — Repo & dev infra (current)

**Goal:** the repo exists, the planning docs exist, anyone cloning it can read the design and bring up dependencies.

**Acceptance:**
- [x] Repo scaffolded
- [x] PRD, Tech Stack, Architecture, Roadmap, TODO documents drafted
- [ ] `docker compose up -d` brings Postgres and Redis up
- [ ] FastAPI app starts and `/health` returns `{"ok": true}`
- [ ] First commit pushed to GitHub
- [ ] CI workflow runs lint + tests on every push

---

## v0.2 — Users & auth

**Goal:** a user can register and log in.

**Acceptance:**
- [ ] `User` SQLAlchemy model + Alembic migration
- [ ] `POST /api/v1/auth/register` with Pydantic input validation
- [ ] Passwords hashed with Argon2id, never stored or logged in plaintext
- [ ] `POST /api/v1/auth/login` returns access + refresh tokens
- [ ] `POST /api/v1/auth/refresh` issues new access token
- [ ] `GET /api/v1/users/me` returns the authenticated user
- [ ] Rate limit on `/login` (e.g. 5 attempts/minute per IP)
- [ ] Tests cover happy path + wrong password + expired token

---

## v0.3 — Channels & REST messaging

**Goal:** a logged-in user can create a channel, post a message, and read message history.

**Acceptance:**
- [ ] `Channel` and `Message` models + migrations
- [ ] `POST /api/v1/channels`, `GET /api/v1/channels`
- [ ] `POST /api/v1/channels/{id}/messages`
- [ ] `GET /api/v1/channels/{id}/messages?before=<id>&limit=50` (keyset pagination)
- [ ] Messages are immutable in v1 (no edit, no delete)
- [ ] Tests cover send, fetch, pagination

---

## v0.4 — Real-time delivery

**Goal:** a message sent by one client appears on every other connected client in under 250 ms.

**Acceptance:**
- [ ] `WS /ws/{channel_id}?token=...` endpoint
- [ ] On send: the REST handler `INSERT`s and then `PUBLISH`es to Redis
- [ ] WebSocket handler `SUBSCRIBE`s and forwards each publish to its client
- [ ] Auth via JWT in query string (we will move to a more secure handshake later)
- [ ] Reconnect / dropped-connection handling on the server
- [ ] Tests using `httpx` + `websockets` confirm fan-out works across two clients

---

## v0.5 — Frontend MVP

**Goal:** a usable web client.

**Acceptance:**
- [ ] Next.js project bootstrapped under `frontend/`
- [ ] Login page, registration page, single channel view
- [ ] WebSocket client reconnects automatically
- [ ] Sent messages appear in the sender's view immediately (optimistic), confirmed by server response
- [ ] Plain CSS or Tailwind, no fancy theme yet

---

## v0.6 — Bulk export

**Goal:** retrieve a complete channel transcript without paging.

**Acceptance:**
- [ ] `GET /api/v1/channels/{id}/export?format=json|text|markdown` streams full history
- [ ] Streaming response (no buffering the whole channel into memory)
- [ ] Tested against a channel with 50k+ messages

---

## v0.7 — Chat blocks

**Goal:** a user can name a contiguous range of messages and share that named range.

**Acceptance:**
- [ ] `chat_blocks` table: id, channel_id, start_message_id, end_message_id, name, created_by
- [ ] `POST /api/v1/channels/{id}/blocks` to create
- [ ] `GET /api/v1/blocks/{block_id}` returns messages in range
- [ ] Each block has a public-ish URL (signed token, expirable) for sharing
- [ ] Frontend: select two messages → "Save as block"

---

## v0.8 — Embedded feeds (research/spec phase)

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
