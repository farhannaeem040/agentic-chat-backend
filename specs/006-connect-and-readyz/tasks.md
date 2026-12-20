---

description: "Task list template for feature implementation"
---

# Tasks: Connect and readyz

**Input**: Design documents from `/specs/006-connect-and-readyz/`

**Prerequisites**: plan.md, spec.md, research.md, contracts/readyz.md, quickstart.md

**Tests**: Requested explicitly (three new/changed tests; item 7 below).

**Scope**: The user gave an exact, ordered list of eleven items. Task numbers T001–T011 match that
order literally, rather than being grouped into Setup/Foundational/User-Story phases, following
the same precedent used for features 1b, 1b2, 1b3 and 1c1. `[US1]` marks work for "know whether the
app can actually reach the database" (spec User Story 1, P1); `[US2]` marks work for "fail fast on
missing database credentials" (User Story 2, P2); `[US3]` marks work for "database credentials
never leak" (User Story 3, P3). T002 (the five `Settings` fields) primarily delivers US2's
fail-fast-and-name-it behavior, so it carries that label even though the same fields also supply
US1's connection address. T007 (the test file) proves all three stories at once — per the
task-generation rule for an item used by multiple stories, it is labeled with the earliest (P1)
story it serves, US1. T001, T006, T009, T010 and T011 carry no single story label, the same as the
Setup/Polish-style tasks in 1b, 1b2, 1b3 and 1c1.

## Tasks

- [ ] T001 [P] From `backend/`, run `uv add sqlalchemy` then `uv add "psycopg[binary]"` (e.g. both
  land in `backend/pyproject.toml`'s `dependencies`).
  **Check**: from `backend/`, `uv run python -c "import sqlalchemy, psycopg; print('ok')"` prints
  `ok`.

- [ ] T002 [P] [US2] Change `backend/app/core/config.py`: add five fields to `Settings` —
  `postgres_db: str = Field(validation_alias="POSTGRES_DB")` (required, e.g. `"agentic_chat"`),
  `postgres_user: str = Field(validation_alias="POSTGRES_USER")` (required, e.g. `"agentic_chat"`),
  `postgres_password: SecretStr = Field(validation_alias="POSTGRES_PASSWORD")` (required, e.g.
  `SecretStr("change-me")` — never a plain `str`, so a stray `print(settings)` cannot show it),
  `postgres_host: str = Field(default="localhost", validation_alias="POSTGRES_HOST")` (optional,
  e.g. `"localhost"`), `postgres_port: int = Field(default=5432, validation_alias="POSTGRES_PORT")`
  (optional, e.g. `5432`). Import `SecretStr` from `pydantic`.
  **Check**: from `backend/`, `uv run python -c "from app.core.config import Settings; f =
  Settings.model_fields; print(f['postgres_password'].annotation.__name__, f['postgres_host'].default, f['postgres_port'].default)"`
  prints `SecretStr localhost 5432`.

- [ ] T003 [P] [US3] Change `backend/app/core/logging.py`: add
  `log_database_not_ready(error_class: str) -> None`, writing one fixed-message line through the
  existing `logger` at WARNING level, e.g. `logger.warning("database not ready: %s", error_class,
  extra={"request_id": ""})`. Its only parameter is an error class name (e.g. `"OperationalError"`)
  — no free-text parameter exists, so a caller has no slot to pass message text, a prompt, or a
  tool argument through it.
  **Check**: from `backend/`, `uv run python -c "from app.core.logging import
  log_database_not_ready; log_database_not_ready('OperationalError')"` prints one JSON log line
  containing `"database not ready: OperationalError"`.

- [ ] T004 [US1] Create `backend/app/db/__init__.py` (empty, marks `app/db` as a package),
  `backend/app/db/connection.py` (one function, e.g. `get_engine(settings: Settings) ->
  sqlalchemy.Engine`, building the address with
  `sqlalchemy.URL.create(drivername="postgresql+psycopg", username=settings.postgres_user,
  password=settings.postgres_password.get_secret_value(), host=settings.postgres_host,
  port=settings.postgres_port, database=settings.postgres_db)` — never by formatting a string —
  then `sqlalchemy.create_engine(url, connect_args={"connect_timeout": 2})`, which returns at once
  without opening a connection), and `backend/app/db/check.py` (one function,
  `database_is_up() -> bool`: builds `Settings()`, gets the engine from `connection.py`, opens a
  connection and runs `select 1` inside a `try`/`except Exception as error:` that calls
  `log_database_not_ready(type(error).__name__)` and returns `False`; returns `True` only if the
  query succeeds).
  **Check**: from `backend/`, with `backend/.env` already holding real `POSTGRES_DB`/
  `POSTGRES_USER`/`POSTGRES_PASSWORD` (filled in during feature 1c1), `uv run python -c "from
  app.db.check import database_is_up; print(database_is_up())"` prints `True` or `False` with no
  unhandled exception, whether or not Docker is currently running.

- [ ] T005 [US1] Create `backend/app/api/ready.py`: a route header comment (workflow, returns,
  sample input, sample output — e.g. input `GET /readyz`, output `{"status": "ok"}` or
  `{"status": "database unavailable"}`), an `APIRouter`, and one plain `def` route,
  `@router.get("/readyz")`, that calls `database_is_up()` and returns `{"status": "ok"}` (FastAPI's
  default 200) when it is `True`, or `JSONResponse({"status": "database unavailable"},
  status_code=503)` when it is `False`. Change `backend/app/main.py`: import `router as
  ready_router` from `app.api.ready` and add `app.include_router(ready_router)` next to the
  existing `app.include_router(health_router)`.
  **Check**: from `backend/`, `uv run python -c "from app.main import app; print(sorted(r.path for
  r in app.routes if r.path in ('/healthz', '/readyz')))"` prints `['/healthz', '/readyz']`.

- [ ] T006 Change `backend/tests/conftest.py`: before the existing `APP_ENV`/`LOG_DIR` lines, add
  `os.environ["POSTGRES_DB"] = "test_db"`, `os.environ["POSTGRES_USER"] = "test_user"`,
  `os.environ["POSTGRES_PASSWORD"] = "test-password-not-real"` and `os.environ["POSTGRES_PORT"] =
  "59999"` (a port nothing listens on), all set at module load time, the same way `APP_ENV` already
  is, so every test builds `Settings()` with these fake values rather than any real `backend/.env`.
  **Check**: from `backend/`, `uv run pytest --collect-only -q` completes with no collection
  errors.

- [ ] T007 [US1] Create `backend/tests/test_ready.py` with four tests: (1) using the `fastapi
  TestClient`, `GET /readyz` returns status code `503` and a body of exactly `{"status": "database
  unavailable"}` (the closed port `59999` from T006 makes this deterministic); (1b) the happy path, offline: with
  `monkeypatch` replacing `database_is_up` where `app/api/ready.py` uses it so that it returns `True`,
  `GET /readyz` returns status code `200` and exactly `{"status": "ok"}`; (2) the response
  body's raw text never contains `"test-password-not-real"` (the fake password from T006); (3)
  using pytest's `caplog`, after the same failed request, the captured log output never contains
  `"test-password-not-real"` either. Change `backend/tests/test_settings_extra.py` if needed so its
  temporary `.env` file also includes the three new required `POSTGRES_*` lines (it already does,
  from feature 1c1 — confirm it still passes with `postgres_db`/`postgres_user`/`postgres_password`
  now required fields). Separately, in this same file or a new one, add one test, parametrized over `POSTGRES_DB`,
  `POSTGRES_USER` and `POSTGRES_PASSWORD`, that builds `Settings(_env_file=...)` from a temporary
  `.env` file missing that one setting, with the matching real environment variable removed by
  `monkeypatch.delenv`, and asserts the error message names it.
  **Check**: from `backend/`, `uv run pytest tests/test_ready.py tests/test_settings_extra.py -v`
  shows every test passing.

- [ ] T008 [P] [US1] Change `backend/.env.example`: add a new line for `POSTGRES_HOST` with a
  comment (e.g. `# POSTGRES_HOST = optional; the app connects here, default "localhost".`) and
  update the existing `POSTGRES_PORT` comment to note the app itself now reads it too, not only
  Docker Compose's host-port mapping.
  **Check**: from `backend/`, `Select-String -Pattern "POSTGRES_HOST","POSTGRES_PORT"
  .env.example` shows both names with their comments.

- [ ] T009 Run the full automated test suite. **Check**: from `backend/`, `uv run pytest -v` shows
  every test passing (features 1a, 1b, 1b2, 1b3, 1c1, and this feature's new/changed tests).

- [ ] T010 Verify readiness by hand, following `specs/006-connect-and-readyz/quickstart.md`. From
  `backend/`: `docker compose up -d`; `uv run uvicorn app.main:app --reload` in another terminal;
  `curl http://localhost:8000/readyz` returns `200 {"status": "ok"}`; `docker compose stop`; the
  same `curl` now returns `503 {"status": "database unavailable"}` within about 2 seconds;
  `curl http://localhost:8000/healthz` still returns `200 {"status": "ok"}` throughout; `docker
  compose start`; the `readyz` `curl` returns `200 {"status": "ok"}` again, with no app restart.
  **Check**: every step above behaves as described.

- [ ] T011 Update `docs/status.md` (describe what 1c2 added) and mark the `1c2` row in
  `docs/roadmap.md` as `done`.
  **Check**: `git diff docs/status.md docs/roadmap.md` shows the intended text.

## Dependencies & Execution Order

- T001, T002 and T003 touch different files and depend on nothing in this feature — all three can
  run in parallel (`[P]`).
- T004 depends on T001 (needs `sqlalchemy`/`psycopg` installed), T002 (needs the five `Settings`
  fields) and T003 (`check.py` calls `log_database_not_ready`).
- T005 depends on T004 (the route calls `database_is_up()`).
- T006 depends on nothing structurally (it only sets environment variables) but logically follows
  T002, since it fakes the same setting names T002 introduces.
- T007 depends on T005 (the route under test) and T006 (the closed-port fixture the tests rely on).
- T008 depends on T002 (documents the same setting names).
- T009 depends on T001–T008 (it runs everything together).
- T010 depends on T005 (the route must exist) and feature 1c1's `docker-compose.yml`.
- T011 depends on T009 and T010 (the docs should describe what was actually verified working).

## Parallel Example

```text
# T001, T002 and T003 touch different files and have no dependency on each other:
Task: "uv add sqlalchemy and psycopg[binary] from backend/"
Task: "Add the five postgres_* fields to Settings in backend/app/core/config.py"
Task: "Add log_database_not_ready to backend/app/core/logging.py"
```

## Implementation Strategy

Do the tasks in order, T001 to T011, confirming each Check before starting the next — the same
approach used for features 1b, 1b2, 1b3 and 1c1. User Story 1 (know whether the app can actually
reach the database) is complete and independently checkable after T004, T005 and the first half of
T010; User Story 2 (fail fast on missing database credentials) is complete and independently
checkable after T002 and the missing-password test in T007; User Story 3 (database credentials
never leak) is complete and independently checkable after T003 and the log/body assertions in T007.
