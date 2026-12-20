# Implementation Plan: Connect and readyz

**Branch**: `006-connect-and-readyz` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/006-connect-and-readyz/spec.md`

## Summary

Add two new required settings (`postgres_db`, `postgres_user`) and one `SecretStr` required setting
(`postgres_password`) to `Settings`, plus two optional settings with defaults
(`postgres_host="localhost"`, `postgres_port=5432`) — all read from `backend/.env`, same as
`APP_ENV` today. Add a new `backend/app/db/` folder holding `connection.py` (builds the
`postgresql+psycopg` address with SQLAlchemy's `URL.create`, and a SQLAlchemy engine that does not
connect when it is created) and `check.py` (one function, `database_is_up()`, that runs `select 1`
and returns `True`/`False`, logging only the exception's class name on failure). Add
`backend/app/api/ready.py` with one route, `GET /readyz`, that calls `database_is_up()` and returns
200 `{"status": "ok"}` or 503 `{"status": "database unavailable"}`; register it in `main.py`.
`GET /healthz` is untouched and keeps responding regardless of the database. Two new packages
(`sqlalchemy`, `psycopg[binary]`) are added with `uv add`. Tests point `POSTGRES_PORT` at a closed
port (`59999`), so everything runs offline with no Docker needed.

## Technical Context

**Language/Version**: Python 3.12 (unchanged)

**Primary Dependencies**: FastAPI + uvicorn + pydantic-settings (existing, unchanged); SQLAlchemy
2.0 (new, plain synchronous style) and `psycopg[binary]` (new, the `postgresql+psycopg` driver) —
added with `uv add`, per the user's explicit instruction

**Storage**: PostgreSQL, the same container started by `backend/docker-compose.yml` (feature 1c1);
this feature only runs `select 1` against it to prove it is reachable — no table is created or read
(that is feature 1c3)

**Testing**: pytest + httpx (existing, no new dev dependency). All three new tests run offline:
`POSTGRES_PORT` is pointed at `59999` (nothing listens there) in `conftest.py`, so `GET /readyz`
reliably exercises its "unreachable" path without Docker; a missing `POSTGRES_PASSWORD` is tested
the same way `test_settings_extra.py` already tests `APP_ENV`. The manual Docker-based round trip
(`ok` → stop → `503` → start → `ok`) is a `quickstart.md` step, not an automated test.

**Target Platform**: Windows host; the app keeps running locally via `uv run` (unchanged), the
database runs in Docker (feature 1c1, unchanged); the app connecting to a database inside a
container is a later slice (1c4)

**Project Type**: single backend web-service (`backend/`), unchanged

**Performance Goals**: `GET /readyz` MUST resolve (either outcome) within about 2 seconds even when
the database is completely unreachable (FR-006/SC-002) — enforced by a `connect_timeout` of 2 on
the database connection, not by a timer around the route itself

**Constraints**: the database password MUST NOT appear in any log line or any response body
(FR-009) — `postgres_password` is typed `SecretStr` and `check.py` logs, through one narrow helper in `logging.py`, only the caught exception's
class name, never its message; creating the SQLAlchemy engine MUST NOT open a connection, so the
app always starts even when the database is down (FR-008); no Alembic, tables, app `Dockerfile`,
login, models or routes beyond `/readyz` (explicit user instruction, matches the spec's Assumptions)

**Scale/Scope**: minimal — five new settings fields, one new three-file folder (`backend/app/db/`),
one new route, one changed file (`main.py`, one include), one changed test fixture file
(`conftest.py`), three new/changed tests

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Principle 1 (Spec First)**: PASS. This plan follows `spec.md`, which cites
  `docs/nodes/01-project-base.md`'s Slice 1c, step 1c2 (`BASE-2`), and nothing beyond it.
- **Principle 5 (State Lives In Our Tables)**: N/A, and not violated. `database_is_up()` runs a
  throwaway `select 1`; it reads no table, writes nothing, and this feature creates none. No
  conversation/plan/approval state exists or is touched here.
- **Principle 6 (Free, Repeatable Tests)**: PASS. All three new/changed tests run offline — the
  closed port (`59999`) stands in for "database unreachable" with no Docker and no network
  dependency, matching how `test_settings_extra.py` already tests missing settings.
- **Principle 7 (Private By Default)**: PASS. This is the principle the feature exists to protect
  for the database: `postgres_password` is `SecretStr`; `check.py` logs the exception's class name
  only, never its text or arguments; the readyz response body is a fixed literal
  (`{"status": "ok"}` / `{"status": "database unavailable"}`) that can never embed a credential.
- **Principle 8 (Simple And Readable)**: PASS. Plain synchronous SQLAlchemy, a comment on every
  line that does something, and a route header comment on `ready.py` (workflow, returns, sample
  input, sample output), matching the project's existing convention.
- **Principle 9 (Small Steps)**: PASS. This is feature 1c2, the second of four small steps in Slice
  1c, with its own tests; `docs/status.md`/`docs/roadmap.md` updates are tasks, not this plan.

**Result**: PASS. No violations; Complexity Tracking is not needed.

**Post-design re-check**: PASS, unchanged — Phase 1 design below introduces no file beyond what the
Constitution Check above already covers, and still no Alembic, table, app container, login, model
or route beyond `/readyz`.

## Project Structure

### Documentation (this feature)

```text
specs/006-connect-and-readyz/
├── plan.md               # This file (/speckit-plan command output)
├── research.md           # Phase 0 output (/speckit-plan command)
├── contracts/
│   └── readyz.md         # Phase 1 output (/speckit-plan command) — GET /readyz contract
├── quickstart.md         # Phase 1 output (/speckit-plan command)
└── tasks.md              # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

`data-model.md` is intentionally omitted, for the same reason as features 1b/1b2/1b3: this feature
adds no persisted domain entity the app reads or writes (no table exists until feature 1c3). The
one entity named in `spec.md`'s Key Entities section — "Database connection settings" — is
application configuration, not domain data; it is fully described there and in `research.md`
below. Unlike 1c1, this feature **does** add a new external interface (`GET /readyz`), so
`contracts/` is included this time.

### Source Code (repository root)

```text
backend/
├── app/
│   ├── core/
│   │   ├── config.py             # CHANGED: Settings gains postgres_db, postgres_user (required),
│   │                              #          postgres_password (required, SecretStr),
│   │                              #          postgres_host (default "localhost"),
│   │                              #          postgres_port (default 5432)
│   │   └── logging.py            # CHANGED: gains log_database_not_ready(error_class), the one
│   │                              #          helper check.py uses; fixed message, no free text slot
│   ├── db/                       # NEW folder — all database-talking code lives here (FR-010)
│   │   ├── __init__.py           # NEW: empty, marks app/db as a package
│   │   ├── connection.py         # NEW: builds the address with SQLAlchemy URL.create and creates
│   │   │                         #      the (non-connecting) engine, connect_timeout=2
│   │   └── check.py              # NEW: database_is_up() -> bool; the readyz route's only call
│   └── api/
│       └── ready.py              # NEW: GET /readyz, calls database_is_up(), 200 ok / 503 unavailable
├── app/main.py                   # CHANGED: includes the new readyz router, alongside health_router
└── tests/
    ├── conftest.py                # CHANGED: sets fake POSTGRES_DB/USER/PASSWORD and
    │                               #          POSTGRES_PORT=59999 (closed port) before any import
    ├── test_settings_extra.py     # CHANGED if needed: still builds Settings() with the new
    │                               #          required fields present
    └── test_ready.py              # NEW: GET /readyz -> 503 against the closed port, body and log
                                    #      output never contain the fake password; missing
                                    #      POSTGRES_PASSWORD stops Settings and names it
```

**Structure Decision**: Same single `backend/` project as features 1a-1c1. `backend/app/db/`
appears for the first time here, exactly where `docs/nodes/01-project-base.md` places it for slice
1c (`1c: backend/app/db/, backend/migrations/, docker-compose.yml, Dockerfile`). The route stays
thin (`ready.py` only calls `database_is_up()`), keeping the database-talking code in one place per
FR-010.

## Complexity Tracking

*No violations — this section is intentionally empty.*
