# Status

Rewritten at the end of every session. Keep it under one page. Link to the roadmap for progress, do not copy it here.

**Last updated:** 2026-12-20

## Where we are
* Feature 1a, Run a web app, is done. `backend/` is a uv project (FastAPI + uvicorn, pytest +
  httpx for tests). `GET /healthz` returns `{"status": "ok"}`, proven by one passing test.
* Feature 1b, Config and logging, is done. `app/core/config.py` reads `APP_ENV` from the
  environment or `backend/.env`; a missing `APP_ENV` stops the app at startup and names it.
  `app/core/logging.py` writes a startup line and one line per request, through the one helper
  that can never be given message text, a prompt, or a tool argument. JSON log formatting and the
  `X-Request-ID` header are deferred to a later feature (see Open questions).
* Next feature: 1c, Database (see `roadmap.md`).

## Next step
1. Start feature 1c with `/speckit-specify`.

## Open questions
* The `1b` row in `roadmap.md` still describes `X-Request-ID` and JSON logging; this feature's
  spec explicitly deferred those to a later feature. The roadmap row text may need a small edit
  or a split into a follow-up row.
