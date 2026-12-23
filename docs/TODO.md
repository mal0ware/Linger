# Linger — Active TODO

**Current focus:** v0.8 (embedded feeds — research/spec phase) · **Last updated:** 2026-12-23

---

## Done

### v0.1 — Repo & dev infra
Repo on GitHub, Docker Compose dev stack, planning docs.

### v0.2 — Auth
Argon2id, JWT pair, timing-safe login, 5/min rate limit on `/login`.

### v0.3 — Channels & REST messaging
`channels`, `messages` tables, Discord-style validation, keyset pagination.

### v0.4 — Real-time delivery via Redis pub/sub
WebSocket fan-out. REST send → Postgres → Redis PUBLISH → WS forwarder.

### v0.5 — Next.js frontend MVP
Login, channel list, channel view with composer + live WebSocket.

### v0.6 — Bulk channel export
Streaming `GET /channels/{id}/export?format=…`. JSON, plain text, Markdown.

### v0.7 — Chat blocks (the differentiator)

The PRD's headline feature: a contiguous range of messages saved as a first-class object, with off-platform shareable URLs.

**Backend:**
- `chat_blocks` table (`id`, `channel_id`, `name`, `start_message_id`, `end_message_id`, `created_by`, `created_at`) + Alembic migration `cdbf3644b217`
- `POST /api/v1/channels/{cid}/blocks` — create; validates both boundary messages exist and belong to this channel; reversed boundaries (user picked end first) handled gracefully
- `GET /api/v1/channels/{cid}/blocks` — list per channel
- `GET /api/v1/blocks/{block_id}` — auth-required; returns block + messages in `[start..end]` range, chronological. Range query uses Postgres tuple comparison `(created_at, id) >= lo AND <= hi` — same trick as keyset pagination
- `POST /api/v1/blocks/{block_id}/share` — issues a JWT with `{type: "share", block_id, exp}` signed with the existing `JWT_SECRET`. Default 30-day expiry, configurable 1..365.
- `GET /api/v1/share/{token}` — **public** (no auth). Mounted via a separate `APIRouter` with no `Depends(get_current_user)`, so it's obvious in code review which endpoints don't require auth. Returns 401 on invalid/expired tokens or non-share JWTs.
- 11 new tests (54 total green at the time; 62 pass now): create, list, get-with-messages, reversed endpoints, cross-channel rejection, share-and-view round trip, expired-token rejection, non-share-JWT rejection, auth requirements.

**Frontend:**
- `POST /channels/{cid}/blocks` and `/share` wired into `lib/api.ts`
- Channel page mode toggle: "view" (composer + send) vs "selecting" (clickable messages, name input + Save). Selected messages get a blue background. Save sends min/max-by-position to the API and navigates to the block page.
- Saved-blocks panel above the message list (collapsed `<details>`).
- Block detail page `/c/[id]/b/[blockId]` — message range, Share button. Share creates a token, shows a copy-to-clipboard input with the public URL.
- Public share viewer `/share/[token]` — reads via `viewSharedBlock()` which hits the public endpoint with no Authorization header. Renders messages without any sidebar or composer chrome. Anyone with the link can view.

### Skipped intentionally for v0.7

- Older-message scroll-back pagination — selection is bounded to the latest 50 messages until v0.8.
- ~~Per-block export endpoint~~ — added post-v0.7 in maintenance: `GET /api/v1/blocks/{block_id}/export?format=json|text|markdown`, mirroring the channel export (backend only; not yet wired into the frontend).
- Share-token revocation (no denylist; tokens are valid until they expire).
- Refresh-token-as-HttpOnly-cookie — currently still localStorage. Will revisit.

---

## v0.8 — Embedded feeds (next, research/spec phase)

The third PRD differentiator: server-side adapters that subscribe to external real-time sources (RSS, custom WS APIs, exchange feeds) and inject them into channels as a distinct message kind.

This version may be primarily a **design doc** rather than a feature ship. Open questions:

- [ ] Are feed messages stored in the same `messages` table with a `kind` column, or in a separate `feed_events` table joined for display? Tradeoff: same-table is simpler queries; separate-table avoids polluting the `messages` schema with feed-specific fields like `source_url`, `source_id`, etc.
- [ ] How does an adapter authenticate to publish into a channel? Options: a service account user with a long-lived API key; a per-feed shared secret; a per-channel webhook URL.
- [ ] Are feeds owned by a user, by a channel, or globally configured? Probably channel-level subscriptions.
- [ ] Do we host the adapters in the same backend process, or are they separate worker services? Hosting them in the same process is simpler for v0.8; splitting out is necessary later for isolation.
- [ ] Backpressure: what if a feed publishes 1000 events/second? Need rate-limiting / batching at the adapter level.

**Phase 1 — Pick one specific feed type to prove the pattern.** Recommendation: **RSS** because it's the simplest (poll, diff, publish). HN front page or a single security newsletter would be a clean demo target.

---

## v0.9+ preview

- v0.9 — Older-message scroll-back pagination + soft delete + edit history
- v1.0 — Direct messages, full-text search
