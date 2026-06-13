# Linger — Revival Plan

**Last updated:** 2026-06-13 · **Verdict: worth reviving, with a narrow scope.**

This document is an honest assessment of where the project stands, what it would take to
make the "Discord ergonomics, Bloomberg data-handling" positioning real, and what to cut
to get there.

---

## 1. Where the project actually stands

### Verified live against real infrastructure (2026-06-13)

The stack was brought up and exercised end to end against real datastores — not mocks,
not CI history, a fresh local run:

- `docker compose up -d` brought up **Postgres 16 + Redis 7**; both reported `healthy`
  before anything else ran. `alembic upgrade head` applied all three migrations to revision
  `cdbf3644b217`, creating the `users`, `channels`, `messages`, and `chat_blocks` tables.
  A full `alembic downgrade base` → `upgrade head` round-trip confirmed the migrations are
  reversible.
- The complete backend suite ran **green against the live Postgres + Redis**:
  **57 passed** (`test_auth` 9, `test_blocks` 11, `test_channels` 8, `test_export` 7,
  `test_health` 1, `test_messages` 10, `test_seed` 3, `test_users` 4, `test_ws` 4) in
  ~13.7s. The four WebSocket tests exercise the real Redis pub/sub path; the export test
  streams from real Postgres.
- `backend/scripts/seed_demo.py` ran against the live DB: on a clean schema it created
  **3 users + 1 channel + 9 messages**; a second run created nothing (idempotent), proving
  the upsert behaviour.
- The live end-to-end loop was driven against the running stack with headless Chrome (the
  production `next start` build talking to the live `uvicorn` backend, no request stubbing):
  registered a fresh user through the `/register` UI, signed out, signed in the seeded demo
  user on `/login`, opened `#market-watch`, confirmed the full 9-message seed conversation
  rendered, then posted a new message through the composer and watched it arrive over the
  live WebSocket. The DB afterward held 4 users / 1 channel / 10 messages, confirming the
  REST write and the registration both landed.
- The screenshots in `docs/screenshots/` (`login.png`, `chat.png`) are captured from this
  live run — the populated chat shot includes the message posted through the UI and
  delivered back over the WebSocket.
- The Next.js 16 frontend type-checks (`tsc --noEmit`, zero errors) and builds
  (`next build`, all seven routes compile).

### Standing CI caveat

`ruff check .` is a hard CI step, and the committed tree still carries **38** pre-existing
lint findings (verified in this pass) across `alembic/`, `app/routers/`, `app/models/`,
`app/core/`, and `tests/`
(`B008` for FastAPI `Depends`/`Query` defaults, `UP007`/`UP035`/`UP017` modernizations,
`I001` import ordering, a few `E501`, and `SIM105`/`SIM117`). Until those are swept, the
`ruff` step is red regardless of this branch. The new files match the existing `timezone.utc`
convention for consistency and add only one finding (a single `UP017` identical to the eight
already in the models/security); the line-length issues they briefly introduced were fixed.
Most of these are auto-fixable (`ruff check --fix`, with `B008` being the main manual one) and
should land in a dedicated cleanup before relying on CI as a gate.

This is not vaporware. v0.2 through v0.7 shipped what the roadmap promised, with tests.

### What is missing or weak

| Gap | Severity | Notes |
|-----|----------|-------|
| No channel membership or permissions | High | Every logged-in user sees every channel and every message. Fine for a single-team deployment, fatal for anything multi-tenant. |
| WS auth via JWT in query string | High | Tokens leak into server logs and proxies. Known debt since v0.4. |
| Refresh token in `localStorage` | Medium | PRD called for HttpOnly cookie; frontend shipped with localStorage. XSS → account takeover. |
| No deploy story | Medium | docker-compose is dev-only; no production compose file, no reverse proxy, no TLS guidance. |
| No scroll-back pagination in the UI | Medium | Backend supports keyset pagination; the channel view only shows the latest 50 messages. |
| No message edit/delete | Low | Intentional (immutability is part of the audit-trail pitch), but soft delete is table stakes eventually. |
| No search | Low | Deferred to post-1.0; export partially compensates. |
| Share tokens are irrevocable | Low | Valid until expiry; no denylist. Acceptable for now, document it. |

### The honest framing

Linger today is a well-built generic chat app with two genuinely differentiated features
(bulk export, chat blocks) and one promised differentiator that does not exist yet
(embedded external feeds). Chat is a commodity; nobody switches for export alone. The
Bloomberg comparison in the README is only defensible once external real-time data
actually flows through a channel. v0.8 is therefore not "the next milestone" — it is the
reason the project exists.

---

## 2. v0.8 — External real-time feeds (the make-or-break release)

Goal: a channel can subscribe to an external real-time source, and events from that
source appear in the message stream as a distinct message kind — persisted, exportable,
and block-able exactly like human messages. That last clause is the differentiator: a
saved chat block that interleaves analyst commentary with the market events being
discussed is something neither Discord nor Slack can produce.

### Design decisions (resolving the open questions in TODO.md)

1. **Same `messages` table, with a `kind` column** (`human` | `feed`) plus a nullable
   `meta` JSONB column for source attribution (`source`, `source_url`, `external_id`).
   Separate-table purity is not worth losing free interop with export, blocks, pagination,
   and WS fan-out. One migration, default `kind='human'`, fully backward compatible.
2. **Adapters run in-process** as asyncio tasks supervised by the FastAPI lifespan. They
   publish through the existing path (INSERT → Redis PUBLISH), so delivery, persistence,
   and fan-out are already tested code. Split into a worker process only when an adapter
   misbehaves badly enough to force it.
3. **Feeds are channel-level subscriptions** stored in a `feed_subscriptions` table
   (channel_id, adapter, config JSONB, created_by, enabled). Created by any authenticated
   user in v0.8 (consistent with current channel permissions; revisit with membership).
4. **Adapters authenticate as a system user** (`feeds@system.linger`, unloginable —
   password hash column null-equivalent). No new auth machinery; messages get a real
   `author_id` and render with a "feed" badge.
5. **Backpressure:** per-subscription token bucket (default 1 msg/sec, burst 10) with
   drop-and-summarize (".. 47 events suppressed") above it. This is non-negotiable for
   anything ticker-shaped.

### Slices and estimates

Estimates assume one developer, focused evenings/weekends pace, including tests.

| Slice | Scope | Estimate |
|-------|-------|----------|
| v0.8.0 — plumbing | `kind` + `meta` migration, system user, `feed_subscriptions` table + CRUD endpoints, adapter supervisor skeleton, rate limiting | 4–5 days |
| v0.8.1 — RSS adapter | Poll-diff-publish, configurable interval, dedup by `external_id`; demo target: HN front page or a CVE feed | 2–3 days |
| v0.8.2 — market data adapter | One WebSocket source with a free, unauthenticated feed (Coinbase or Binance public ticker — equities licensing is a swamp; crypto makes the demo honest and free) | 3–4 days |
| v0.8.3 — frontend rendering | Distinct visual treatment for `kind=feed` (compact rows, source badge, link-out), subscription management UI on the channel page | 3–4 days |

**Total: roughly 12–16 days of focused work to a demoable v0.8.**

The demo that sells it: a `#market-watch` channel where a live BTC ticker streams in
while two people discuss it, then a chat block of "the 90 seconds around the spike —
commentary plus data" is exported to Markdown and shared via signed URL.

---

## 3. Hardening before any public deployment

Not needed for a localhost demo; needed before inviting strangers.

| Item | Estimate |
|------|----------|
| WS auth: short-lived one-time ticket endpoint instead of JWT in query string | 1–2 days |
| Refresh token → HttpOnly cookie + CSRF posture | 1–2 days |
| Channel membership (join/invite, messages visible to members only) | 3–4 days |
| Production compose file + Caddy (TLS) + non-default secrets enforcement (refuse to boot with `dev-only-change-me`) | 1–2 days |
| Rate limiting beyond `/login` (register, message send) | 1 day |

**Total: roughly 7–11 days.** Sequence this *after* v0.8 — the feature proves the thesis;
hardening protects a deployment that does not exist yet. Exception: the
non-default-secret boot check is an hour of work and should go in immediately.

---

## 4. What to cut

Explicitly not on the path, regardless of how the above goes:

- **E2EE** — kills server-side export and search, the two features that justify the
  project. PRD §8 already leaned no; make it final.
- **Voice/video, mobile apps, federation** — different projects entirely.
- **Direct messages** — post-1.0 at the earliest; a research-team tool survives without DMs.
- **Full-text search** — Postgres FTS is cheap to add later; export covers the audit-trail
  use case today. Defer.
- **Soft delete / edit history** — immutability is currently a feature ("conversations as
  evidence"). Revisit only when a real user asks.
- **Share-token revocation** — document the limitation; build a denylist only if shared
  blocks see real use.

---

## 5. Sequence summary

1. **Now (this branch):** seed script, live-app screenshots, this plan — and a verified
   live run (stack up, 57 real-DB tests green, seeded demo, end-to-end UI loop). The repo
   demos in five minutes from clone.
2. **v0.8.0 → v0.8.3** (~12–16 days): external feeds, RSS + crypto ticker, feed-aware UI.
   This is the release worth announcing.
3. **Hardening pass** (~7–11 days): WS ticket auth, cookie refresh, membership, production
   compose. Gates any public instance.
4. **v0.9:** UI scroll-back pagination, per-block export, the small debts list.

If v0.8 ships and the demo lands flat with the target personas (quant/threat-intel/research
teams), that is signal too: archive with a clean README rather than drifting into building
another generic chat app.
