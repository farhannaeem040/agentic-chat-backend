---

description: "Task list template for feature implementation"
---

# Tasks: Postgres in Docker

**Input**: Design documents from `/specs/005-postgres-docker/`

**Prerequisites**: plan.md, spec.md, research.md, quickstart.md

**Tests**: Requested explicitly (one test; item 4 below).

**Scope**: The user gave an exact, ordered list of eight items. Task numbers T001–T008 match that
order literally, rather than being grouped into Setup/Foundational/User-Story phases, following
the same precedent used for features 1b, 1b2 and 1b3. `[US1]` marks work for "start a database for
local development" (spec User Story 1, P1); `[US2]` marks work for "refuse to start with a missing
password" (User Story 2, P2); `[US3]` marks work for "the app keeps starting while the database
settings are present" (User Story 3, P3). `backend/docker-compose.yml` (T003) serves both US1 and
US2 at once — per the task-generation rule for an item used by multiple stories, it is labeled with
the earliest (P1) story it serves. T005 (test run), T006 (manual verification) and T007/T008
(docs) carry no single story label, the same as the Setup/Polish-style tasks in 1b, 1b2 and 1b3.

## Tasks

- [X] T001 [P] [US3] Change `backend/app/core/config.py`: add `extra="ignore"` to the existing
  `model_config = SettingsConfigDict(env_file=".env")` call, making it
  `SettingsConfigDict(env_file=".env", extra="ignore")` (e.g. an unknown key like
  `POSTGRES_DB=agentic_chat` in `.env` no longer raises).
  **Check**: from `backend/`, `uv run python -c "from app.core.config import Settings; print(Settings.model_config['extra'])"` prints `ignore`.

- [X] T002 [P] [US1] Change `backend/.env.example`: add three lines with no real values, each with
  a comment, e.g.:
  ```
  # POSTGRES_DB=agentic_chat
  POSTGRES_DB=
  # POSTGRES_USER=agentic_chat
  POSTGRES_USER=
  # POSTGRES_PASSWORD=change-me (required — docker compose up refuses to start without it)
  POSTGRES_PASSWORD=
  ```
  **Check**: from `backend/`, `Select-String POSTGRES .env.example` shows all three names.

- [X] T003 [P] [US1] Create `backend/docker-compose.yml` with one service, `db`: `image:
  postgres:16` (e.g. pinned, not `latest`); `volumes: - pgdata:/var/lib/postgresql/data` (named
  volume, so data survives a restart) with a top-level `volumes: pgdata:` declaration; `environment:`
  with `POSTGRES_DB: ${POSTGRES_DB}`, `POSTGRES_USER: ${POSTGRES_USER}` and `POSTGRES_PASSWORD:
  ${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD in backend/.env}` (e.g. Compose refuses to start and
  prints that message if the variable is unset or empty); `ports: - "127.0.0.1:5432:5432"` (local
  machine only, e.g. unreachable from another machine on the network); `healthcheck:` with `test:
  ["CMD-SHELL", "pg_isready -U $POSTGRES_USER -d $POSTGRES_DB"]`, `interval: 5s`, `timeout: 5s`,
  `retries: 10`. A comment on every line that does something, with an example value.
  **Check**: from `backend/`, with a filled-in `.env` (see T006), `docker compose config` prints
  the resolved service with no error.

- [X] T004 [US3] Create `backend/tests/test_settings_extra.py` with the one test from the plan:
  using `tmp_path`, write a temporary `.env` file containing `APP_ENV=local` plus the three
  `POSTGRES_*` lines (e.g. `POSTGRES_DB=agentic_chat`, `POSTGRES_USER=agentic_chat`,
  `POSTGRES_PASSWORD=change-me`), build `Settings(_env_file=<that path>)`, and assert
  `settings.app_env == "local"` (no error raised).
  **Check**: from `backend/`, `uv run pytest tests/test_settings_extra.py -v` shows the test
  passing.

- [X] T005 Run the full automated test suite. **Check**: from `backend/`, `uv run pytest -v` shows
  every test passing (features 1a, 1b, 1b2, 1b3, and this feature's `test_settings_extra.py`).

- [X] T006 Verify the database by hand. From `backend/`:
  1. `Copy-Item .env.example .env`, then fill in `POSTGRES_DB`, `POSTGRES_USER` and
     `POSTGRES_PASSWORD` with real local values (alongside the existing `APP_ENV`).
  2. `docker compose config` — prints the resolved config with no error.
  3. Temporarily blank `POSTGRES_PASSWORD` in `.env`, then `docker compose up -d` — Compose refuses
     with a message naming `POSTGRES_PASSWORD`, and `docker compose ps` shows no running `db`.
  4. Restore the real password in `.env`.
  5. `docker compose up -d`, then `docker compose ps` until `db` shows `healthy`.
  6. `docker compose exec db psql -U <user> -d <db> -c "select 1"` (using your own
     `POSTGRES_USER`/`POSTGRES_DB` values) returns a row with `1`.
  7. `docker compose down` — the container stops.
  8. `docker compose up -d` again, then repeat step 6 — the same answer comes back, and
     `docker volume ls` still lists the `pgdata` volume (data survived the down/up cycle).
  **Check**: every step above behaves as described.

- [X] T007 Update `specs/005-postgres-docker/quickstart.md` with one extra note: the
  `POSTGRES_DB`/`POSTGRES_USER`/`POSTGRES_PASSWORD` values are only read when the `pgdata` volume
  is first created, so changing the password later needs `docker compose down -v` (which deletes
  the data) before the new value takes effect.
  **Check**: `git diff specs/005-postgres-docker/quickstart.md` shows the new note.

- [X] T008 Update `docs/status.md` (describe what 1c1 added) and mark the `1c1` row in
  `docs/roadmap.md` as `done`.
  **Check**: `git diff docs/status.md docs/roadmap.md` shows the intended text.

## Dependencies & Execution Order

- T001, T002 and T003 touch different files and depend on nothing in this feature — all three can
  run in parallel (`[P]`).
- T004 depends on T001 (needs `extra="ignore"` in place for the temporary `.env` file's
  `POSTGRES_*` lines not to raise).
- T005 depends on T001–T004 (it runs everything together).
- T006 depends on T002 (needs `.env.example` to copy) and T003 (needs `docker-compose.yml` to
  exist).
- T007 depends on T006 (the note documents behavior just verified by hand).
- T008 depends on T005 and T006 (the docs should describe what was actually verified working).

## Parallel Example

```text
# T001, T002 and T003 touch different files and have no dependency on each other:
Task: "Add extra=\"ignore\" to Settings in backend/app/core/config.py"
Task: "Add the three POSTGRES_* lines to backend/.env.example"
Task: "Create backend/docker-compose.yml with the db service"
```

## Implementation Strategy

Do the tasks in order, T001 to T008, confirming each Check before starting the next — the same
approach used for features 1b, 1b2 and 1b3. User Story 1 (start a database for local development)
is complete and independently checkable after T002, T003 and the first half of T006 (steps 1, 2,
5, 6); User Story 2 (refuse to start with a missing password) is complete and independently
checkable after T003 and step 3 of T006; User Story 3 (the app keeps starting while the database
settings are present) is complete and independently checkable after T001 and T004.
