# Linger frontend

Not bootstrapped yet — that happens at v0.5. When you're ready:

```bash
cd frontend
npx create-next-app@latest . --typescript --eslint --app --src-dir --tailwind --import-alias "@/*"
```

Then add a `.env.local`:

```
NEXT_PUBLIC_API_BASE=http://localhost:8000/api/v1
NEXT_PUBLIC_WS_BASE=ws://localhost:8000
```

Components we'll need first:
- `lib/api.ts`     — typed fetch wrapper around the backend REST API
- `lib/ws.ts`      — WebSocket client with reconnect logic
- `app/login`      — email + password form
- `app/register`   — email + password + display-name form
- `app/c/[id]`     — channel view: message list + composer
