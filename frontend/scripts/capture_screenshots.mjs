// Capture login + chat screenshots from the running Next.js production build.
//
// The login page renders standalone. For the chat page, the demo dataset that
// `backend/app/seed.py` produces (the #market-watch channel and its
// conversation) is served by intercepting the API calls — the screenshot shows
// the real frontend component rendering the real seed data.
//
// Prereqs:  a running production build  (npm run build && npx next start -p 3100)
//           and Playwright's browser driver  (npm i -D playwright-core).
//           Uses the system Chrome via CHROME_PATH (defaults to the standard
//           Windows install path); set CHROME_PATH to override.
//
// Usage:  node scripts/capture_screenshots.mjs [baseUrl] [outDir]
//   baseUrl defaults to http://localhost:3100
//   outDir  defaults to ../docs/screenshots

import { chromium } from "playwright-core";
import { mkdir } from "node:fs/promises";
import { resolve } from "node:path";

const BASE = process.argv[2] ?? "http://localhost:3100";
const OUT = resolve(process.argv[3] ?? "../docs/screenshots");
const API = "**/api/v1";

const CHROME =
  process.env.CHROME_PATH ??
  "C:/Program Files/Google/Chrome/Application/chrome.exe";

// Mirrors backend/app/seed.py DEMO_USERS / DEMO_CHANNEL / DEMO_MESSAGES.
const USERS = {
  "demo@linger.dev": { id: "u-demo", display_name: "Demo Analyst" },
  "mira@linger.dev": { id: "u-mira", display_name: "Mira Chen" },
  "tomas@linger.dev": { id: "u-tomas", display_name: "Tomas Beck" },
};
const CHANNEL = { id: "ch-market-watch", name: "market-watch", created_by: "u-demo", created_at: "2026-06-12T13:00:00Z" };
const CONVO = [
  ["mira@linger.dev", "Morning. 10y yield gapped 6bp at the open — anyone have the auction recap?"],
  ["tomas@linger.dev", "Tail was 1.2bp, bid-to-cover 2.31. Weakest since March."],
  ["demo@linger.dev", "Dealers took 18%. That's the third soft auction in a row."],
  ["mira@linger.dev", "Saving this range as a block for the morning note."],
  ["tomas@linger.dev", "ES futures barely reacted. Equity desk hasn't priced it."],
  ["demo@linger.dev", "Or they're waiting on the CPI print. Thursday 8:30."],
  ["mira@linger.dev", "Exported yesterday's channel to markdown for the weekly recap — link is in the doc."],
  ["tomas@linger.dev", "Once feeds land, the auction results will publish straight into this channel."],
  ["demo@linger.dev", "That's the goal. Terminal in, chat out."],
];

const t0 = Date.parse("2026-06-12T13:31:00Z");
const MESSAGES = CONVO.map(([email, body], i) => ({
  id: `m-${i}`,
  channel_id: CHANNEL.id,
  author_id: USERS[email].id,
  body,
  created_at: new Date(t0 + i * 4 * 60_000).toISOString(),
}));
// Backend returns newest-first; the UI reverses to oldest-first.
const MESSAGES_NEWEST_FIRST = [...MESSAGES].reverse();

function json(route, data) {
  return route.fulfill({
    status: 200,
    contentType: "application/json",
    headers: { "Access-Control-Allow-Origin": "*" },
    body: JSON.stringify(data),
  });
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

  // Stub the backend so the real components render the seed dataset.
  await page.route(`${API}/channels/*/messages**`, (r) => json(r, MESSAGES_NEWEST_FIRST));
  await page.route(`${API}/channels/*/blocks`, (r) => json(r, []));
  await page.route(`${API}/channels`, (r) => json(r, [CHANNEL]));
  await page.route(`${API}/auth/refresh`, (r) => json(r, { access_token: "demo-access", token_type: "bearer" }));
  await page.route(`${API}/users/me`, (r) => json(r, { id: "u-demo", email: "demo@linger.dev", display_name: "Demo Analyst", created_at: CHANNEL.created_at }));

  // 1) Login page — renders standalone, no backend needed.
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.getByLabel("Email").fill("demo@linger.dev");
  await page.getByLabel("Password").fill("linger-demo");
  await page.screenshot({ path: resolve(OUT, "login.png") });
  console.log("wrote login.png");

  // 2) Chat view — seed a token so the WS path is taken, then load the channel.
  await page.addInitScript(() => window.localStorage.setItem("linger_refresh", "demo-refresh"));
  await page.goto(`${BASE}/c/${CHANNEL.id}`, { waitUntil: "networkidle" });
  await page.waitForSelector("text=Terminal in, chat out", { timeout: 10_000 });
  await page.waitForTimeout(400);
  await page.screenshot({ path: resolve(OUT, "chat.png") });
  console.log("wrote chat.png");

  await browser.close();
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
