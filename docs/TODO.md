# Linger — Active TODO

**Status:** v0.1 in progress · **Last updated:** 2026-04-26

Concrete, actionable items. Cross things off as you finish them. This is a living file — when you finish v0.1, replace this content with the v0.2 list.

---

## v0.1 — Finish dev infra & first commit

### One-time setup (you do this once on this machine)

- [ ] Install **Docker Desktop** (https://www.docker.com/products/docker-desktop/) and run it once so it integrates with WSL2.
- [ ] Confirm `docker --version` works in the terminal.
- [ ] Install Python 3.12 if not already (you should already have it from Stock Analyzer — `python --version` to confirm).
- [ ] Install Node 20+ if not already (`node --version` — already at v24).

### Repo

- [ ] Create the GitHub repo at `https://github.com/mal0ware/Linger` (private or public, your call). Do NOT initialize it with a README, .gitignore, or license — we already have those locally.
- [ ] Run the push commands the assistant prints out.

### Backend bootstrap

- [ ] `cd backend && python -m venv .venv` — creates a virtual environment so `pip install` doesn't pollute your global Python.
- [ ] Activate it: `source .venv/Scripts/activate` (Git Bash) or `.\.venv\Scripts\activate` (PowerShell).
- [ ] `pip install -e ".[dev]"` — installs all backend deps + dev tools. The `-e` makes the install editable, so editing files takes effect immediately.
- [ ] `cp ../.env.example ../.env` and edit `JWT_SECRET` (use the command in the file).

### Bring it up

- [ ] From repo root: `docker compose up -d`. Verify `docker ps` shows `linger-postgres` and `linger-redis` healthy.
- [ ] From `backend/`: `uvicorn app.main:app --reload`. You should see `Uvicorn running on http://127.0.0.1:8000`.
- [ ] Open `http://localhost:8000/docs` in a browser. You should see the auto-generated API page.
- [ ] Hit `http://localhost:8000/health` and confirm you get `{"ok": true}`.

### CI

- [ ] Add `.github/workflows/test.yml` (a later step — a starter version is in the next PR's TODO).

---

## v0.2 — Auth (next milestone — write tasks here when v0.1 ships)

(Empty for now. We'll fill this in once v0.1 is closed.)

---

## Open questions for the human (you)

- [ ] Repo public or private at first?
- [ ] License — MIT, Apache 2.0, or "all rights reserved" for now?
- [ ] Are you doing dev on the WSL side or Windows side primarily? (Currently scaffolded under `~/projects/Linger` on the WSL filesystem.)
- [ ] Do you already have a GitHub CLI (`gh` from cli.github.com) installed? If yes, future work can be more automated.
