# Research: Config and logging

## Settings: how configuration is read

**Decision**: One class, `Settings`, in `backend/app/core/config.py`, built with `pydantic-settings`'s
`BaseSettings`. It reads from environment variables first and falls back to a local `.env` file.
For now it has exactly one required field, `APP_ENV`, restricted to the literal values `local`,
`test` or `prod`. Building `Settings()` with `APP_ENV` missing raises a `pydantic` validation error;
The field is declared with `validation_alias="APP_ENV"`, so the error text names `APP_ENV` exactly as written
(not `app_env`). `main.py` does not catch the error: the app simply stops at startup and the error is the message.

**Rationale**: `pydantic-settings` is the standard, well-known way to do this in FastAPI projects, and
it gives both "read from env/`.env`" and "validate and fail with a clear error" in one small class —
exactly the two things the user asked for, with no hand-written parsing code. The user explicitly
chose it and named the class, file and field.

**Alternatives considered**:
- Plain `os.environ.get(...)` calls with manual `if value is None: raise ...` checks. Rejected: more
  lines, no validation of allowed values, and the "which setting is missing" message has to be written
  by hand for every setting instead of coming from one library.
- `python-dotenv` alone (just loading `.env` into `os.environ`). Rejected: still needs the manual
  checks above; `pydantic-settings` already uses `python-dotenv` internally, so nothing is lost.

## Logging: how the no-leak rule is enforced

**Decision**: One module, `backend/app/core/logging.py`, using only the standard library `logging`
module (no new dependency). It exposes `setup_logging()`, called once at startup, and one small
helper function that is the *only* function in the codebase allowed to call a logger with facts about
a request (for example, method and path) — never with arbitrary text. `main.py` calls `setup_logging()`
at startup (producing one startup log line) and calls the helper once per request (producing one log
line per request).

**Rationale**: The constitution's Principle 7 rule — "At INFO level and above, logs never contain
message text, prompts or tool arguments" — is easiest to guarantee by never handing that content to a
logger in the first place, enforced in one place. A single helper with a narrow, fixed set of
parameters (for example `method: str`, `path: str`, `status_code: int`) cannot be called with a
message, a prompt or a tool argument by accident, because its signature has no slot for one.

**Alternatives considered**:
- A logging `Filter` or `Formatter` that scans outgoing log text for "message-like" content and
  redacts it. Rejected: redaction-by-pattern is a much larger, fuzzier piece of code than a one-helper
  discipline, and it can never be fully certain to catch everything — the project's "simple and
  readable" rule favors the smaller, certain approach.
- JSON-formatted log lines. Out of scope for this feature per the spec's Assumptions (deferred to a
  later feature, along with the `X-Request-ID` header); plain text lines from the standard formatter
  are enough to prove the no-leak rule.

## Testing: how the two new behaviors are proven offline

**Decision**: Two new test files, each with one test function, using only dependencies already present
from Feature 1a (`pytest`, `httpx`, FastAPI's `TestClient`) plus pytest's own built-in fixtures:
- `test_config.py` uses `monkeypatch.delenv("APP_ENV", raising=False)` to guarantee `APP_ENV` is absent,
  then asserts that constructing `Settings()` fails with an error that names `APP_ENV`.
- `test_logging.py` uses `monkeypatch.setenv("APP_ENV", "test")`, pytest's `caplog` fixture to capture
  log records during startup and one `client.get("/healthz")` call, and asserts that a sample piece of
  text (standing in for a message) never appears anywhere in the captured log text.
- `test_health.py` (Feature 1a) is unchanged. A new `tests/conftest.py` sets `APP_ENV=test` before every
  test, so it keeps passing offline without needing a real `.env` file.
- `test_config.py` builds `Settings(_env_file=None)` so a local `.env` on the developer's machine cannot hide the failure.

**Rationale**: `monkeypatch` and `caplog` are built into pytest already, so no new dev dependency is
needed. Setting `APP_ENV` inside each test (rather than relying on a real `.env` file existing) keeps
every test independent and offline, matching Feature 1a's existing pattern and Principle 6
(Free, Repeatable Tests).

**Alternatives considered**:
- Writing a real `backend/.env` file for tests to read. Rejected: makes tests depend on file state
  outside the test itself, and risks a real `.env` file being created and accidentally committed.

## Packages

**Decision**: Add exactly one new runtime dependency, `pydantic-settings`, via `uv add pydantic-settings`
from the `backend/` folder. No new dev dependency. No `requirements.txt`, no direct `pip`, per
`docs/decisions/0006-use-uv.md` and Feature 1a's precedent.

**Rationale**: User's explicit instruction; matches the project's one dependency-management tool.

**Alternatives considered**: None — this was specified directly.

## `.env.example` and `.gitignore`

**Decision**: Add `backend/.env.example` containing `APP_ENV=` with a comment, and no real value.
Confirmed the top-level `.gitignore` already contains `.env` and `.env.*` (lines 2–3), so `backend/.env`
is already excluded from git with no change needed.

**Rationale**: Matches FR-002 (list every variable name, no real secret) and the user's instruction to
confirm `.env` is already git-ignored rather than adding a new ignore rule.

**Alternatives considered**: None needed — the existing `.gitignore` already covers this.
