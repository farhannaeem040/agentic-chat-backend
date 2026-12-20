# Phase 0 Research: JSON logs and request id

## Decision: JSON log formatting via a small `logging.Formatter` subclass

**Rationale**: The standard library's `logging` module already supports swapping in a custom
`Formatter`. A `JsonFormatter(logging.Formatter)` whose `format()` builds a plain `dict` — `time`,
`level`, `message`, `request_id` — and returns `json.dumps(that_dict)` needs no new package and
keeps the whole change inside `logging.py`, matching the user's instruction exactly.

**Alternatives considered**:
- A third-party JSON logging package (e.g. `python-json-logger`) — rejected: explicitly forbidden
  ("do not add a new package"), and unnecessary for four fields.
- Building the JSON string by hand with f-strings — rejected: `json.dumps` already escapes
  quotes/newlines correctly; hand-building risks invalid JSON if `message` ever contains a quote.

## Decision: `time` is an ISO 8601 UTC timestamp string

**Rationale**: `datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat()` (e.g.
`"2026-12-20T15:04:05.123456+00:00"`) is standard-library-only, sortable as text, and unambiguous
across machines — a reasonable default per the spec's "implementation detail left to planning."

**Alternatives considered**: Unix epoch seconds (`record.created` as-is) — rejected: readable JSON
logs are more useful to a human skimming them, and the spec's own example data is request-id text,
not timestamps, so no requirement forces epoch format.

## Decision: `request_id` reaches the formatter via `extra={"request_id": ...}`, not global state

**Rationale**: `logger.info(msg, extra={"request_id": request_id})` attaches `request_id` as a
plain attribute on the `LogRecord`; `JsonFormatter.format()` reads it with
`getattr(record, "request_id", "")`. This is the standard library's own mechanism for attaching
per-call data to a log record — no `contextvars`, no module-level mutable state, and it matches
the user's instruction to pass the id "as a plain argument, not through hidden global state."
`log_request()` gains one new parameter, `request_id: str`, and passes it straight through as
`extra`. `setup_logging()`'s one startup line passes `extra={"request_id": ""}`, matching the
spec's Assumption that the startup line has no real request behind it.

**Alternatives considered**: A `contextvars.ContextVar` set by the middleware and read by the
formatter — rejected: it is "hidden global state" from the call site's point of view, and a plain
parameter is simpler for a feature this small (Principle 8).

## Decision: the JSON formatter is attached directly to the `"app"` logger, not via `logging.basicConfig`

**Rationale**: `logging.basicConfig()` installs a handler with the library's default text
formatter on the root logger. Since this app only ever writes through its own `"app"` logger
(`logging.getLogger("app")`), `setup_logging()` instead creates one `StreamHandler`, sets its
formatter to `JsonFormatter()`, and adds it directly to the `"app"` logger. This keeps every line
*this app* writes as JSON without needing to touch or reconfigure uvicorn's own `"uvicorn"` /
`"uvicorn.access"` loggers, which are out of scope for this feature (the spec's FR-001 concerns
the app's own log lines, the same scope feature 1b already established for the no-leak rule).

**Alternatives considered**: Calling `basicConfig` with a custom `format=` string — rejected:
`basicConfig`'s format string cannot produce valid escaped JSON for an arbitrary `message`, only
a fixed text layout.

## Decision: request id validation is one `re.fullmatch` check, per FR-011

**Rationale**: `re.fullmatch(r"[A-Za-z0-9_-]{1,64}", candidate)` is a single standard-library call
that enforces both the length ("at most 64 characters") and character-set ("letters, digits, dash,
underscore") rules from FR-011 in one place. A `None` result (missing header, empty header, too
long, or containing any other character) all take the same "generate a new id" path — this also
covers the spec's edge case for an empty header without a separate check.

**Alternatives considered**: Checking length and character set as two separate `if` statements —
rejected: slightly more code for the same result; one regex is simpler to read and to test.

## Decision: a generated id is `str(uuid.uuid4())`

**Rationale**: The standard library's `uuid4()` produces a random 36-character id
(e.g. `"3fa85f64-5717-4562-b3fc-2c963f66afa6"`) made only of lowercase hex digits and dashes — it
always satisfies FR-011's own character rule, so a generated id can never be rejected by the same
check used on a caller-supplied one.

**Alternatives considered**: `uuid.uuid4().hex` (no dashes) — rejected: no functional difference,
but the dashed form is the more conventional, more readable rendering and is explicitly named in
the user's instruction ("generate a uuid4").

## Decision: tests read the formatted JSON text via `caplog.handler.setFormatter(JsonFormatter())`

**Rationale**: pytest's `caplog` fixture attaches its own handler to capture `LogRecord`s, which by
default uses its own plain-text formatter, not the app's `JsonFormatter`. Setting
`caplog.handler.setFormatter(JsonFormatter())` in the test before triggering the request makes
`caplog.text` contain the real JSON line(s) the app would actually write, so the test can
`json.loads()` each non-empty line and assert on its fields — testing the real formatter, not a
re-implementation of it.

**Alternatives considered**: Capturing `sys.stdout` directly — rejected: more moving parts for no
extra confidence, since `caplog` already gives line-by-line access to formatted output once its
handler's formatter is set.

## Decision: one new test file, `test_request_id.py`, instead of adding to `test_logging.py`

**Rationale**: `test_logging.py` already holds the no-leak test from feature 1b and now gains the
JSON-shape test — both are about *log formatting*. The id echo/generate/reject behavior is really
about the *middleware's* contract (response header + matching log line), so a separate small file
keeps each file's one responsibility clear and matches the plan's one-test-per-concern shape.

**Alternatives considered**: One shared test file for everything new in 1b2 — rejected: would mix
two distinct concerns (log line shape vs. header/id behavior) in one file, against Principle 8's
preference for small, clear pieces.
