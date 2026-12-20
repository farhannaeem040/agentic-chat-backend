# Quickstart: JSON logs and request id

## Prerequisites

- Feature 1b is already built (`backend/app/core/config.py`, `backend/app/core/logging.py`,
  the per-request middleware in `backend/app/main.py`).
- From `backend/`: `$env:APP_ENV = "local"` (or a `backend/.env` with `APP_ENV=local`) — required
  since feature 1b, unrelated to this feature.

## What's new

1. Every log line the app writes through its own `"app"` logger is now one line of JSON with
   `time`, `level`, `message` and `request_id`.
2. Every response carries an `X-Request-ID` header — the caller's own id if it is at most 64
   characters of letters/digits/dash/underscore (FR-011), otherwise a new generated id — and that
   same id is the `request_id` in that request's log line.

## See the JSON log lines

From `backend/`, with `APP_ENV` set:

```powershell
uv run uvicorn app.main:app --reload
```

The startup line printed to the console is now one JSON object, e.g.:

```json
{"time": "2026-12-20T15:04:05.123456+00:00", "level": "INFO", "message": "app startup", "request_id": ""}
```

In another terminal:

```powershell
curl.exe -s -i http://localhost:8000/healthz
```

The response includes an `X-Request-ID` header, and the console prints a second JSON line whose
`request_id` matches that header's value exactly.

## See the id get reused

```powershell
curl.exe -s -i -H "X-Request-ID: my-own-id-123" http://localhost:8000/healthz
```

The response's `X-Request-ID` header is `my-own-id-123` (echoed back unchanged), and the matching
log line's `request_id` field is also `my-own-id-123`.

## See an oversized id get replaced

```powershell
curl.exe -s -i -H "X-Request-ID: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa" http://localhost:8000/healthz
```

(100 `a` characters.) The response's `X-Request-ID` is a freshly generated id, not the 100-character
value sent — because it fails FR-011's 64-character limit.

Stop the app with Ctrl+C.

## Run the tests

From `backend/`:

```powershell
uv run pytest
```

All tests pass, including:
- the unchanged `test_health.py` and `test_config.py` (features 1a/1b)
- `test_logging.py`'s existing no-leak test plus its new JSON-shape test
- the new `test_request_id.py`, covering a supplied id, an omitted id, and an oversized id

## Done when

- [ ] `uv run pytest` passes, with every test above included (SC-001, SC-002, SC-003, SC-004)
- [ ] The manual `curl` checks above show: a valid JSON startup line, a matching header/log-line
      id pair when no id is supplied, the caller's own id echoed back when it is valid, and a
      100-character id replaced with a generated one
