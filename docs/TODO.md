# Linger — Active TODO

**Current focus:** v0.6 (bulk channel export) · **Last updated:** 2026-04-26

---

## Done

### v0.1 — Repo & dev infra
Repo on GitHub, Docker Compose dev stack (Postgres + Redis), planning docs.

### v0.2 — Auth
`users` table, register / login / refresh / users-me, Argon2id, JWT pair, timing-safe login, 5/min rate limit on `/login`.

### v0.3 — Channels & REST messaging
`channels` and `messages` tables. Discord-style validation. Keyset pagination via `?before=&limit=`.

### v0.4 — Real-time delivery via Redis pub/sub
`WS /ws/{cid}?token=…`. REST send → Postgres INSERT → Redis PUBLISH → WS forwarder → connected clients.

### v0.5 — Next.js frontend MVP
- Next.js 16 (App Router) + React 19 + Tailwind 4 + TypeScript
- `src/lib/api.ts`: typed REST client with auto-refresh on 401
- `src/lib/ws.ts`: WebSocket client with exponential-backoff reconnect (4401 close = no retry)
- `src/lib/auth-context.tsx`: client-side auth state, hydrates from refresh token in localStorage on mount
- Pages: `/login`, `/register`, `/c` (channel index), `/c/[id]` (channel view with composer + live WS)
- `key={id}` remount pattern on the dynamic page so channel switches don't trip Next 16's new "no setState in effect" lint rule

### Skipped intentionally for v0.5 (revisit later)

- Refresh token in HttpOnly cookie (currently localStorage; XSS-readable). Move at v0.6 alongside backend cookie endpoint.
- Optimistic message insert on send (currently we wait for the WS echo). Reasonable to add when latency feels off.
- Older-message pagination via scroll-to-top. Will land with v0.6 export work since the GET endpoint already supports it.
- Mobile / responsive layout. Sidebar collapses on narrow screens — out of v0.5 scope.
- Markdown rendering, link auto-detection.
- Member sidebar / online-presence indicators.

---

## v0.6 — Bulk channel export (next)

**Goal:** retrieve a complete channel transcript without UI scrolling.

### Backend

- [ ] `GET /api/v1/channels/{id}/export?format=json|text|markdown` (auth-required, streamed)
- [ ] Streaming response so a 50k-message channel doesn't buffer in memory
- [ ] Test: 50k messages → response completes; reading the stream piecewise gives all of them in chronological order
- [ ] Document rate-limiting on this endpoint (it's expensive)

### Frontend

- [ ] "Export channel" button in the channel header → triggers download
- [ ] Older-message pagination on scroll-to-top (the API already supports `?before=`; just wire the scroll handler)

### Auth hardening (related)

- [ ] Add `/auth/login` and `/auth/refresh` Set-Cookie path that issues the refresh token as an HttpOnly cookie
- [ ] Frontend reads access token from JSON, drops refresh-token-in-localStorage in favor of the cookie

---

## v0.7+ preview

- v0.7 — Chat blocks: a user selects a contiguous range of messages, names it, the range becomes a referenceable object with its own URL. Exportable as text/JSON/Markdown.
- v0.8 — Embedded feeds: server-side adapters that subscribe to external real-time sources (RSS, custom WS APIs) and inject them as a distinct message kind.
