# Implementation Plan: Postgres in Docker

**Branch**: `005-postgres-docker` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/005-postgres-docker/spec.md`

## Summary

Add `backend/docker-compose.yml` with a single `db` service (`postgres:16`), a named volume
(`pgdata`) so data survives a restart, a `pg_isready` healthcheck, and the port published on
`127.0.0.1:5432` only. The three database values (`POSTGRES_DB`, `POSTGRES_USER`,
`POSTGRES_PASSWORD`) come only from `backend/.env`, which Compose reads automatically;
`POSTGRES_PASSWORD` uses Compose's required-variable syntax (`${POSTGRES_PASSWORD:?...}`) so
Compose refuses to start with a clear message when it is missing or empty. `backend/.env.example`
gains the three names with no real values. `Settings` gains `extra="ignore"` so the same three
lines in `backend/.env` never stop the app from starting — the app does not read them yet. One new
test proves that. The app itself is not containerized and keeps running via `uv run`.

## Technical Context

**Language/Version**: Python 3.12 (unchanged); Docker Compose file format (unchanged — no new
language, just one new YAML file)

**Primary Dependencies**: FastAPI + uvicorn + pydantic-settings (existing, unchanged); Docker
Compose and the official `postgres:16` image (new, but no new Python package — per the user's
explicit instruction)

**Storage**: PostgreSQL 16, running in a Docker container, data held in a named Docker volume
(`pgdata`); the application does not yet connect to it — that is feature 1c2

**Testing**: pytest (existing, no new dev dependency) for the one new `Settings`-tolerance test;
the database-side checks (starts, stays healthy, keeps data, refuses on missing password, accepts
a connection) are manual steps in `quickstart.md`, run with `docker compose`, since there is no
application code yet to exercise them through

**Target Platform**: Windows host, Docker Desktop; the database container runs under Docker, the
app keeps running locally via `uv run` (unchanged)

**Project Type**: single backend web-service (`backend/`), unchanged

**Performance Goals**: N/A — a single local-development database, not a production deployment

**Constraints**: Compose MUST refuse to start with no database running when `POSTGRES_PASSWORD`
is missing/empty (FR-007); the three database values MUST come only from `backend/.env`, never
the shell (FR-006); the port MUST be reachable only from the developer's own machine (FR-004); the
app MUST NOT be started inside this container setup (FR-005); no SQL library, Alembic, tables,
`/readyz` route, app `Dockerfile`, login, models or new routes (explicit user instruction, matches
the spec's Assumptions)

**Scale/Scope**: minimal — one new file (`docker-compose.yml`), one changed file (`.env.example`),
one changed file (`config.py`, a single `extra="ignore"` addition), one new test file

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Principle 1 (Spec First)**: PASS. This plan follows `spec.md`, which cites
  `docs/nodes/01-project-base.md`'s Slice 1c, step 1c1 (`BASE-6`), and nothing beyond it.
- **Principle 5 (State Lives In Our Tables)**: N/A, and not violated. This feature starts the
  database engine itself; it creates no table and the app does not connect to it yet. No
  conversation/plan/approval state exists or is touched here.
- **Principle 6 (Free, Repeatable Tests)**: PASS. The one new automated test (`Settings` loading
  with the extra lines present) uses a temporary `.env` file and runs offline, no network, no
  Docker required to run `uv run pytest`. The Docker-side checks in `quickstart.md` are manual,
  local-only steps against a container the developer starts themselves — no cost, no CI dependency
  introduced by this plan.
- **Principle 7 (Private By Default)**: PASS. `POSTGRES_PASSWORD` stays in the git-ignored
  `backend/.env` only; `.env.example` lists the name with no real value; nothing is echoed to logs
  by this feature.
- **Principle 8 (Simple And Readable)**: PASS. `docker-compose.yml` gets a comment on every line
  that does something, with an example value, matching the project's existing convention; the
  `config.py` change is a single keyword argument.
- **Principle 9 (Small Steps)**: PASS. This is feature 1c1, the first of four small steps in
  Slice 1c, with its own test; `docs/status.md`/`docs/roadmap.md` updates are tasks, not this plan.

**Result**: PASS. No violations; Complexity Tracking is not needed.

**Post-design re-check**: PASS, unchanged — Phase 1 design below introduces no file beyond what
the Constitution Check above already covers, and still no SQL library, Alembic, table, route,
login, model or app container.

## Project Structure

### Documentation (this feature)

```text
specs/005-postgres-docker/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

`data-model.md` and `/contracts/` are intentionally omitted, for the same reason as features
1b/1b2/1b3: this feature adds no persisted domain entity the app reads or writes, and no new
external interface (route, CLI command, etc.). The one entity named in `spec.md`'s Key Entities
section — "Database settings" (`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`) — is Docker
Compose configuration, not application data; it is fully described there and in `research.md`
below, so a separate `data-model.md` would only duplicate it.

### Source Code (repository root)

```text
backend/
├── docker-compose.yml            # NEW: one service, "db" — postgres:16, named volume pgdata,
│                                  #      healthcheck, port 127.0.0.1:5432:5432, env from .env
├── .env.example                  # CHANGED: adds POSTGRES_DB=, POSTGRES_USER=, POSTGRES_PASSWORD=
│                                  #          (no real values) with a comment
├── app/
│   └── core/
│       └── config.py             # CHANGED: SettingsConfigDict gains extra="ignore"
└── tests/
    └── test_settings_extra.py    # NEW: one test — Settings(_env_file=...) loads app_env without
                                   #      error when the same file also holds the three POSTGRES_*
                                   #      lines
```

**Structure Decision**: Same single `backend/` project as features 1a/1b/1b2/1b3.
`docker-compose.yml` lives at `backend/` (next to `.env`, so Compose finds it automatically) rather
than at the repository root, matching the spec's own file path and keeping the database config
alongside the app it will eventually serve. No new `app/` subfolder is needed — `backend/app/db/`
only arrives in a later step (1c2+), per `docs/nodes/01-project-base.md`.

## Complexity Tracking

*No violations — this section is intentionally empty.*
