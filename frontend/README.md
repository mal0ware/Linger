# Linger frontend

Next.js 16 (App Router) + React 19 + Tailwind 4 + TypeScript.

## Run

The frontend talks to the backend at `http://localhost:8000`. Make sure that's running first (see `../backend/README.md`).

```bash
npm install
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
      [id]/b/[blockId]/page.tsx  A saved block, with its share button
    share/[token]/page.tsx       Public view of a shared block (no login)
```

## Token storage

- **Access token** lives in memory only (cleared on refresh). Set in `lib/api.ts`.
- **Refresh token** lives in `localStorage`. On page load, `bootstrapAuth()` exchanges it for a fresh access token.

An HttpOnly cookie set by the backend would keep JavaScript from reading the refresh token. That is not built.

## What's not here yet

- Loading older messages: the channel view fetches only the latest 50
- Author names on messages in the channel view and on the public share page
- Member list / online presence
- Markdown rendering
- Mobile layout (sidebar collapses on narrow screens)
