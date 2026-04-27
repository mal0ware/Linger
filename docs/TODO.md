# Linger — Active TODO

**Current focus:** v0.3 (channels + REST messaging) · **Last updated:** 2026-04-26

---

## v0.2 — Auth (DONE)

Shipped. Highlights:
- `users` table + first Alembic migration (`b6d247047502`)
- `POST /api/v1/auth/register` — Argon2id hashing, returns JWT pair
- `POST /api/v1/auth/login` — timing-attack-safe (runs a hash verify even when the email doesn't exist), 5/minute rate limit
- `POST /api/v1/auth/refresh` — type-checked refresh → new access token
- `GET /api/v1/users/me` — JWT-protected, returns current user
- 14 tests green using `httpx.AsyncClient` + per-test engine with `NullPool`

Skipped intentionally (will revisit):
- Refresh-token rotation (currently the same refresh token is reusable until expiry — fine for v0.2, will rotate at v0.5)
- Redis-backed rate limit storage (in-memory works for one process; switch at v0.4 when Redis goes live for pub/sub anyway)
- Production-grade test isolation (tests share the dev Postgres; OK for now, will use a dedicated test DB or transaction rollback fixture later)
- Email verification, password reset, account lockout (v0.6+)

---

## v0.3 — Channels & REST messaging

**Goal:** a logged-in user can create a channel, post a message, and read message history.

### Schema

- [ ] `Channel` SQLAlchemy model: `id` (uuid), `name` (text, unique), `created_by` (fk users.id), `created_at`
- [ ] `Message` SQLAlchemy model: `id` (uuid), `channel_id` (fk), `author_id` (fk users.id), `body` (text), `created_at`
- [ ] Composite index on `(channel_id, created_at desc)` for "latest N messages" queries
- [ ] Alembic migration generated + applied

### Endpoints

- [ ] `POST /api/v1/channels` — auth-required, takes `{name}`, returns the new channel
- [ ] `GET /api/v1/channels` — auth-required, returns all channels
- [ ] `POST /api/v1/channels/{id}/messages` — auth-required, takes `{body}`, returns the saved message
- [ ] `GET /api/v1/channels/{id}/messages?before=<id>&limit=50` — keyset pagination

### Tests

- [ ] Create channel + duplicate-name rejection
- [ ] Send message + verify persistence
- [ ] Pagination correctness (insert 100 messages, page through)
- [ ] All endpoints reject missing/invalid tokens with 401

### Out of scope for v0.3

- Real-time delivery (that's v0.4)
- Message edit/delete (deliberately deferred per PRD)
- DM channels, private channels, roles

---

## Open questions / decisions to make

- [ ] Channel naming rules — alphanumeric + dashes? case sensitivity? max length?
- [ ] Should channels be globally accessible to any logged-in user (matches Discord "server" semantics in a single-tenant world), or do we need a `channel_members` table from the start? Recommendation: global-for-everyone in v0.3, add membership at v0.6.
- [ ] Pagination cursor format — opaque token vs raw `(id, created_at)`? Recommendation: opaque base64 of the tuple. (Why: lets us change internal representation later without breaking clients.)
