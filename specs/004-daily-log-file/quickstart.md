# Quickstart: Daily log file

## Prerequisites

- Features 1a, 1b and 1b2 are already built.
- From `backend/`: `$env:APP_ENV = "local"` (unrelated to this feature, required since feature 1b).

## What's new

1. Every log line the app writes (startup and per-request) is now also appended to a file named
   `app-YYYY-MM-DD.log`, using the UTC date, inside a log folder.
2. The log folder comes from the optional `LOG_DIR` setting (default `"logs"`); it is created
   automatically if it doesn't exist, and it is git-ignored.
3. If the log folder/file can't be opened, the app still starts and keeps logging to the console.

## See the daily log file appear

From `backend/`, with `APP_ENV` set:

```powershell
uv run uvicorn app.main:app --reload
```

In another terminal:

```powershell
curl.exe -s -i http://localhost:8000/healthz
Get-Content backend\logs\app-$(Get-Date -AsUTC -Format "yyyy-MM-dd").log
```

The file contains the same JSON lines printed to the console: one for the app's startup and one
for the `/healthz` call just made.

Stop the app with Ctrl+C.

## Use a different folder

```powershell
$env:LOG_DIR = "custom-logs"
uv run uvicorn app.main:app --reload
```

`backend/custom-logs/app-YYYY-MM-DD.log` is created instead of `backend/logs/...`.

Stop the app with Ctrl+C, then unset `$env:LOG_DIR` (or close the terminal) before the next run.

## Run the tests

From `backend/`:

```powershell
uv run pytest
```

All tests pass, including:
- the unchanged tests from features 1a, 1b and 1b2
- the new `test_daily_log_file.py`, covering the file name/content and day-boundary rollover, the
  no-leak rule holding for the file, and an unwritable `LOG_DIR` not stopping the app

## Done when

- [ ] `uv run pytest` passes, with every test above included (SC-001 through SC-004)
- [ ] The manual check above shows a real `app-YYYY-MM-DD.log` file under `backend/logs/`
      containing the same lines seen on the console
- [ ] `git status` shows `backend/logs/` (and a top-level `logs/`, if ever created) as ignored,
      never as an untracked file to add
