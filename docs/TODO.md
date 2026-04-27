# Linger — Active TODO

**Current focus:** v0.5 (Next.js frontend MVP) · **Last updated:** 2026-04-26

---

## Done

### v0.1 — Repo & dev infra
Repo on GitHub, Docker Compose dev stack (Postgres + Redis), planning docs.

### v0.2 — Auth
`users` table, register / login / refresh / users-me endpoints, Argon2id hashing, JWT pair, timing-attack-safe login, 5/min rate limit on /login.

### v0.3 — Channels & REST messaging
`channels` and `messages` tables with composite index `(channel_id, created_at)`. Discord-conventional name validation, keyset pagination via `?before=<msg_id>&limit=N`.

### v0.4 — Real-time delivery via Redis pub/sub
- `WS /ws/{channel_id}?token=<access_jwt>`: token validated *before* `accept()`. Bad token closes with code 4401. Accepted connection spawns a forwarder task.
- Forwarder subscribes to `channel:{cid}` in Redis and forwards each publish down the WebSocket as JSON.
- REST `POST /channels/{id}/messages` `INSERT`s to Postgres, then `PUBLISH`es a JSON envelope (the same shape as `MessageOut`) to `channel:{cid}`.
- Clean lifecycle: WS disconnect → cancel forwarder → finally-block in the subscriber `UNSUBSCRIBE`s and `aclose()`s the Redis client.
- 5 new tests (4 WS auth + 1 REST→Redis publish observability). Full WS broadcast E2E (two connected clients, one sends, both receive) deferred to v0.5 because mixing sync `TestClient.websocket_connect` with async `httpx.AsyncClient` cleanly across event loops is fiddly — easier to verify with the real frontend driving it.

---

## v0.5 — Next.js frontend MVP (next)

**Goal:** a usable web client. Login, see channels, click a channel, see history, type a message, watch live messages stream in.

### Bootstrap

- [ ] `cd frontend && npx create-next-app@latest . --typescript --eslint --app --src-dir --tailwind --import-alias "@/*"`
- [ ] Add `frontend/.env.local`:
      ```
      NEXT_PUBLIC_API_BASE=http://localhost:8000/api/v1
      NEXT_PUBLIC_WS_BASE=ws://localhost:8000
      ```

### Building blocks

- [ ] `src/lib/api.ts` — typed `fetch` wrapper around the REST API. One module that knows how to attach the access token, refresh on 401, and surface typed responses.
- [ ] `src/lib/ws.ts` — WebSocket client with auto-reconnect (exponential backoff) and a tiny event-emitter API.
- [ ] `src/lib/auth.ts` — token storage. v0.5 plan: access token in memory, refresh token in `localStorage` (will move to HttpOnly cookie at v0.6 once we wire the backend's cookie support).

### Pages

- [ ] `/login` and `/register` — email + password forms. On success, store tokens and redirect to `/c/{first-channel-id}` or `/c`.
- [ ] `/c` (channel list) — sidebar with all channels, "New channel" button.
- [ ] `/c/[id]` — channel view: scrollable message list (newest at bottom) + composer at the bottom.
   - On mount: GET `/channels/{id}/messages?limit=50`
   - On scroll-to-top: GET `?before=<oldest_visible_id>&limit=50` (infinite-scroll older history)
   - Open WS on mount, close on unmount
   - On send: POST + optimistic insert + reconcile when WS echoes the saved message back

### Stretch / later

- Sidebar shows online/offline indicator (presence — punted to v0.6 when we wire Redis presence keys)
- Keyboard shortcut: Cmd/Ctrl+K to switch channels
- Markdown rendering in messages

---

## v0.6 onward (preview)

- v0.6 — Bulk channel export (`GET /channels/{id}/export?format=json|text|markdown`, streamed)
- v0.7 — Chat blocks (named ranges of messages as first-class objects)
- v0.8 — Embedded feeds (research/spec phase)
