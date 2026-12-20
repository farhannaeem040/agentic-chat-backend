# Status

Rewritten at the end of every session. Keep it under one page. Link to the roadmap for progress, do not copy it here.

**Last updated:** 2026-12-20

## Where we are
* Feature 1a, Run a web app, is done. `backend/` is a uv project (FastAPI + uvicorn, pytest +
  httpx for tests). `GET /healthz` returns `{"status": "ok"}`, proven by one passing test.
* Feature 1b, Config and logging, is done. `app/core/config.py` reads `APP_ENV` from the
  environment or `backend/.env`; a missing `APP_ENV` stops the app at startup and names it.
  `app/core/logging.py` writes a startup line and one line per request, through the one helper
  that can never be given message text, a prompt, or a tool argument.
* Feature 1b2, JSON logs and request id, is done. Every line `app/core/logging.py` writes is one
  line of JSON (`time`, `level`, `message`, `request_id`), through the same one helper as 1b. The
  middleware in `app/main.py` reads `X-Request-ID` from the request, reuses it only if it is at
  most 64 characters of letters/digits/dash/underscore, otherwise generates a `uuid4`; the response
  always carries that id back, and it matches the `request_id` in that request's log line.
* Feature 1b3, Daily log file, is done. `app/core/logging.py`'s `DailyFileHandler` writes the same
  JSON line to `LOG_DIR/app-YYYY-MM-DD.log` (default `LOG_DIR` is `"logs"`), rolling to a new file
  the moment the UTC date changes. A file problem (bad folder, full disk) is caught inside the
  handler itself, so the app still starts and keeps logging to the console either way. `logs/` and
  `backend/logs/` are git-ignored.
* Feature 1c1, Postgres in Docker, is done. `backend/docker-compose.yml` starts one service, `db`
  (`postgres:16`), with a named volume (`pgdata`) so data survives a restart, a `pg_isready`
  healthcheck, and the port published on `127.0.0.1:5432` only. `POSTGRES_DB`, `POSTGRES_USER` and
  `POSTGRES_PASSWORD` come only from `backend/.env`, which Compose reads automatically;
  `POSTGRES_PASSWORD` uses `${POSTGRES_PASSWORD:?...}` so Compose refuses to start with a clear
  message if it is missing or empty. `Settings` gained `extra="ignore"` so the same three lines in
  `.env` don't stop the app from starting — the app does not read them yet. The app itself is not
  containerized; it still runs with `uv run`.
* Next: 1c2 to 1c4 for the database (see `roadmap.md`).

## Next step
1. Start feature 1c2 (Connect and readyz) with `/speckit-specify`.

## Open questions
* Compare to plan: should it run before the tool runs (stops a wrong call) or after (as the picture
  draws it)? See `nodes/10-compare-to-plan.md`. Decide before feature 10.
* The whiteboard says Check input "format and block prompt injection"; the design means "mask card
  data, block prompt injection". Fix the wording on the board.
* Rotate the exposed key in the other repo (`agentic-chat-app`, committed `.mcp.json`).
