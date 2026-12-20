---

description: "Task list template for feature implementation"
---

# Tasks: JSON logs and request id

**Input**: Design documents from `/specs/003-json-logs-request-id/`

**Prerequisites**: plan.md, spec.md, research.md, quickstart.md

**Tests**: Requested explicitly (FR-008, FR-009; items 3 and 4 below).

**Scope**: The user gave an exact, ordered list of six items. Task numbers T001–T006 match that
order literally, rather than being grouped into Setup/Foundational/User-Story phases, to avoid the
kind of renumbering-vs-ordering mismatch flagged by `/speckit-analyze` on feature 1b. `[US1]` marks
the JSON-log-shape work (spec User Story 1); `[US2]` marks the request-id work (User Story 2).

## Tasks

- [X] T001 [US1] Change `backend/app/core/logging.py`: add a `JsonFormatter(logging.Formatter)`
  class whose `format()` returns `json.dumps({"time": ..., "level": record.levelname, "message":
  record.getMessage(), "request_id": getattr(record, "request_id", "")})`, with `time` as
  `datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat()` (e.g.
  `"2026-12-20T15:04:05.123456+00:00"`). In `setup_logging()`, attach one `logging.StreamHandler()`
  with `JsonFormatter()` to the `"app"` logger — but only if that logger does not already have a
  handler (`if not logger.handlers:`), so calling `setup_logging()` a second time never adds a
  second handler. The startup call becomes `logger.info("app startup", extra={"request_id": ""})`.
  Give `log_request()` a new parameter, `request_id: str = ""` (the default keeps `main.py`'s
  existing call from feature 1b working until T002 updates it), and pass it through as
  `extra={"request_id": request_id}`.
  **Check**: from `backend/`, `uv run python -c "from app.core.logging import JsonFormatter, setup_logging, log_request; print('ok')"` prints `ok` with no error.

- [X] T002 [US2] Change `backend/app/main.py`: add `import re` and `import uuid`. In the existing
  `log_each_request` middleware, before calling `call_next`, read
  `incoming = request.headers.get("X-Request-ID")`; if `incoming` is not `None` and
  `re.fullmatch(r"[A-Za-z0-9_-]{1,64}", incoming)` matches, set `request_id = incoming` (e.g.
  `"my-own-id-123"`), otherwise set `request_id = str(uuid.uuid4())` (e.g.
  `"3fa85f64-5717-4562-b3fc-2c963f66afa6"`). After `call_next` returns the response, set
  `response.headers["X-Request-ID"] = request_id`, then call
  `log_request(request.method, request.url.path, response.status_code, request_id)`.
  **Check**: from `backend/`, with `APP_ENV` set, `uv run python -c "from app.main import app; print('ok')"` prints `ok` with no error.

- [X] T003 [US1] Extend `backend/tests/test_logging.py`: add
  `test_log_line_is_valid_json_with_required_fields` — using `caplog`, set
  `caplog.handler.setFormatter(JsonFormatter())`, call `setup_logging()`, then for the captured
  startup line call `json.loads()` on it and assert the parsed object has `time`, `level`,
  `message` and `request_id` keys. Add `test_setup_logging_is_idempotent` — call `setup_logging()`
  twice, then trigger one log call (e.g. `logger.info("x", extra={"request_id": ""})`) and assert
  exactly one matching line appears in `caplog.text` (not two), proving no second handler was added.
  **Check**: from `backend/`, `uv run pytest tests/test_logging.py -v` shows all tests passing.

- [X] T004 [US2] Create `backend/tests/test_request_id.py`: using `TestClient(app)` and `caplog`
  (with `caplog.handler.setFormatter(JsonFormatter())`), write one test with three parts: (1) call
  `/healthz` with header `X-Request-ID: my-own-id-123` and assert the response header
  `X-Request-ID` equals `"my-own-id-123"` and the matching parsed log line's `request_id` also
  equals `"my-own-id-123"`; (2) call `/healthz` with no `X-Request-ID` header and assert the
  response header is non-empty and equals the matching log line's `request_id`; (3) call
  `/healthz` with header `X-Request-ID` set to 100 repeated `"a"` characters and assert the
  response header is **not** that 100-character value (it was replaced per FR-011).
  **Check**: from `backend/`, `uv run pytest tests/test_request_id.py -v` shows the test passing.

- [X] T005 Run the full suite and the app manually. **Check**: from `backend/`, `uv run pytest -v`
  shows every test passing (feature 1a's, 1b's, and this feature's). Then, with `APP_ENV` set,
  `uv run uvicorn app.main:app --reload`, and in another terminal
  `curl.exe -s -i http://localhost:8000/healthz`: confirm the console printed one JSON log line
  for that request and the response carries an `X-Request-ID` header matching that line's
  `request_id`. Stop the app afterward.

- [X] T006 Update `docs/status.md` (describe what 1b2 added) and mark the `1b2` row in
  `docs/roadmap.md` as done. **Check**: `git diff docs/status.md docs/roadmap.md` shows the
  intended text.

## Dependencies & Execution Order

- T001 and T002 touch different files but T002 depends on T001: `log_request()`'s new
  `request_id` parameter (added in T001) must exist before T002 can pass a real id to it. They are
  not marked `[P]`.
- T003 depends on T001 only (it tests `logging.py` directly, importing `JsonFormatter` and
  `setup_logging`; it does not need `main.py`'s middleware).
- T004 depends on T001 and T002 (it drives the real app through `TestClient`, so both the
  formatter and the middleware must already be in place).
- T005 depends on T001–T004 (it runs everything together).
- T006 depends on T005 (the docs should describe what was actually verified working).

## Parallel Example

T001 and T002 touch different files, but because of the `log_request()` dependency above they
should still be done in order, not in parallel. There is no safe `[P]` pair in this feature — every
task either depends on the one before it or is a documentation/verification step.

## Implementation Strategy

Do the tasks in order, T001 to T006, confirming each Check before starting the next — the same
approach used for feature 1b. User Story 1 (JSON log shape) is complete and independently checkable
after T001 and T003; User Story 2 (request id) builds on it and is complete and independently
checkable after T002 and T004.
