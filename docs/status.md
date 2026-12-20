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
* Next: 1b2 (JSON logs and request id), then 1c1 to 1c4 for the database (see `roadmap.md`).

## Next step
1. Start feature 1b2 with `/speckit-specify`.

## Open questions
* Compare to plan: should it run before the tool runs (stops a wrong call) or after (as the picture
  draws it)? See `nodes/10-compare-to-plan.md`. Decide before feature 10.
* The whiteboard says Check input "format and block prompt injection"; the design means "mask card
  data, block prompt injection". Fix the wording on the board.
* Rotate the exposed key in the other repo (`agentic-chat-app`, committed `.mcp.json`).
