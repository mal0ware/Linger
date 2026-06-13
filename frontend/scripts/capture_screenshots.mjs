// Capture login + chat screenshots end to end against the running stack.
//
// Unlike a mock-driven shot, this drives the real app: the production Next.js
// build talking to the live FastAPI backend over real Postgres + Redis. No
// request interception — every call hits the running backend and the seeded
// database, and the posted message is delivered back over the live WebSocket.
//
// Flow:
//   1. Register a throwaway account through the /register UI (exercises the
//      live auth path), then sign out.
//   2. Sign in the seeded demo user on /login. Capture login.png.
//   3. Open the seeded #market-watch channel, confirm the seed conversation
//      rendered, wait for the channel WebSocket to be open, post a new message
//      through the composer, and confirm it appears via the live WS echo.
//   4. Capture chat.png with the populated, freshly-posted conversation.
//
// Prereqs:
//   - Stack up:  docker compose up -d  (Postgres + Redis)
//   - Backend:   alembic upgrade head && python scripts/seed_demo.py && uvicorn app.main:app
//   - Frontend:  npm run build && npx next start -p 3100
//   - The backend CORS_ORIGINS must include the frontend origin used below.
//   - Playwright's driver:  npm i -D playwright-core
//   - System Chrome via CHROME_PATH (defaults to the standard Windows path).
//
// Usage:  node scripts/capture_screenshots.mjs [baseUrl] [outDir]
//   baseUrl defaults to http://localhost:3100
//   outDir  defaults to ../docs/screenshots

import { chromium } from "playwright-core";
import { mkdir } from "node:fs/promises";
import { resolve } from "node:path";

const BASE = process.argv[2] ?? "http://localhost:3100";
const OUT = resolve(process.argv[3] ?? "../docs/screenshots");
const CHROME =
  process.env.CHROME_PATH ??
  "C:/Program Files/Google/Chrome/Application/chrome.exe";

// Mirrors backend/app/seed.py DEMO_USERS / DEMO_PASSWORD.
const DEMO_EMAIL = "demo@linger.dev";
const DEMO_PASSWORD = "linger-demo";
const POSTED = `Live e2e check — posted through the running UI at ${new Date().toISOString()}`;

function log(...args) {
  console.log("[capture]", ...args);
}

async function main() {
  await mkdir(OUT, { recursive: true });
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  const ctx = await browser.newContext({
    viewport: { width: 1280, height: 800 },
    deviceScaleFactor: 2,
    colorScheme: "dark",
  });
  const page = await ctx.newPage();
  page.on("console", (m) => {
    if (m.type() === "error") log("page console error:", m.text());
  });

  // 1) Register a fresh throwaway account through the live UI.
  const freshEmail = `e2e+${Date.now()}@linger.dev`;
  await page.goto(`${BASE}/register`, { waitUntil: "networkidle" });
  await page.getByLabel("Display name").fill("E2E Probe");
  await page.getByLabel("Email").fill(freshEmail);
  await page.getByLabel("Password").fill("e2e-probe-pass");
  await Promise.all([
    page.waitForURL("**/c", { timeout: 15000 }),
    page.getByRole("button", { name: /create account|register|sign up/i }).click(),
  ]);
  log("registered + landed on /c as", freshEmail);

  await page.getByRole("button", { name: /sign out/i }).click();
  await page.waitForURL("**/login", { timeout: 10000 });

  // 2) Login page screenshot (real page, fields filled, no submit yet).
  await page.getByLabel("Email").fill(DEMO_EMAIL);
  await page.getByLabel("Password").fill(DEMO_PASSWORD);
  await page.screenshot({ path: resolve(OUT, "login.png") });
  log("wrote login.png");

  // 3) Sign in the seeded demo user.
  await Promise.all([
    page.waitForURL("**/c", { timeout: 15000 }),
    page.getByRole("button", { name: /sign in/i }).click(),
  ]);

  await page.getByRole("link", { name: /market-watch/i }).click();
  await page.waitForURL(/\/c\/[0-9a-f-]+$/, { timeout: 10000 });
  await page.waitForSelector("text=10y yield gapped 6bp", { timeout: 10000 });
  await page.waitForSelector("text=Terminal in, chat out", { timeout: 10000 });
  log("seed conversation rendered");

  // The channel renders its own sent messages via the live WS echo (Redis
  // pub/sub). Redis pub/sub has no replay, so the socket must be OPEN before
  // we POST or the echo is missed. Install a WebSocket-open probe that runs
  // before page scripts on the next load, then reload so the channel's socket
  // is captured. This mirrors normal use, where the socket is long-connected
  // before a human types.
  await page.addInitScript(() => {
    window.__wsOpen = false;
    const Native = window.WebSocket;
    function Patched(url, protocols) {
      const sock = new Native(url, protocols);
      if (String(url).includes("/ws/")) {
        sock.addEventListener("open", () => {
          window.__wsOpen = true;
        });
      }
      return sock;
    }
    Patched.prototype = Native.prototype;
    Patched.CONNECTING = Native.CONNECTING;
    Patched.OPEN = Native.OPEN;
    Patched.CLOSING = Native.CLOSING;
    Patched.CLOSED = Native.CLOSED;
    window.WebSocket = Patched;
  });
  await page.reload({ waitUntil: "networkidle" });
  await page.waitForSelector("text=Terminal in, chat out", { timeout: 10000 });
  await page.waitForFunction(() => window.__wsOpen === true, { timeout: 10000 });
  log("channel WebSocket open");

  // Post a new message through the composer and confirm it appears live.
  await page.getByPlaceholder("Message…").fill(POSTED);
  await Promise.all([
    page.waitForSelector("text=Live e2e check", { timeout: 10000 }),
    page.getByRole("button", { name: /^send$/i }).click(),
  ]);
  log("posted new message and it rendered live");

  await page.waitForTimeout(600);
  await page.screenshot({ path: resolve(OUT, "chat.png") });
  log("wrote chat.png");

  await browser.close();
  log("done");
}

main().catch((e) => {
  console.error("[capture] FAILED", e);
  process.exit(1);
});
