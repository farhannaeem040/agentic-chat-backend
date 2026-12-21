# Quickstart: Chat route

All steps run from `backend/`, offline, using `uv` — matching every earlier feature.

## 1. Run the full test suite

```
uv run pytest
```

Expected: every existing test still passes (including `tests/test_logging.py`'s and
`tests/test_log_file.py`'s existing cases), plus the new tests this feature adds for `POST
/api/v1/chat` and the debug-log gate (see contracts/chat-api.md and plan.md's Project Structure).

## 2. Try the route by hand (optional, manual check)

Start the app:

```
uv run uvicorn app.main:app --reload
```

Send the project's own refund-dispute example:

```
curl -X POST http://localhost:8000/api/v1/chat ^
  -H "Content-Type: application/json" ^
  -d "{\"message\": \"I was charged twice for invoice INV-1043, please refund the extra payment.\"}"
```

Expected response:

```json
{"reply": "Not built yet"}
```

The response also carries an `X-Request-ID` header (check with `curl -i` instead of `curl`).

## 3. Confirm the rejections by hand (optional)

```
curl -i -X POST http://localhost:8000/api/v1/chat -H "Content-Type: application/json" -d "{}"
curl -i -X POST http://localhost:8000/api/v1/chat -H "Content-Type: application/json" -d "{\"message\": \"\"}"
curl -i -X POST http://localhost:8000/api/v1/chat -H "Content-Type: application/json" -d "{\"message\": \"hi\", \"user_id\": \"me\"}"
```

Each of these three returns `422`.

## 4. Confirm the debug-log gate by hand (optional)

With `APP_ENV=local` (the default in a developer's own `backend/.env`), send a chat message, then
look at the console output or the day's file under `logs/` — a `DEBUG`-level line containing the
full message text should appear. With `APP_ENV=prod`, the same request produces no such line,
regardless of the console's log level.

## Where the real, automated proof lives

The full set of pass/fail checks for this feature — including the three log-level/environment
combinations described in plan.md's research.md §7 — are the automated tests referenced in step 1,
not this manual walkthrough. See `tasks.md` (once generated) for the exact list.
