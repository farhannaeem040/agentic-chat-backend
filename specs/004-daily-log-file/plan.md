# Implementation Plan: Daily log file

**Branch**: `004-daily-log-file` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/004-daily-log-file/spec.md`

## Summary

Add one small `logging.Handler` subclass, `DailyFileHandler`, that writes the same JSON line the
console already gets (feature 1b2) into a file named `app-YYYY-MM-DD.log` under a configurable
folder (`LOG_DIR`, default `"logs"`), rolling over to a new file the moment the UTC date changes.
A file problem is swallowed inside the handler itself so it can never stop the console handler or
the request that triggered the log line. `Settings` gains one optional field, `log_dir`; `.gitignore`
gains the log folder; two files change, two things change in tests, one new test file is added.

## Technical Context

**Language/Version**: Python 3.12 (unchanged from features 1a/1b/1b2)

**Primary Dependencies**: FastAPI + uvicorn + pydantic-settings (existing); standard library
`logging`, `json`, `datetime`, `pathlib`/`os` only — no new package, per the user's explicit
instruction

**Storage**: Local filesystem only — one append-only log file per UTC day under `LOG_DIR`; still
no database

**Testing**: pytest + `fastapi.testclient.TestClient` + `caplog` + the built-in `tmp_path` fixture
(existing, no new dev dependency)

**Target Platform**: Windows, run locally at `http://localhost:8000` (unchanged)

**Project Type**: single backend web-service (`backend/`)

**Performance Goals**: N/A (one small file write per log line, no different in kind from the
existing console write)

**Constraints**: tests must stay offline and free (Principle 6); the no-leak rule (Principle 7)
must hold for the file exactly as it already holds for the console; a file problem must never
raise out of the logger or stop the app (FR-007); no database, Docker, login, models, new routes,
or new dependency (explicit user instruction, matches FR-011)

**Scale/Scope**: minimal — two changed app files (`config.py`, `logging.py`), one changed file
(`main.py`), one changed `.gitignore`, one changed `conftest.py`, one new test file

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Principle 1 (Spec First)**: PASS. This plan follows `spec.md`, which cites
  `docs/nodes/01-project-base.md`'s Slice 1b3 (`BASE-9`) and nothing beyond it.
- **Principle 5 (State Lives In Our Tables)**: N/A, and not violated. A daily log file is
  operational output for people to read, not conversation/plan/approval state — that state still
  has no home outside our own tables, which still don't exist yet (that is feature 1c).
- **Principle 6 (Free, Repeatable Tests)**: PASS. All new/changed tests use `tmp_path`, `caplog`
  and `TestClient` in-process; no network, no new dependency, no cost.
- **Principle 7 (Private By Default)**: PASS, and central to this feature. `DailyFileHandler`
  writes through the same `JsonFormatter` the console handler uses — it adds no new place where
  message text, a prompt or a tool argument could reach a log line; it only adds a second
  destination for the exact same already-safe line.
- **Principle 8 (Simple And Readable)**: PASS. One small `Handler` subclass with a handful of
  lines in `emit()`; every line gets a comment with an example value, per instruction.
- **Principle 9 (Small Steps)**: PASS. This is feature 1b3, a single small step on top of 1b2,
  with its own tests, and `docs/status.md`/`docs/roadmap.md` will be updated as part of its tasks.

**Result**: PASS. No violations; Complexity Tracking is not needed.

**Post-design re-check**: PASS, unchanged — Phase 1 design below introduces no new file beyond
what the Constitution Check above already covers, and no new route, package or database.

## Project Structure

### Documentation (this feature)

```text
specs/004-daily-log-file/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

`data-model.md` and `/contracts/` are intentionally omitted, for the same reason as features 1b
and 1b2: a daily log file is a filesystem artifact the app only ever appends to, never reads back
or exposes through any route — it is not a persisted domain entity and there is no new external
interface.

### Source Code (repository root)

```text
.gitignore                        # CHANGED: adds logs/ and backend/logs/

backend/
├── .env.example                  # CHANGED: adds a commented-out LOG_DIR line
├── app/
│   ├── core/
│   │   ├── config.py             # CHANGED: Settings gains log_dir (optional, default "logs")
│   │   └── logging.py            # CHANGED: adds DailyFileHandler; setup_logging(log_dir) takes
│   │                              #          log_dir as a plain argument and attaches the handler
│   ├── api/
│   │   └── health.py             # unchanged
│   └── main.py                   # CHANGED: setup_logging(settings.log_dir) — passes the setting through
└── tests/
    ├── conftest.py                # CHANGED: LOG_DIR set to a fresh tempfile.mkdtemp() path before
    │                               #          any test imports the app, so tests never touch the real
    │                               #          logs/ folder
    ├── test_health.py             # unchanged (feature 1a)
    ├── test_config.py             # unchanged (feature 1b)
    ├── test_logging.py            # unchanged (feature 1b2)
    ├── test_request_id.py         # unchanged (feature 1b2)
    └── test_log_file.py           # NEW: three tests — file name/content plus the day-boundary
                                    #      rollover; the no-leak rule holding for the file; an
                                    #      unwritable LOG_DIR still letting the app start and log
                                    #      to the console
```

**Structure Decision**: Same single `backend/` project as features 1a/1b/1b2. No new folder is
needed inside `app/`; `app/core/` already exists and both `config.py` and `logging.py` are simply
extended in place. The `logs/` folder itself is created at runtime, not checked in.

## Complexity Tracking

*No violations — this section is intentionally empty.*
