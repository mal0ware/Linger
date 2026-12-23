# Linger — Product Requirements Document

**Status:** Draft v0.1 · **Last updated:** 2026-04-26

---

## 1. Vision

Linger is a real-time chat platform for users who treat their conversations as primary research data: quants, journalists, security analysts, academic teams. The goal is the live-chat ergonomics of Discord with the data-handling rigor of a professional terminal. Conversations are persistent, fully retrievable in bulk, and built to be excerpted and shared as evidence.

Linger is not trying to compete with Discord on community size or feature breadth. It is trying to be the chat tool a research team would adopt because Discord cannot give them what they need: clean bulk export of an entire conversation, named excerpts that survive as referenceable objects, and (later) the ability to embed external real-time feeds beside the chat itself.

## 2. Personas

- **Quant researcher** — discusses model decisions in a channel that doubles as the audit trail. Needs to grab a verbatim transcript on demand.
- **Investigative journalist** — collaborates with sources and editors. Needs guaranteed message persistence and clean export to evidence.
- **Security/threat-intel analyst** — coordinates incident response, wants to embed live feeds (CVE streams, news, ticker) next to the chat.
- **Academic study group** — running long-form discussion they may want to cite later.

## 3. Differentiators vs Discord

| Capability | Discord | Linger |
|------------|---------|--------|
| Real-time message delivery | yes | yes (v0.4) |
| Server-side persistence | yes | yes (v0.3) |
| Bulk chat retrieval (entire history, no UI scroll) | painful | first-class API (v0.6) |
| Named **chat blocks** (saveable, citable ranges) | no | first-class object (v0.7) |
| Embeddable external feeds inline | no | planned (v0.8) |
| Voice / video / huge community features | yes | not in scope |

## 4. v1 (Versions 0.1–0.5) — In Scope

- Email + password registration. Passwords hashed with **Argon2id**.
- JWT-based authentication. Short-lived access token + longer-lived refresh token. Planned as an HttpOnly cookie; today the frontend keeps it in `localStorage`.
- Channels: a named container that any logged-in user can join. (Multi-tenancy and private channels are out of scope for v1.)
- Real-time messaging via WebSocket.
- Server-side persistence of every message. Messages are immutable for v1.
- Minimal web frontend (Next.js): login, channel selector, live message stream, send box.
- TLS in production (terminate at reverse proxy; localhost dev runs HTTP).

## 5. v1 — Explicitly Out of Scope

- **No message deletion.** No edit. (Schema must allow adding both later without migration pain.)
- No direct messages.
- No voice or video.
- No roles, permissions, moderation tooling, or admin UI.
- No file uploads.
- No mobile clients.

## 6. v2+ — Roadmap (high level)

- **Chat blocks** — a user selects a range of messages, names it, the range becomes a referenceable object with its own URL. Exportable as text, JSON, or Markdown.
- **Bulk export** — `GET /channels/{id}/export` returns the full transcript with no UI pagination, formats: JSON, text, Markdown.
- **Soft message delete + edit history.**
- **Direct messages.**
- **Embedded feeds** — server-side adapters that subscribe to external real-time sources (RSS, custom WebSocket APIs, exchange feeds) and inject them into channels as a distinct message type.
- **Full-text search** over channel history.

## 7. Non-functional requirements

- **Security:** all secrets in env, no plaintext passwords ever, CSRF-aware cookie setup, rate limiting on auth endpoints, parameterized SQL only (SQLAlchemy gives this for free).
- **Latency:** end-to-end message delivery (sender enter → receiver render) under 250 ms on a single host in v0.4.
- **Persistence:** zero message loss once the server has acknowledged the send.
- **Privacy:** no third-party analytics in v1.

## 8. Open questions

- Do we want **end-to-end encryption** (E2EE) for messages, or only TLS-in-transit + at-rest server encryption? E2EE blocks server-side search and full-text retrieval — pick at v0.7 design time.
- Do we host this ourselves or design for self-hosting from the start? (Affects whether Docker Compose is the deploy story or just dev.)
- What's the password policy? (Length min, leaked-password check via HIBP API?)
- Federation? (Almost certainly no.)
