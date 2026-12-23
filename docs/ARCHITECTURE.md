# Linger — Architecture

**Status:** Draft v0.1 · **Last updated:** 2026-04-26

This document describes how the pieces fit together. It is intentionally high-level; specific schemas live in code under `backend/app/models/`.

---

## 1. Component diagram (v0.4 target)

```
                                    Browser
                                       |
                        HTTPS (REST)   |   WSS (WebSocket)
                                       |
                                       v
                              +-----------------+
                              |   FastAPI app   |
                              |  (uvicorn ASGI) |
                              +--------+--------+
                                       |
                  +--------------------+--------------------+
                  |                    |                    |
                  v                    v                    v
           +-------------+      +-------------+      +-------------+
           | PostgreSQL  |      |    Redis    |      |  (future)   |
           |  (durable   |      |  (pub/sub)  |      |  External   |
           |  storage)   |      |             |      |  feed       |
           |             |      |             |      |  adapters)  |
           +-------------+      +-------------+      +-------------+
```

All real-time fanout passes through Redis Pub/Sub even when we have only one backend instance. This means scaling out to multiple instances later is a deploy change, not a refactor.

---

## 2. Request lifecycles

### 2.1 User registers

```
POST /api/v1/auth/register   { email, password }
  -> validate input (Pydantic)
  -> hash password with Argon2id
  -> INSERT INTO users
  -> issue access token (JWT, 15 min) + refresh token (30 days, in the JSON response)
  -> 201 Created
```

### 2.2 User sends a message (REST path, v0.3)

```
POST /api/v1/channels/{cid}/messages   Authorization: Bearer <jwt>
  -> verify JWT signature, load user
  -> INSERT INTO messages (channel_id, author_id, body, created_at)
  -> PUBLISH to Redis channel "channel:{cid}"
  -> 201 Created with the saved message
```

### 2.3 User receives messages live (WebSocket path, v0.4)

```
Client opens WSS /ws/{cid}?token=<jwt>
  -> server verifies JWT
  -> server SUBSCRIBE on Redis channel "channel:{cid}"
  -> on each Redis message: server pushes JSON down the WebSocket
  -> on client disconnect: server UNSUBSCRIBES
```

The WebSocket is read-mostly: we send messages over REST (so persistence is on the same code path that returns the success response) and we *receive* live updates over WS. This is simpler than two write paths and avoids ordering bugs.

---

## 3. Data model (v0.3 target — minimal)

```
users
  id            uuid pk
  email         text unique not null
  password_hash text not null
  display_name  text not null
  created_at    timestamptz default now()

channels
  id            uuid pk
  name          text unique not null
  created_at    timestamptz default now()

messages
  id            uuid pk
  channel_id    uuid fk -> channels(id)
  author_id     uuid fk -> users(id)
  body          text not null
  created_at    timestamptz default now()
  -- soft-delete column (deleted_at) intentionally omitted in v1; will be added later

  index (channel_id, created_at desc)   -- for "latest N messages" queries
  index (channel_id, id)                -- for keyset pagination
```

UUIDs (not auto-increment integers) because:
- They don't leak the size of the system (a competitor can't see how many users we have by registering and reading their ID).
- They're safe to generate client-side later if we want optimistic UI.

---

## 4. Future hooks (designed in, not built yet)

- **Chat blocks (v0.7):** a `chat_blocks` table referencing a `channel_id` plus `start_message_id` and `end_message_id`. Because messages have stable UUIDs, a block's range is durable even as new messages are added.
- **Soft delete:** add `deleted_at timestamptz null` to `messages`; queries become `WHERE deleted_at IS NULL`. No data is lost.
- **Embedded feeds (v0.8):** a separate `feed_messages` table or a `kind` column on `messages` (decision deferred). External adapter processes publish into Redis like normal users.
- **Full-text search:** add a `tsvector` column on `messages` with a trigger to keep it in sync with `body`.

---

## 5. Why the layout above

- **Routers thin, services fat (eventually).** Initially everything lives in routers because the project is small. As soon as logic appears in two routers, extract it to a `services/` module.
- **Models (SQLAlchemy) and schemas (Pydantic) are separate.** Models describe rows in the database. Schemas describe shapes on the wire. Keeping them separate lets us evolve one without breaking the other.
- **Dependencies wired by FastAPI's `Depends`.** Auth (`current_user`) and DB session (`db`) are injected, not imported globally. This is what makes tests easy.
