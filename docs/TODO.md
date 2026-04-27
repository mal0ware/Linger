# Linger — Active TODO

**Current focus:** v0.4 (real-time WebSocket delivery via Redis pub/sub) · **Last updated:** 2026-04-26

---

## Done

### v0.1 — Repo & dev infra
Repo on GitHub, Docker Compose dev stack (Postgres + Redis), planning docs.

### v0.2 — Auth
`users` table, register / login / refresh / users-me endpoints, Argon2id hashing, JWT pair, timing-attack-safe login, 5/min rate limit on /login.

### v0.3 — Channels & REST messaging
- `channels` and `messages` tables with composite index `(channel_id, created_at)`
- `POST /api/v1/channels` — Discord-style validation (lowercase, alnum + dashes/underscores, 1–100 chars), unique name
- `GET /api/v1/channels` — auth-required, ordered oldest-first
- `POST /api/v1/channels/{id}/messages` — body 1–2000 chars (Discord parity), 404 for unknown channel
- `GET /api/v1/channels/{id}/messages?before=<msg_id>&limit=N` — keyset pagination, limit clamped 1..100, newest-first ordering
- 31 tests green (9 auth, 8 channels, 9 messages, 4 me, 1 health)

---

## v0.4 — Real-time delivery (next)

**Goal:** a message sent by client A appears on every other client connected to that channel in <250 ms.

### The technical shape

The REST send endpoint already persists messages. The new piece is broadcast: after a successful `INSERT`, the API also publishes the message to a Redis channel called `channel:{id}`. A new WebSocket endpoint per-channel subscribes to that Redis channel and forwards everything down to its connected clients. Even with one backend instance today, going through Redis means horizontal scaling later costs zero refactor work — instances 2..N just subscribe to the same Redis channel and they all see the same publishes.

### Acceptance

- [ ] `WS /ws/{channel_id}?token=<access_jwt>` accepts a connection, validates the JWT, joins the channel
- [ ] Connection rejects with 4401 (custom WS close code) if token is missing/invalid/expired/refresh-typed
- [ ] On REST send: handler `INSERT`s, then `PUBLISH`es a JSON-serialized `MessageOut` to `channel:{id}`
- [ ] WebSocket handler `SUBSCRIBE`s to `channel:{id}`, forwards each Redis message to its client
- [ ] On disconnect: cleanly `UNSUBSCRIBE` and free the connection
- [ ] Test: two `httpx.AsyncClient` connections to the same channel, one sends, both observe the broadcast
- [ ] Test: token in query string is validated before `accept()` — bad tokens never reach the channel state

### Open questions

- [ ] Auth via query string (`?token=...`) vs first-frame handshake. Query string is simpler for v0.4 but logs the token in nginx access logs. First-frame is cleaner for prod. Decision: query string for v0.4, switch to first-frame at v0.5 when we have the frontend.
- [ ] Redis pub/sub at-most-once delivery — if a backend instance dies mid-broadcast, that fan-out is lost. For chat this is acceptable (the message is already persisted, the client can refetch on reconnect). Document this.
- [ ] Message ordering across clients — Redis pub/sub preserves order per publisher. Good enough.

---

## v0.5 onward (preview)

- v0.5 — Next.js frontend MVP (login, channel view, send, live receive)
- v0.6 — Bulk channel export
- v0.7 — Chat blocks (named ranges)
- v0.8 — Embedded feeds (research/spec)
