# Implementation Plan: Config and logging

**Branch**: `002-config-and-logging` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/002-config-and-logging/spec.md`

## Summary

Add one `Settings` class (`app/core/config.py`, using `pydantic-settings`) that reads configuration
from environment variables and a local `.env` file. For now it has one required field, `APP_ENV`
(`local`, `test` or `prod`); if it is missing, the app fails at startup and the error names `APP_ENV`.
Add one logging setup module (`app/core/logging.py`, using the standard library `logging` module) with
a startup log line, a per-request log line, and a single small helper that is the only place allowed
to write a log line — so the "never log message text, prompts or tool arguments" rule lives in one spot
instead of being repeated at every call site. Two new tests prove the two behaviors; each test sets
`APP_ENV` itself so the existing Feature 1a test keeps passing offline, unchanged.

## Technical Context

**Language/Version**: Python 3.12 (unchanged from Feature 1a)

**Primary Dependencies**: FastAPI, uvicorn (existing, from Feature 1a); `pydantic-settings` (new runtime
dependency, for the `Settings` class); the standard library `logging` module (no new dependency)

**Storage**: N/A — `Settings` holds values only for the life of the running process; nothing is
persisted

**Testing**: pytest + httpx (existing, from Feature 1a). No new test dependency: pytest's built-in
`caplog` fixture captures log records, and `monkeypatch` sets/removes environment variables inside a
test without touching the real process environment

**Target Platform**: Windows host, app served at `http://localhost:8000` (unchanged from Feature 1a)

**Project Type**: Single backend web-service project (`backend/`), no frontend

**Performance Goals**: N/A — reading a few environment variables and writing a log line has no
measurable performance target for this feature

**Constraints**: Tests must run offline with no real `.env` file needed; no secret value may appear in
any file tracked by git; no database, Docker, login, data model, JSON log formatting, request-id
header, or new route is introduced

**Scale/Scope**: Minimal — one settings class with one required field, one logging setup module with
one helper function, two new test files

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Principle 1 (Spec First)**: This plan implements only what `spec.md` asks for (FR-001 through
  FR-009). It adds nothing — no database, no new route — beyond what the spec and the user's planning
  instructions name. PASS.
- **Principle 7 (Private By Default)**: This feature exists specifically to satisfy this principle's
  logging clause ("At INFO level and above, logs never contain message text, prompts or tool
  arguments") and its secrets clause ("No secrets in code or git"). The single logging helper is the
  one place that rule is enforced, and `.env.example` ships with no real value, with `.env` already
  git-ignored. PASS.
- **Principle 8 (Simple And Readable)**: One small `Settings` class, one small logging module, one
  helper function — no extra layer or pattern. Every line that does something gets a comment with an
  example value, as in Feature 1a. PASS.
- **Principle 9 (Small Steps)**: This is one feature, building directly on Feature 1a, with its own
  tests; Feature 1a's existing test and route are left unchanged and still pass. PASS.

**Initial Constitution Check result**: PASS. No complexity to track.

**Post-design re-check** (after Phase 1): `research.md` and `quickstart.md` add no new dependency,
route, or data store beyond what the Technical Context and Constitution Check above already cover.
The logging design (one helper, narrow parameters, no text slot) directly implements Principle 7
rather than relying on later redaction. Result unchanged: PASS.

## Project Structure

### Documentation (this feature)

```text
specs/002-config-and-logging/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
└── quickstart.md        # Phase 1 output (/speckit-plan command)
```

No `data-model.md`: the one new concept, `Settings`, is a plain in-memory configuration object with a
single field, not a persisted entity — it is fully described in `research.md` and `quickstart.md`.
No `contracts/`: this feature adds no new route and no new external interface; `GET /healthz` from
Feature 1a is unchanged. `tasks.md` is produced later, by `/speckit-tasks`, not by this command.

### Source Code (repository root)

```text
backend/
├── pyproject.toml           # unchanged file, gains one new dependency: pydantic-settings
├── uv.lock                  # unchanged file, updated by `uv add`
├── .env.example             # new file: lists APP_ENV with no real value
├── app/
│   ├── __init__.py          # unchanged (Feature 1a)
│   ├── main.py               # changed: builds Settings() and calls setup_logging() at startup
│   ├── api/
│   │   ├── __init__.py       # unchanged (Feature 1a)
│   │   └── health.py          # unchanged (Feature 1a)
│   └── core/                  # new folder, per docs/nodes/01-project-base.md "1b: backend/app/core/"
│       ├── __init__.py         # new, empty
│       ├── config.py            # new: the Settings class
│       └── logging.py           # new: setup_logging() and the one no-leak logging helper
└── tests/
    ├── __init__.py            # unchanged (Feature 1a)
    ├── test_health.py          # unchanged (Feature 1a) — still passes offline
    ├── test_config.py           # new: proves the missing-APP_ENV failure names APP_ENV
    └── test_logging.py           # new: proves no-leak logging, using real startup + /healthz logs
```

**Structure Decision**: Single `backend/` project, same as Feature 1a — no frontend, no extra top-level
folder. The only new folder is `app/core/`, which `docs/nodes/01-project-base.md` already names as the
folder Slice 1b introduces. `Settings` and logging setup are added as two small, separate modules inside
it rather than one larger module, keeping each file single-purpose and easy to read.

## Complexity Tracking

*No violations — this section is intentionally empty.*
