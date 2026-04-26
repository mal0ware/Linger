# Linger — Tech Stack & Comparison to Discord

**Status:** Draft v0.1 · **Last updated:** 2026-04-26

---

## TL;DR

Linger uses a deliberately conventional stack: **FastAPI (Python) + PostgreSQL + Redis + Next.js (React/TS)**, orchestrated locally with Docker Compose. None of these are flashy, all of them are well-trodden and well-documented, and every component has a single clear job.

We're not copying Discord's stack. Discord chose Elixir, ScyllaDB, Rust, and Kubernetes to solve scale problems we don't have. Their choices would slow us down. We pick boring tools that ship features faster, and replace them only when a real bottleneck appears.

---

## Linger's stack — what each piece does and why

### Backend: **FastAPI** (Python 3.12)

A web framework. "Web framework" means it gives you the boilerplate for accepting HTTP requests, routing them to your code, parsing JSON, validating input, and returning responses. Without one, you'd be writing socket code by hand.

**Why FastAPI specifically:**
- Async-first. WebSockets and concurrent connections are the whole point of a chat app, and async is how Python handles thousands of concurrent connections without spawning thousands of OS threads.
- Built-in **Pydantic** validation. Pydantic enforces schemas on every request and response: if a client sends a message without a `body` field, FastAPI rejects it before your code runs. This eliminates an entire class of bugs.
- Generates OpenAPI docs automatically. Hit `/docs` and you get a live, interactive API explorer. This is faster than Postman.
- You already know Python from the Stock Analyzer.

### Real-time transport: **WebSockets** (FastAPI native) + **Redis Pub/Sub**

A normal HTTP request is one-shot: client asks, server answers, connection closes. A **WebSocket** is a persistent, two-way pipe — once it's open, either side can push messages whenever it wants. That is what makes a chat feel live.

But WebSockets only solve one half of the problem. If you eventually run multiple copies of your backend (because one server can't hold all the users), each backend only knows about the WebSocket connections *it* is holding. If user A is connected to backend instance 1 and user B is connected to backend instance 2, sending a message from A to B requires the two backends to talk.

**Redis Pub/Sub** is the cheapest way to do that. Backend 1 publishes "new message in channel X" to a Redis channel; every backend subscribed to that channel receives the publish and pushes the message down to its own connected clients. Even with one backend instance today, wiring it through Redis from day one means horizontal scaling later costs zero refactor work.

### Database: **PostgreSQL 16**

PostgreSQL is the database we're using to store users, channels, messages, and (later) chat blocks. Everything that needs to survive a restart goes here.

**Why Postgres specifically:**
- Mature, free, open source, runs on every OS.
- **Relational** — our data is naturally relational. A message belongs to a channel, a channel has many users, a user has many messages. SQL handles this without ceremony.
- Built-in **full-text search** (`tsvector`). When we add chat search, we don't need a separate search service like Elasticsearch.
- Strong consistency and transactions. If a transaction inserts a message and updates a counter, both happen or neither does. Chat apps need this — message ordering is sensitive.
- It scales further than you think. People who outgrow Postgres usually had bigger architectural problems first.

### Cache + ephemeral state: **Redis 7**

A separate, in-memory key-value store. Used for three things in Linger:

1. **Pub/Sub** for real-time fan-out across backend instances (above).
2. **Presence** — "who is currently online?" is a question whose answer changes every few seconds. You don't want to update a Postgres row that fast. A Redis key with a 30-second expiration ("user:42:online" → "1") is the standard pattern.
3. **Rate limiting** — count requests per user per minute by incrementing a Redis counter with TTL.

Redis is a perfect example of "right tool for the right job": for state that's hot, ephemeral, and small, it is far better than Postgres. For state that needs to survive forever and be queried in interesting ways, Postgres wins.

### Auth: **Argon2id** (password hashing) + **JWT** (session tokens)

You never store a user's password. You store a **hash** of the password — a one-way, deliberately slow function so that even if your database leaks, an attacker can't read the originals.

- **Argon2id** is the current best-practice algorithm — winner of the 2015 Password Hashing Competition. It's deliberately memory-hard, which makes GPU brute-force attacks expensive. We use the `argon2-cffi` Python binding.
- **bcrypt** is the older incumbent and still acceptable. Argon2id is strictly better if you have the choice today.

For session management we use **JWT** (JSON Web Tokens):
- A JWT is a string of three base64-encoded parts: header, claims (the user's ID, expiry time, etc.), and a cryptographic signature. The server signs it with `JWT_SECRET`; anyone holding the token can read its contents but cannot forge a valid signature.
- We use a **short-lived access token** (15 min, sent in the `Authorization: Bearer …` header) plus a **long-lived refresh token** (30 days, stored in an HttpOnly cookie so JavaScript can't steal it via XSS). When the access token expires, the client uses the refresh token to get a new one.

### Frontend: **Next.js 15** (React + TypeScript)

Next.js is a React framework. React is a JavaScript library for building UI as components. TypeScript is JavaScript with types.

**Why this combo:**
- Next.js gives you routing, server components, and a build pipeline out of the box. Bootstrapping is one command (`npx create-next-app`).
- TypeScript catches typos and shape mismatches at compile time. In a real-time app where the backend and frontend exchange complex messages, types are how you stop entire categories of bug.
- React's component model fits chat naturally: a `MessageList`, `MessageItem`, `Composer`, `ChannelSidebar`. Each is independently testable.

### Migrations: **Alembic**

When we change the database schema (add a column, rename a table), Alembic generates a versioned migration script that can be replayed against any database. This is what stops "works on my laptop, broken in prod" schema drift. Alembic ships with SQLAlchemy.

### Dev orchestration: **Docker Compose**

A YAML file that says "run Postgres in container A and Redis in container B, on these ports." `docker compose up` brings the dependencies up; `docker compose down` shuts them off. You don't install Postgres and Redis on your host machine; they live in containers and don't pollute your system. When you join the project on a new laptop you're up in five minutes instead of an hour.

### Testing: **pytest** + **httpx** + **Playwright** (later)

- **pytest** runs Python tests. Industry standard.
- **httpx** lets tests hit the FastAPI app without going over the network — fast, deterministic.
- **Playwright** drives a real browser end-to-end, used once we have a frontend.

---

## Comparison: Linger's stack vs Discord's stack

| Layer | Discord (public info) | Linger | Why we differ |
|-------|-----------------------|--------|---------------|
| Gateway / real-time | **Elixir** (Erlang VM) — millions of WebSocket connections per node. Discord's flagship engineering choice. | FastAPI + asyncio | Elixir's superpower is holding millions of cheap, isolated processes per box. We need to hold dozens. The complexity tax of learning Elixir is not worth it until you're at million-user scale. |
| Performance hot paths | **Rust** — message encoder, gateway state ("Read States"). Migrated from Go for memory predictability. | None yet | Rust shows up at Discord *after* they had measured a real bottleneck. We have no measured bottlenecks. |
| Voice | **C++** (was Go, now C++). | Out of scope | Voice is its own engineering universe (jitter buffers, codecs, NAT traversal). |
| Message storage | **ScyllaDB** (Cassandra-compatible, written in C++). Migrated MongoDB → Cassandra → ScyllaDB. Stores trillions of messages. | PostgreSQL | ScyllaDB is the right answer if you store trillions of messages and need writes to scale linearly with hardware. We are storing thousands. Postgres handles millions of rows on a laptop. |
| Caching / pub-sub / presence | **Redis** | Redis | Same choice. Redis is the right answer at every scale. |
| Some backend services | **Python** | (whole backend is Python) | Discord uses Python for ML/data-science/feeds. We use it for everything because we don't need three languages. |
| Inter-service comms | **gRPC** | Internal HTTP only (single backend service) | gRPC is service-to-service. We have one service. |
| Orchestration | **Kubernetes** on GCP | Docker Compose (dev), single VM or App Runner (prod) | Kubernetes solves "I have 200 microservices to schedule" — a problem we don't have. |
| Frontend | React (web) + React Native (mobile) + Electron (desktop) | Next.js (web only, v1) | Same React core; we narrow scope. |

### The single biggest takeaway

**Discord's stack is optimized for scale Discord already has.** Their early stack was MongoDB + Python — much closer to what we're picking. They migrated piece by piece *only when measurements proved the existing piece was the bottleneck*. We start where they started, not where they ended up.

If Linger gets to a million concurrent connections, this document gets rewritten. Until then, boring is fast.

---

## Tools we are explicitly NOT using (and why)

- **Kafka / message queues for the chat path.** Redis Pub/Sub is enough at our scale. Kafka adds operational burden (ZooKeeper or KRaft, partitions, consumer groups) that pays off at high write-rate analytics workloads, not chat.
- **MongoDB.** No reason to choose it over Postgres for relational data. The "schemaless" pitch is overrated; you end up wanting schema enforcement anyway.
- **NoSQL anything for v1.** Same reason.
- **GraphQL.** Adds learning cost and tooling cost. REST + WebSocket is fine. Pick GraphQL only when you have a proliferation of clients with very different data needs.
- **Microservices.** One backend service. Splitting it before you understand the seams is a mistake.

---

## What you (the dev) need installed locally

| Tool | Why | Install |
|------|-----|---------|
| Python 3.12 | Backend runs in it | python.org or pyenv |
| Node 20+ | Frontend build | nodejs.org or nvm |
| Docker Desktop | Postgres + Redis containers | docker.com |
| Git | Version control | already have |
| (Optional) PgAdmin or DBeaver | GUI for Postgres | dbeaver.io |
| (Optional) RedisInsight | GUI for Redis | redis.com/redis-insight |
