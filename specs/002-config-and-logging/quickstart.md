# Quickstart: Config and logging

This validates Feature 1b on top of Feature 1a. Commands are PowerShell, run from the `backend/`
folder, same as Feature 1a's quickstart.

## Prerequisites

* Feature 1a is already built: `backend/` exists as a uv project with `app/main.py`,
  `app/api/health.py` and a passing `uv run pytest`.
* `uv` is installed (see Feature 1a's quickstart for how that was checked).

## What's new in this feature

* `backend/app/core/config.py` — a `Settings` class that reads `APP_ENV` from the environment (or a
  local `backend/.env` file). Missing `APP_ENV` makes the app fail at startup, naming `APP_ENV`.
* `backend/app/core/logging.py` — `setup_logging()` plus one helper that is the only place allowed to
  write a per-request log line, so no message text, prompt or tool argument can reach the log.
* `backend/.env.example` — lists `APP_ENV=` with no real value. See [research.md](./research.md) for
  why this is the only required setting for now.

## Install the new dependency

```powershell
uv add pydantic-settings    # adds the one new runtime dependency, e.g. pydantic-settings>=2.0
```

## Try the fail-fast behavior

```powershell
# From backend/, with APP_ENV NOT set in the current shell:
uv run uvicorn app.main:app --reload
# Expected: the app does not start; the output names APP_ENV as the missing setting.
```

```powershell
# Now set it and start again:
$env:APP_ENV = "local"                      # e.g. APP_ENV=local
uv run uvicorn app.main:app --reload
# Expected: the app starts normally, same as Feature 1a.
# Expected: one startup log line appears.
```

Open `http://localhost:8000/healthz` in a browser or `curl http://localhost:8000/healthz`.
Expected: `{"status": "ok"}`, same as Feature 1a, plus one new log line for the request — containing
no message text, prompt text, or tool arguments (see [spec.md](./spec.md) Success Criteria SC-003).

## Run the tests

```powershell
uv run pytest    # runs all tests offline; each test sets APP_ENV itself, no real .env file needed
```

Expected: `test_health.py` (Feature 1a, unchanged), `test_config.py` (new — proves the missing-setting
failure names `APP_ENV`), and `test_logging.py` (new — proves no message/prompt/tool-argument text
appears in captured log output) all pass.

## Done when

* [ ] Starting the app with `APP_ENV` unset fails and the output names `APP_ENV` (SC-001).
* [ ] Starting the app with `APP_ENV` set works exactly as Feature 1a did (SC-002).
* [ ] The log output for a `/healthz` request contains no message text, prompt text, or tool
      arguments (SC-003).
* [ ] `uv run pytest` passes, offline, including the two new tests (SC-004).
