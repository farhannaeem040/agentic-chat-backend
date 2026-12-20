# Implementation Plan: Migrations and first tables

**Branch**: `007-migrations-first-tables` | **Date**: 2026-12-20 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/007-migrations-first-tables/spec.md`

## Summary

Add Alembic to `backend/`, with its scripts under `backend/migrations/`, connecting the same way the app already does (via `Settings` and the existing `get_engine()`), so no password is ever written to a file. Define `Thread`, `Message` and `Run` as SQLAlchemy 2.0 mapped classes in one new file, `backend/app/db/models.py`, with Python-generated UUID ids and UTC timestamps, and `ondelete="CASCADE"` foreign keys from messages/runs to threads. Write one hand-reviewed migration that creates the three tables and cleanly drops them in reverse order. Add one offline test guarding `backend/.env.example` against drifting out of sync with `Settings`. No row-reading/writing code, no new routes, no app Dockerfile — this feature only adds table *structure*.

## Technical Context

**Language/Version**: Python 3.13 (matching the existing backend)

**Primary Dependencies**: SQLAlchemy 2.0 (already added, 1c2), `psycopg[binary]` (already added, 1c2), Alembic (new, added in this feature with `uv add alembic`)

**Storage**: PostgreSQL, via Docker Compose (already running, from 1c1); this feature adds schema (tables) only, no row access

**Testing**: pytest, fully offline — no Docker needed for the automated suite; a separate manual quickstart exercises the real database

**Target Platform**: Linux server in production, developed and tested on Windows via `uv run`

**Project Type**: Backend-only web service (FastAPI); this feature touches no API route

**Performance Goals**: N/A — a one-time, developer-run migration command, not a request-serving path

**Constraints**: The migration tool must build its database connection the same way the app does (via `Settings` + `get_engine()`), so the password never appears in `alembic.ini` or any other checked-in file

**Scale/Scope**: Three tables, one migration file, one models file — no indexes or performance tuning in scope

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **1. Spec First** — PASS. This plan follows `specs/007-migrations-first-tables/spec.md`, itself derived from `docs/nodes/01-project-base.md` (BASE-6).
- **2. The Model Proposes, Code Decides** — N/A. No model/LLM involvement in this feature.
- **3. Denied Stops, Writes Run Once** — N/A. No approval flow or write-permission logic is touched; this feature adds no row-writing code at all.
- **4. Tool Results Are Data** — N/A. No tool-calling code is touched.
- **5. State Lives In Our Tables** — Directly advanced: this feature creates the first of "our PostgreSQL tables" the constitution requires state to live in.
- **6. Free, Repeatable Tests** — PASS. All three new automated tests run offline, no database, no model provider involved.
- **7. Private By Default** — PASS. FR-005 and research.md §2 keep the password out of `alembic.ini`; the migration tool reuses `get_engine()`, which already never logs or raises with the raw password.
- **8. Simple And Readable** — PASS. One models file, one hand-written migration, comments on every line that does something, as required by this feature's own instructions.
- **9. Small Steps** — PASS. One feature, building directly on 1c1/1c2, with its own tests; `docs/status.md` will be updated at the end (in tasks.md, not this plan).

**Result**: PASS, no violations. Complexity Tracking table left empty.

## Project Structure

### Documentation (this feature)

```text
specs/007-migrations-first-tables/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md         # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit-tasks — not created by this command)
```

No `contracts/` directory for this feature: unlike 1c2 (which added `GET /readyz`, a real external interface), this feature adds no API route and no other interface a user or another system calls — it is purely internal schema and tooling. Per the plan workflow's own guidance, `contracts/` is skipped when a feature is purely internal.

### Source Code (repository root)

```text
backend/
├── alembic.ini                          # new: Alembic config, sqlalchemy.url left empty
├── migrations/                          # new: Alembic's own folder (uv run alembic init migrations)
│   ├── env.py                           # changed: builds its connection from Settings + get_engine()
│   ├── script.py.mako                   # unchanged, Alembic's default template
│   └── versions/
│       └── 0001_create_threads_messages_runs.py   # new: the one hand-reviewed migration
├── app/
│   ├── core/
│   │   └── config.py                    # unchanged — Settings already has every value this feature needs
│   ├── db/
│   │   ├── __init__.py                  # unchanged
│   │   ├── connection.py                # unchanged — get_engine() is reused as-is, not modified
│   │   ├── check.py                     # unchanged
│   │   └── models.py                    # new: Base, Thread, Message, Run
│   └── api/                             # unchanged — no new route in this feature
└── tests/
    ├── conftest.py                      # unchanged — already sets fake POSTGRES_* values
    ├── test_models.py                   # new: Base.metadata defines exactly the three tables/columns
    ├── test_migration.py                # new: the migration file creates the same three table names
    └── test_settings_sync.py            # new: every Settings validation_alias appears in .env.example
```

**Structure Decision**: Everything new lives inside `backend/`, next to the existing single-project FastAPI layout from 1a–1c2 (Option 1 single-project style, adapted to this project's existing `backend/app/` tree — no separate frontend, no additional top-level project). `migrations/` sits beside `app/`, as a sibling the originating node document and `CLAUDE.md`'s technology list both name explicitly, with its own `env.py` wired to the app's existing `Settings`/`get_engine()` rather than a new, parallel connection mechanism.

## Phase 0 — Research

See [research.md](research.md). All nine decisions are settled (no `NEEDS CLARIFICATION` remained after the clarified spec); the most load-bearing are: reusing `get_engine()` from `migrations/env.py` so the password is never written to a file (§2), Python-side UUID/UTC defaults so ids and timestamps need no live database to test (§4), `ondelete="CASCADE"` foreign keys enforcing FR-015 at the database level (§5), a hand-written (not raw-autogenerated) first migration (§6), and relying on Alembic's own version tracking for the idempotent-upgrade guarantee rather than writing custom logic (§7).

## Phase 1 — Design

- [data-model.md](data-model.md): the three entities (`Thread`, `Message`, `Run`), their columns, nullability, defaults and relationships, all traced back to FR-006 through FR-011 and FR-015.
- No `contracts/`: see Project Structure above for why.
- [quickstart.md](quickstart.md): the automated-test command plus a five-step manual Docker walkthrough (upgrade, list tables, upgrade again, downgrade, upgrade again), matching SC-001 through SC-003.

## Constitution Check (post-design)

Re-evaluated against the completed `data-model.md` and `quickstart.md`: no new violations. The design keeps all database code inside `app/db/` (Principle 8's folder rule, echoed in `CLAUDE.md`), adds no row-level or route code (Principles 2–4 stay N/A), and the settings-sync test and `ondelete="CASCADE"` constraint are both enforced by code/the database, never left as a manual convention (Principle 2's "code decides" spirit, applied narrowly to schema correctness). **Result**: PASS, no violations, Complexity Tracking remains empty.

## Complexity Tracking

> No entries — Constitution Check has no violations to justify.
