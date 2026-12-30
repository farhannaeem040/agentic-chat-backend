# Status

Rewritten at the end of every session. Keep it under one page. Link to the roadmap for progress, do not copy it here.

**Last updated:** 2026-12-30 (feature 4a)

## Where we are
* Feature 1a, Run a web app, is done. `backend/` is a uv project (FastAPI + uvicorn, pytest +
  httpx for tests). `GET /healthz` returns `{"status": "ok"}`, proven by one passing test.
* Feature 1b, Config and logging, is done. `app/core/config.py` reads `APP_ENV` from the
  environment or `backend/.env`; a missing `APP_ENV` stops the app at startup and names it.
  `app/core/logging.py` writes a startup line and one line per request, through the one helper
  that can never be given message text, a prompt, or a tool argument.
* Feature 1b2, JSON logs and request id, is done. Every line `app/core/logging.py` writes is one
  line of JSON (`time`, `level`, `message`, `request_id`), through the same one helper as 1b. The
  middleware in `app/main.py` reads `X-Request-ID` from the request, reuses it only if it is at
  most 64 characters of letters/digits/dash/underscore, otherwise generates a `uuid4`; the response
  always carries that id back, and it matches the `request_id` in that request's log line.
* Feature 1b3, Daily log file, is done. `app/core/logging.py`'s `DailyFileHandler` writes the same
  JSON line to `LOG_DIR/app-YYYY-MM-DD.log` (default `LOG_DIR` is `"logs"`), rolling to a new file
  the moment the UTC date changes. A file problem (bad folder, full disk) is caught inside the
  handler itself, so the app still starts and keeps logging to the console either way. `logs/` and
  `backend/logs/` are git-ignored.
* Feature 1c1, Postgres in Docker, is done. `backend/docker-compose.yml` starts one service, `db`
  (`postgres:16`), with a named volume (`pgdata`) so data survives a restart, a `pg_isready`
  healthcheck, and the port published on `127.0.0.1:5432` only. `POSTGRES_DB`, `POSTGRES_USER` and
  `POSTGRES_PASSWORD` come only from `backend/.env`, which Compose reads automatically;
  `POSTGRES_PASSWORD` uses `${POSTGRES_PASSWORD:?...}` so Compose refuses to start with a clear
  message if it is missing or empty. `Settings` gained `extra="ignore"` so the same three lines in
  `.env` don't stop the app from starting — the app does not read them yet. The app itself is not
  containerized; it still runs with `uv run`.
* Feature 1c2, Connect and readyz, is done. `Settings` gained five required/optional fields
  (`postgres_db`, `postgres_user`, `postgres_password` required — `postgres_password` is a
  `SecretStr`, never a plain `str` — plus `postgres_host` default `"localhost"` and `postgres_port`
  default `5432`). `backend/app/db/connection.py` builds the connection address with SQLAlchemy's
  `URL.create` (never a formatted string) and creates a SQLAlchemy engine that never connects by
  itself; `backend/app/db/check.py`'s one function, `database_is_up()`, opens one connection, runs
  `select 1`, and on any failure logs only the exception's class name through a new
  `log_database_not_ready()` helper in `app/core/logging.py` — never the exception's own text, so a
  wrong password can never leak. `GET /readyz` (`app/api/ready.py`) calls that one function and
  returns `200 {"status": "ok"}` or `503 {"status": "database unavailable"}`; `GET /healthz` is
  untouched and keeps working while the database is down. One known limitation, found during
  testing and accepted rather than fixed: on a machine where `localhost` resolves to both an IPv6
  and an IPv4 loopback address, the database driver tries each with its own 2-second timeout before
  giving up, so an unreachable database can take close to 4 seconds to report `503`, not exactly 2
  (documented in `specs/006-connect-and-readyz/spec.md`'s Assumptions).
* Feature 1c3, Migrations and first tables, is done. Alembic is set up in `backend/migrations/`
  (`uv add alembic`, `uv run alembic init migrations`); `alembic.ini`'s `sqlalchemy.url` is left
  blank, and `migrations/env.py` builds its connection the same way the app does, from `Settings()`
  and the existing `get_engine()`, so no password is ever written to a file. `backend/app/db/models.py`
  defines one `Base` and three SQLAlchemy 2.0 mapped classes — `Thread`, `Message`, `Run` — with
  Python-generated UUID ids (`default=uuid.uuid4`), UTC timestamps (`DateTime(timezone=True)`), every
  column `NOT NULL` except `runs.finished_at`, and `ondelete="CASCADE"` foreign keys from
  `messages.thread_id`/`runs.thread_id` to `threads.id`. One hand-written migration,
  `migrations/versions/0001_create_threads_messages_runs.py`, creates `threads`, `messages`, `runs`
  in that order and drops them in reverse; `uv run alembic upgrade head` is safe to run twice, and
  `downgrade base` removes all three cleanly. A new offline test, `test_settings_sync.py`, compares
  every `Settings` field's env var name against `backend/.env.example` and fails, naming the
  difference, if they ever drift apart. No row-reading/writing code, routes, app Dockerfile, login,
  or other tables were added — this feature only adds table structure.
* Feature 1c4, App in Docker, is done, closing slice 1c. `backend/Dockerfile` (single stage) builds
  from `python:3.12-slim`, copies `uv` in from `ghcr.io/astral-sh/uv:0.13.4`, runs
  `uv sync --frozen --no-dev` before copying the rest of the source (so the dependency layer is
  cached), and starts `uvicorn app.main:app --host 0.0.0.0 --port 8000`. `backend/.dockerignore`
  keeps `.env`, `.env.*`, `.venv`, `logs`, caches, `tests`, `.git` and `specs` out of the build
  context — a comment on each pattern must sit on the line *above* it, since `.dockerignore` (like
  the Dockerfile's own `ENV` lines) treats a trailing `# ...` as part of the pattern, not a comment,
  which silently broke the `.env` exclusion until caught by the new offline test and fixed.
  `backend/docker-compose.yml` gained a second service, `app`: `build: .`, `depends_on: db:
  condition: service_healthy`, `env_file: .env` with `POSTGRES_HOST`/`POSTGRES_PORT` overridden to
  `db`/`5432` underneath (so the container always reaches the database over the Compose network
  regardless of the host-facing values in `.env`), port published on `127.0.0.1:8000` only, and
  `./logs:/app/logs` bind-mounted so daily log files are readable from the host. A new offline test,
  `test_dockerignore.py`, asserts `.dockerignore` exists and lists a line that is exactly `.env`.
  Manually verified: `docker compose up --build` brings up both containers in the right order;
  `/healthz` and `/readyz` both succeed through the container; `docker compose exec app alembic
  upgrade head` creates the tables from 1c3; the three tables survive a `down`/`up` cycle; and
  `uv run uvicorn` on the host still works unchanged, with the database reachable at
  `127.0.0.1:${POSTGRES_PORT}` as before. No new routes, tables, login, production server setup,
  reverse proxy or CI were added.
* Feature 1d1, State and one node, is done, opening slice 1d. `backend/app/agent/state.py` defines
  one `@dataclass AgentState` with nine fields (`user_id`, `message`, `context`, `plan`,
  `step_index`, `results`, `replan_count`, `status`, `answer`), every one with a plain default so
  `AgentState()` always succeeds; the three collection fields (`context`, `plan`, `results`) use
  `field(default_factory=...)`, not a plain `{}`/`[]`, so no two states ever share one mutable
  collection. `backend/app/agent/nodes/reply_to_user.py` is the one thin node, returning
  `{"answer": "Not built yet"}` and nothing else. `backend/app/agent/graph.py`'s `build_graph()`
  wires a one-node `StateGraph(AgentState)` (`START → reply_to_user → END`) and compiles it with no
  checkpointer, per `docs/decisions/0005-no-langgraph-checkpointer.md`. Checked directly by
  installing `langgraph` 1.3.5 and running it: `invoke()` returns a plain `dict`, not an `AgentState`
  instance, even though the graph's schema is the dataclass — every test reads `result["answer"]`,
  not `result.answer`. Nothing under `app/agent/` imports from `app/api/` or `app/db/`. No route,
  service, model call, tool, database access, second node or branch were added.
* Feature 1d2, All empty nodes, is done. `backend/app/agent/graph.py` is rebuilt around one plain,
  ordered list, `NODES`, of `(name, function)` pairs: `check_input`, `context_builder`, `planner`,
  `check_plan`, `executor`, `check_permission`, `run_tool`, `check_tool_result`, `compare_to_plan`,
  `check_output`, then `reply_to_user` last — the whole main path from `docs/overview.md`'s picture,
  in that exact order, with `build_graph()` looping over `NODES` to wire `START → ... → END` instead
  of eleven separate `add_edge` calls. The ten new nodes each live in their own one-line file under
  `backend/app/agent/nodes/`, each returning `{}` (an empty update, so `AgentState` passes through
  unchanged) and each with a header comment naming the later feature that will fill it in (per
  `docs/roadmap.md`: `check_input`→3, `context_builder`→4, `planner`/`check_plan`→6, `executor`→7,
  `check_permission`→8, `run_tool`/`check_tool_result`→9, `compare_to_plan`→10, `check_output`→14).
  `reply_to_user` is unchanged from feature 1d1. Three new/updated offline tests confirm: the
  compiled graph's 13-entry node list (`__start__` + the eleven names + `__end__`) matches exactly,
  in order; running `AgentState(message="hello")` through the full chain still returns the same
  fixed answer and unchanged message, with every other field still at its 1d1 default; and each of
  the ten new nodes, called alone, returns `{}`. No branch, condition, loop, route, service, model
  call, tool, database access or new package was added.
* Feature 1d3, Chat route, is done, closing slice 1d. `backend/app/api/chat.py` adds `POST
  /api/v1/chat`: a `ChatRequest` (`message`, `min_length=1`, `max_length=4000`,
  `extra="forbid"` so a caller can never add their own `user_id`) and a `ChatResponse` (`reply`).
  The route holds no logic of its own; it calls one new function, `run_chat()`, in
  `backend/app/services/chat_service.py` (a new folder), which builds `_compiled_graph` once at
  module import (not per request), builds `AgentState(user_id="anonymous", message=message)` (the
  placeholder user id, until feature 2 adds login), invokes the graph, and returns
  `result["answer"]` — still `"Not built yet"`. `app/main.py` registers the route and now passes
  `settings.app_env` into `setup_logging()`. The clarified, environment-gated debug line lives in
  `app/core/logging.py`: `setup_logging(log_dir, app_env)` sets the `"app"` logger to `DEBUG` only
  for `app_env` `"local"`/`"test"` (anything else, including a typo, falls through to `INFO`), and
  the new `log_message_for_debug(message, app_env)` is the one function in the project with a
  free-text parameter — its `if app_env not in ("local", "test"): return` is the first line, before
  the logger is touched, so a message can never reach a log line in production, regardless of the
  ambient log level; a comment on it says feature 3 must move this call to log the masked text, not
  the raw text, once card masking exists (`docs/nodes/03-check-input.md`). 16 new offline tests
  cover the success path, all four invalid-input shapes (empty/missing/over-length/extra field,
  each with `X-Request-ID` checked on a rejection too), the graph-built-once and
  no-agent-import structural checks, and all three debug-log level/environment combinations through
  the real route, plus 4 new direct-call tests on `log_message_for_debug` and `setup_logging`
  themselves. No login, database access, model call, tool, streaming or other route was added.

* Feature 1e, Layer rules and test commands, is done, closing slice 1e. A new offline test,
  `backend/tests/test_layer_rules.py`, scans every `.py` file under `backend/app/` with Python's
  own `ast` module (not text matching — a text-based check in feature 1d3 had already produced
  one false positive from a comment, so `ast` was chosen to parse only real import statements)
  and fails, naming the file and the forbidden import, when a layer imports something CLAUDE.md
  does not allow: `api → services`/`core`, `services → agent`/`core`, `agent →
  tools`/`policy`/`safety`/`llm`/`core`, and only `db` may import `db`. A file's layer comes
  purely from its own folder path, so `agent/nodes/*.py` is covered automatically and the rule
  will cover `tools/`, `policy/`, `safety/`, `llm/` the moment a later feature creates them, with
  no change to this file; `main.py` (no subfolder) is exempt, since it is the composition root.
  One file already broke the rule before this feature existed: `app/api/ready.py` imports
  `app/db/check.py` directly (added in feature 1c2). That import is not changed here; instead it
  is carried forward as one explicit, commented entry in the new file's `KNOWN_EXCEPTIONS` list,
  naming the file and the import, so the checker still finds it every run and the full suite
  still passes — the file is never silently skipped or silently fixed. A second test in the same
  file proves the checker logic itself works, independent of today's code: it plants a fake file
  with a forbidden import into a throwaway temp folder and asserts the same scanning function
  reports it. `CLAUDE.md` and `README.md` both now state the one command that already ran the
  whole suite offline, `uv run pytest` from `backend/` — no database, no model provider; the full
  suite is 61 tests (59 from before this feature, plus these 2 new ones). No app code was changed
  to fix a layer violation, and no new package was added.

* Feature 2a, Read a token, is done, opening slice 2 (Gateway). A new required setting,
  `JWT_SECRET` (a `SecretStr`, no default), was added to `Settings` and to `backend/.env.example`
  with a comment explaining how to generate one; the developer's own `backend/.env` was given a
  freshly generated value by a script, never printed. A new top-level layer, `backend/app/gateway/`
  (added to CLAUDE.md's Folders line and to the layer-rule test's `ALLOWED_TARGETS` as `"gateway":
  ["core"]`), holds the whole capability in one file, `token.py`: `TokenRejected` (one plain error,
  always the fixed message `"token rejected"`, never the token or the secret), `TokenResult`
  (`user_id`, `role`), and `read_token(token: str) -> TokenResult`. `read_token` decodes an
  HS256-signed JWT with PyJWT (the one new dependency), requires `exp`, `sub` and `role` to all be
  present and not expired, and rejects everything else the same way: a missing or empty token
  (checked before decoding), an expired token, a token signed with the wrong secret or a different
  algorithm (including an unsigned "alg: none" token and one signed with HS512), a malformed
  string, a token missing `sub` or `role` entirely, and a token whose `sub` or `role` is present
  but empty or not a string. 13 new offline tests in `backend/tests/test_gateway_token.py` (one
  valid case, twelve rejection cases) build their own tokens with a fake `JWT_SECRET` set in
  `conftest.py`, and each rejection test asserts the error's message is exactly `"token rejected"`
  — never the token, never the secret. The full suite grew from 62 to 75 tests, all still passing
  offline. Nothing outside `gateway/` imports it yet — `api` is deliberately not given permission
  in the layer rule — since no route, middleware, 401 response, rate limiting, or chat-service
  change was made; the chat route's placeholder user id is untouched. Feature 2a's own analysis
  (`/speckit-analyze`) flagged one documentation-only inconsistency (a stale Acceptance Scenario
  in `specs/013-read-token/spec.md` listing 7 of the spec's 10 rejection categories) that does not
  affect what was built or tested, left unresolved for a future edit.

* Feature 2b, Protect the chat route, is done. `POST /api/v1/chat` now requires a verified bearer
  token: a new FastAPI dependency, `get_current_caller` in `backend/app/api/auth.py`, reads the
  `Authorization` header, requires the exact form `Bearer <token>`, and calls feature 2a's
  `read_token`. A missing header, a non-`Bearer` scheme, an empty or whitespace-only token, or any
  token `read_token` itself rejects all raise the identical `HTTPException(401, detail=
  "Unauthorized", headers={"WWW-Authenticate": "Bearer"})` — one small `_unauthorized()` helper
  writes that shape once, so no raise site ever repeats it or leaks the token, the secret, or which
  check failed. Because this is a FastAPI dependency (`caller: TokenResult =
  Depends(get_current_caller)` on the route), it is resolved, and can fail, before the request body
  is ever parsed — confirmed by hand with a throwaway app before writing any code — so an empty or
  invalid body with no token is refused with 401, never 422. `chat_service.run_chat`'s signature
  changed to `run_chat(message: str, user_id: str) -> str`; the fixed `"anonymous"` placeholder is
  gone, and the route passes `caller.user_id` — the token's own verified `sub` — as the only source
  of identity. The token's `role` is read (`TokenResult` is returned whole) but used by nothing
  yet; it is reserved for feature 4 (context builder). One new layer-rule edge was added: `api` may
  now import `gateway` (`"api": ["services", "core", "gateway"]`), reflected in `CLAUDE.md`'s
  Layers line too. 15 new offline tests were added: `backend/tests/test_api_auth.py` (new file, 7
  tests) proves the dependency alone — one valid case and six rejection shapes (missing header,
  wrong scheme, empty/whitespace token, expired, wrong signature, malformed); `test_chat_route.py`
  gained 8 — the 401-before-422 ordering, the exact 401 body/header/request-id on every rejection
  shape, a proof that a malformed token's own text never leaks into the response or the logs, and
  a `monkeypatch`-based proof that the `user_id` reaching `run_chat` is exactly the token's `sub`,
  never a placeholder and never read from the body. The existing `test_extra_field_is_rejected`
  from feature 1d3 was strengthened (not duplicated) to also assert `run_chat` is never called when
  the body carries an extra field, even with a valid token — closing the one open item feature 2a's
  `/speckit-analyze` report flagged (FR-002/GW-5 could, until now, only be true by construction,
  with no route yet to prove it against a real request). Every other pre-existing chat-route test
  (12 of them) was updated to send a valid token via one shared `build_valid_token()` helper now in
  `conftest.py`. `GET /healthz` and `GET /readyz` are untouched — neither route was given the new
  dependency. The full suite grew from 75 to 90 tests, all still passing offline. No rate limiting,
  daily budget, use of the token's role, login/refresh flow, new package, or Docker change was
  added. Feature 2b's own `/speckit-analyze` report found one documentation-only inconsistency in
  its own `tasks.md` (two pre-existing test counts stated as 10 where the real file already had 12)
  — fixed in the spec folder before implementation, with no effect on what was built or tested.

* Feature 2c, Rate limit, is done, closing slice 2 (Gateway). A new setting,
  `RATE_LIMIT_PER_MINUTE` (an `int`, default 20, `ge=1`) — the project's first setting that is
  deliberately not a secret, so its value is written and shown directly in `backend/.env.example`
  and `backend/.env` — caps how many chat requests one verified caller may make per rolling
  60-second window. A new class, `RateLimiter`, in `backend/app/gateway/rate_limit.py`, keeps each
  caller's own request timestamps in a `dict`, guarded by a lock; its one method, `check(user_id)`,
  either records the request and returns `None` (allowed), or returns the whole number of seconds
  (rounded up, at least 1) until the caller's oldest request ages out (refused, and **not**
  recorded). Every call also sweeps every other caller's own stale entries first, not only the one
  being checked, so an abandoned caller's entry is actually cleaned up the next time *anyone* calls
  in — a lazy, per-caller-only sweep could never observe a key go away and stay gone. One
  module-level `limiter` is built once at import time from the setting. A new dependency,
  `enforce_rate_limit` in `backend/app/api/auth.py`, depends on feature 2b's `get_current_caller`
  (so a 401 always wins over a 429) and raises `HTTPException(429, detail="Too many requests",
  headers={"Retry-After": "<n>"})` on refusal — confirmed by hand, the same way feature 2b's own
  401-before-422 ordering was, that nested FastAPI dependencies preserve 401 → 429 → 422 ordering
  two levels deep. `POST /api/v1/chat`'s one dependency parameter changed from
  `Depends(get_current_caller)` to `Depends(enforce_rate_limit)`; `GET /healthz` and `GET /readyz`
  are untouched. A request refused for an invalid token (401) never counts toward anyone's limit;
  a request that passes both checks but later fails body validation (422) still counts, since the
  dependency itself is what records the request, before the body is ever parsed. A new autouse
  `conftest.py` fixture resets the shared limiter's state before every test, since the limiter
  lives for the whole pytest session exactly as production requires, and several existing tests
  already send chat requests as `cus_8812`. 13 new offline tests were added: 6 in a new
  `test_rate_limit.py` (the class alone, with a small `FakeClock` helper class — never a `lambda`,
  per CLAUDE.md's style rule — including the one test precise enough to actually distinguish "a
  refusal was recorded" from "it wasn't," using three different timestamps rather than one
  repeated instant) and 7 in `test_chat_route.py` (through the real route: the 21st request
  refused with the right `Retry-After`, a different caller unaffected, 401s never counting, 422s
  still counting, no leak of the token/secret/user id in the 429, and resuming after the window
  passes via a monkeypatched clock on the real shared `limiter`). The full suite grew from 90 to
  103 tests, all still passing offline. No shared store, daily budget, per-IP limit, new package,
  or Docker change was added. Feature 2c's own `/speckit-analyze` report caught two issues in its
  own `tasks.md` before any code was written: a real crash risk (deleting a dict key while
  iterating that same dict during the sweep) and a constitution-alignment risk (wording that read
  like a list comprehension, which CLAUDE.md's Simple And Readable rule asks to avoid — this
  project was already burned by exactly that mistake once, in feature 1d2) — both fixed in
  `tasks.md` before implementation.

* Feature 4a, Read name, role and language, is done. `TokenResult` (`backend/app/gateway/token.py`)
  gained two new fields, `user_name` (no default, as mandatory as `user_id`/`role`) and `language`
  (default `"en"`). `read_token()`'s one `jwt.decode(...)` call now also requires `name`; a missing,
  empty, or non-string `name` is refused the same `TokenRejected("token rejected")` way as a bad
  `sub` or `role`. The optional `language` claim defaults to `"en"` when absent, and is refused the
  same way when present but not exactly `"en"` or `"ar"` (wrong-but-text, non-string, or empty).
  `backend/app/api/auth.py` needed no logic change at all — `get_current_caller()` and
  `enforce_rate_limit()` already return the whole `TokenResult` object, so the two new fields
  reached every caller for free; only its header comment was updated. `AgentState`
  (`backend/app/agent/state.py`) gained three new fields, `user_name`, `role` and `language` (all
  plain defaults, `""`, `""`, `"en"`), placed right after `user_id`; nothing in the graph reads any
  of them yet. `backend/app/services/chat_service.py`'s `run_chat()` and
  `backend/app/api/chat.py`'s `post_chat` both now pass the token's `user_name`/`role`/`language`
  through to `AgentState`, never from the request body — `ChatRequest`'s existing `extra="forbid"`
  already rejected a body that tried to set any of them. A new test
  (`test_name_never_appears_in_logs_at_info_or_above`) proves the caller's name never reaches a log
  line captured at any level, closing a coverage gap this feature's own `/speckit-analyze` pass
  found before any code was written (along with two other gaps: a non-string and an empty-string
  `language` each needed their own dedicated rejection test, not just a wrong-but-text one). The
  full suite grew from 103 to 116 tests, all passing offline (`uv run pytest` from `backend/`),
  including `test_layer_rules.py`, untouched by this feature. The quickstart was walked by hand
  end to end, including the two `curl.exe` checks against the real running app, and every step
  behaved exactly as `specs/016-feature-read-name/quickstart.md` describes. No new package, no new
  setting, and no new layer were added; RS256 signing stays feature 4b's job.

## Next step
1. Start feature 4b (Sign tokens with RS256) with `/speckit-specify`.

## Open questions
* Compare to plan: should it run before the tool runs (stops a wrong call) or after (as the picture
  draws it)? See `nodes/10-compare-to-plan.md`. Decide before feature 10.
* Feature 3 (Check input) is deferred; the node is an empty pass through. The whiteboard still shows it as a working check. Mark it deferred on the board.
* Rotate the exposed key in the other repo (`agentic-chat-app`, committed `.mcp.json`).
