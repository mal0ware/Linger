# Linger frontend

Next.js 16 (App Router) + React 19 + Tailwind 4 + TypeScript.

## Run

The frontend talks to the backend at `http://localhost:8000`. Make sure that's running first (see `../backend/README.md`).

```bash
npm run dev
# then open http://localhost:3000
```

## Layout

```
src/
  lib/
    api.ts          REST client (typed; auto-refreshes access token on 401)
    ws.ts           WebSocket client with exponential-backoff reconnect
    auth-context.tsx React context exposing user + login/register/logout
  app/
    layout.tsx      Root, wraps everything with <AuthProvider>
    page.tsx        Landing (redirects to /c or /login)
    login/page.tsx
    register/page.tsx
    c/
      layout.tsx    Sidebar (channel list, +New, sign out)
      page.tsx      Empty state ("pick a channel")
      [id]/page.tsx Channel view: history + composer + live WS
```

## Token storage (v0.5)

- **Access token** lives in memory only (cleared on refresh). Set in `lib/api.ts`.
- **Refresh token** lives in `localStorage`. On page load, `bootstrapAuth()` exchanges it for a fresh access token.

This is fine for v0.5. v0.6 plan: move refresh token to an HttpOnly cookie set by the backend so JavaScript can't read it via XSS.

## What's not here yet

- Pagination of older messages (scroll-to-top to load more) — coming with v0.6 bulk-export work
- Member list / online presence
- Markdown rendering
- Mobile layout (sidebar collapses on narrow screens)
