# Linger — Active TODO

**Current focus:** v0.7 (chat blocks — the differentiator) · **Last updated:** 2026-04-26

---

## Done

### v0.1 — Repo & dev infra
Repo on GitHub, Docker Compose dev stack (Postgres + Redis), planning docs.

### v0.2 — Auth
`users` table, register / login / refresh / users-me, Argon2id, JWT pair, timing-safe login, 5/min rate limit on `/login`.

### v0.3 — Channels & REST messaging
`channels` and `messages` tables. Discord-style validation. Keyset pagination via `?before=&limit=`.

### v0.4 — Real-time delivery via Redis pub/sub
WebSocket fan-out. REST send → Postgres → Redis PUBLISH → WS forwarder → connected clients.

### v0.5 — Next.js frontend MVP
Login, channel list, channel view with composer + live WebSocket. Token model: access in memory, refresh in localStorage.

### v0.6 — Bulk channel export
- Backend: `GET /api/v1/channels/{id}/export?format=json|text|markdown` — auth-required, **streamed** via FastAPI `StreamingResponse`. SQLAlchemy `db.stream(...)` + `yield_per(100)` so a 50k-message channel never buffers in memory. JOIN onto `users` so exports include human-readable author names. Filename derived from channel name in `Content-Disposition`.
- Frontend: dropdown in channel header → fetches the export with the access token attached, blobs the response, triggers a browser download via the object-URL trick (since `<a download>` can't carry an `Authorization` header).
- 7 new tests on the export endpoint; **43 backend tests green**.

### Skipped intentionally for v0.6 (revisit later)

- HttpOnly cookie refresh token (deferred to v0.7 alongside chat-blocks UI work).
- Older-message scroll-to-top pagination (deferred to v0.7 — same scroll machinery as block selection).
- Author name lookup cache on the frontend. Currently we don't display author per message at all; once we do, we'll want a tiny in-memory map from `user_id` → `display_name`.

---

## v0.7 — Chat blocks (next, the differentiator)

**Goal:** a user selects a contiguous range of messages, names it, the range becomes a referenceable, exportable, shareable artifact with its own URL.

### Schema

- [ ] `chat_blocks` table: `id` (uuid pk), `channel_id` (fk), `name` (text 1..100), `start_message_id` (fk messages, NOT NULL), `end_message_id` (fk messages, NOT NULL), `created_by` (fk users), `created_at`. Constraint: `start_message_id` and `end_message_id` must belong to the same channel as `channel_id`. Index on `(channel_id, created_at desc)`.
- [ ] Alembic migration

### Backend endpoints

- [ ] `POST /api/v1/channels/{id}/blocks` — body `{name, start_message_id, end_message_id}`. Validates both messages exist and belong to this channel. Returns the block.
- [ ] `GET /api/v1/channels/{id}/blocks` — list blocks in this channel
- [ ] `GET /api/v1/blocks/{block_id}` — returns the block plus the messages in its range (in chronological order)
- [ ] `GET /api/v1/blocks/{block_id}/export?format=...` — same streamer as channel export, but range-scoped

### Frontend

- [ ] Multi-select on the message list: shift-click selects a range, "Save as block" prompts for a name
- [ ] Sidebar "Blocks" section under each channel
- [ ] Block detail page (`/c/[id]/b/[block_id]`) showing the message range, with its own export dropdown
- [ ] Older-message pagination — implementing range selection requires being able to scroll back through history, so this is a hard prerequisite

### Open questions

- [ ] Are blocks public-by-link (anyone with the URL can view) or auth-required? PRD §6 says "public-ish URL (signed token, expirable)". For v0.7 let's start auth-required and add signed share URLs at v0.7.5.
- [ ] What if one of the boundary messages is deleted later? v1 has no delete, so not yet a problem; the model just needs to handle it gracefully when delete arrives.

---

## v0.8+ preview

- v0.8 — Embedded feeds (server-side adapters for external real-time sources)
- v0.9 — Soft delete + edit history for messages
- v1.0 — Direct messages, full-text search
