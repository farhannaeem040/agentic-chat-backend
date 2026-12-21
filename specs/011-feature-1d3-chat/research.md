# Phase 0 Research: Chat route

## 1. How the request body is validated

**Decision**: Two Pydantic models in `backend/app/api/chat.py`: `ChatRequest` (one field, `message:
str`, with `Field(min_length=1, max_length=4000)`) and `ChatResponse` (one field, `reply: str`).
`ChatRequest` sets `model_config = ConfigDict(extra="forbid")` so any field besides `message` (for
example a caller-supplied `user_id`) makes FastAPI return 422 automatically, before the route body
ever runs.

**Rationale**: FastAPI already turns a Pydantic validation failure into a 422 response with no extra
code. Using `min_length`/`max_length`/`extra="forbid"` means the whole of FR-002, FR-003, and FR-004
are satisfied by field declarations a C# developer can read as plainly as data-annotation attributes
on a DTO — no hand-written `if` checks, no new logic to get wrong.

**Alternatives considered**: Hand-written validation inside the route function (checking
`len(message)` and looking for unexpected keys on a raw `dict` body). Rejected: it duplicates what
Pydantic already does correctly, adds branching to a route that Principle/FR-006 says must hold no
logic, and is more code to read for the same result.

## 2. Where the actual work happens

**Decision**: One function, `run_chat(message: str) -> str`, in a new
`backend/app/services/chat_service.py`. The route's handler is one line: `return
ChatResponse(reply=run_chat(request.message))`.

**Rationale**: FR-006 requires the route to hold no logic beyond accepting the request and returning
the result. Matches the project's own layer rule in `CLAUDE.md` ("api calls services, which calls
agent") and the existing shape of `app/api/ready.py`, which also calls exactly one function from
outside `api/` and turns its answer into a response.

**Alternatives considered**: Putting the `AgentState` construction and graph invocation directly in
the route. Rejected: that is exactly what FR-006 and FR-007 forbid, and it would make `app/api/`
import `app/agent/` directly, breaking the project's layer rule.

## 3. When the graph is built

**Decision**: `backend/app/services/chat_service.py` calls `build_graph()` once, at module level,
into a module-level name (`_compiled_graph`), the moment the module is first imported (which happens
once, when `app/main.py` imports the chat router at process startup).

**Rationale**: FR-008 requires the graph to be assembled once when the project starts, not per
request. A plain module-level assignment is the simplest way to do that in Python — no lazy-loading
helper, no cache decorator, nothing a C# developer would need to puzzle over (a `static readonly`
field initialized at class load time is the closest C# analogy).

**Alternatives considered**: A lazy-build-and-cache function (build the graph on first call, keep it
in a global, skip rebuilding after that). Rejected: it is strictly more code for the same outcome —
module-level assignment already only runs once per process, with no extra branching needed.

## 4. Where `app_env` is read, and why it is *not* cached alongside the graph

**Decision**: `run_chat()` reads `app_env` with a fresh `Settings().app_env` call every time it
runs, rather than reading it once into a module-level variable the way the graph is cached.

**Rationale**: The project's `Settings` class (`backend/app/core/config.py`) already reads `APP_ENV`
from the real environment on every construction, and building it is cheap (no I/O beyond reading
already-loaded environment variables). Reading it fresh each call lets a test flip `APP_ENV` with
pytest's `monkeypatch.setenv("APP_ENV", "local")` immediately before one specific call to `run_chat`
(or one specific request through the route), without needing to rebuild or patch the cached graph or
touch any other test. Caching it alongside the graph would make the environment-gated debug log
(point 5 below) untestable without reaching into module internals — the opposite of simple.

**Alternatives considered**: Reading `app_env` once at module level, the same way the graph is
cached. Rejected: the graph never changes after startup, but which environment is active is exactly
the thing the spec's clarified behavior (production vs. not) depends on, and exactly what the tests
in point 6 below need to vary per test case.

## 5. The one place allowed to log free text

**Decision**: One function, `log_message_for_debug(message: str, app_env: str) -> None`, added to
the existing `backend/app/core/logging.py` (the project's one file that already owns every log-line
shape, per Principle 7 and its own header comment). It returns immediately, writing nothing, when
`app_env == "prod"`. Otherwise it writes `message` in full, at `DEBUG` level, through the existing
`"app"` logger, with `request_id=""` (there is no request id available at the service layer, and
none is needed to satisfy the spec). The `prod` check lives inside this one function, not at its
call site in `chat_service.py`.

**Rationale**: This is the feature that first needs to log message text at all, and the spec's
clarified Session 2026-12-21 answer requires it to never happen in production, however a caller
invokes it. Keeping the check inside the function — rather than trusting every future call site to
remember to check first — means there is exactly one place in the whole project where a free-text
parameter is accepted, and exactly one place to audit, change, or later move (see the note below).
This matches `docs/nodes/03-check-input.md`'s own "Follow up from feature 1d3" note, which already
names this exact function's future obligation: once feature 3 adds card masking, that feature must
move this call so it logs the *masked* text instead of the raw text — a comment on the function
records that forward-pointing fact now, so it is not lost.

**Alternatives considered**: Checking `app_env == "prod"` in `chat_service.py` before calling a
generic `logger.debug(message)`. Rejected: then two places (the service and the helper) would each
need to agree on the rule, and any later caller of a generic debug-log helper could forget the
check — exactly the kind of mistake Principle 7 exists to prevent.

## 6. Making `setup_logging`'s new parameter test-safe

**Decision**: `setup_logging(log_dir: str = "logs", app_env: str = "prod") -> None` gains a second
parameter, `app_env`, defaulting to `"prod"`. It sets the `"app"` logger to `logging.DEBUG` when
`app_env` is `"local"` or `"test"`, and to `logging.INFO` otherwise (the function's existing,
unchanged behavior). `app/main.py`'s one real call site becomes `setup_logging(settings.log_dir,
settings.app_env)`.

**Rationale**: Every existing call to `setup_logging()` — the two bare calls in
`tests/test_logging.py` and the one call in `tests/test_log_file.py` (via `app.main`'s own
module-level call during import) — keeps its exact existing behavior, because the default,
`"prod"`, reproduces the old, unconditional `logging.INFO`. No existing test needs to change for
this reason (`tasks.md` still re-runs them to confirm). Defaulting to the safe choice, rather than
to `"local"`/`"test"`, also matches Principle 7 itself: a caller that does not say otherwise gets the
production-safe behavior.

**Alternatives considered**: Making `app_env` a required parameter. Rejected: it would force editing
every existing bare call to `setup_logging()` for no behavioral benefit, since a safe default already
exists and the project's own convention (`log_dir` already has a default) favors defaults for
optional configuration.

## 7. How the clarified logging behavior is tested without relying on process-wide state

**Decision**: Tests that need to prove the debug line appears use
`monkeypatch.setenv("APP_ENV", "local")` (or `"test"`) immediately before making the request or
calling `run_chat`/`log_message_for_debug`, and `caplog.set_level(logging.DEBUG, logger="app")` (or
`logging.INFO`, with no `logger=` argument, for the "message never leaks at INFO+" case) to control
exactly what the test captures — the same `caplog.set_level` pattern `tests/test_logging.py` and
`tests/test_request_id.py` already use. The test that proves the gate is the environment, not the
level, calls `log_message_for_debug(SAMPLE_TEXT, app_env="prod")` directly, with
`caplog.set_level(logging.DEBUG, logger="app")` active throughout, and asserts the text still never
appears — proving the function's own internal check, not the ambient log level, is what stops it.

**Rationale**: This project's test suite shares one process (and therefore one `"app"` logger
instance) across every test file, since pytest imports `app.main` once per session. Relying on
whatever level `setup_logging()` last set would make these tests order-dependent. `caplog.set_level`
overrides the named logger's effective level for the duration of one test only, and
`monkeypatch.setenv` is reverted automatically after each test — both are the project's existing,
already-proven pattern for exactly this kind of test, so no new test technique is introduced.

**Alternatives considered**: Asserting on whatever level the real app happens to be running at
(`"test"`, from `tests/conftest.py`'s `APP_ENV`). Rejected: it would make the three debug-log tests
silently depend on `tests/conftest.py` never changing `APP_ENV`, and would not let a single test file
prove both the `"local"/"test"` case and the `"prod"` case side by side.

## Summary of resolved unknowns

No `NEEDS CLARIFICATION` markers remain in the Technical Context — every item above was either
already fixed by an earlier feature (language, dependencies, test framework) or resolved by a
decision recorded here.
