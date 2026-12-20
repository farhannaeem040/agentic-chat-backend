# Implementation Plan: Run a web app

**Branch**: `001-run-a-web-app` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-run-a-web-app/spec.md`

## Summary

Build the smallest runnable slice of the backend: one FastAPI app, started with uvicorn, exposing
one route `GET /healthz` that returns `{"status": "ok"}`, proven by one automated test. Packages
are managed with `uv` (per [0006-use-uv.md](../../docs/decisions/0006-use-uv.md)): `backend/`
becomes a `uv` project with `pyproject.toml` and `uv.lock`, no `requirements.txt`, no direct
`pip`. No configuration, logging, database, Docker, graph or extra routes — those arrive in later
slices (1b–1e).

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: FastAPI (web framework), uvicorn (ASGI server that runs it)

**Storage**: N/A — no database in this slice

**Testing**: pytest, with httpx (required by FastAPI's `TestClient` to call the app in-process)

**Target Platform**: Developer's own machine (Windows host for this project), reachable at
`http://localhost:8000`

**Project Type**: Web service (backend only, no frontend)

**Performance Goals**: N/A — this slice only proves the app starts and answers one route; no load
target is set this early

**Constraints**: No configuration files, no logging setup, no database, no Docker, no graph code,
no routes other than `/healthz`

**Scale/Scope**: One route, one test, one developer running it locally

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Principle 1 — Spec First**: This plan follows an approved spec
  ([spec.md](./spec.md)) that itself points at `docs/nodes/01-project-base.md`, Slice 1a. No
  requirement here is invented: route, reply body, and the uv-based package choice all come from
  the spec, the node doc or decision [0006](../../docs/decisions/0006-use-uv.md). PASS.
- **Principle 8 — Simple And Readable**: The structure is the smallest FastAPI app possible — one
  app module, one route module, one test module. Every line that does something gets a comment
  with an example value, and the route carries the required header comment (workflow, return
  value, sample input, sample output), matching CLAUDE.md's "Code style: simple first" rules.
  PASS.
- **Principle 9 — Small Steps**: This plan covers only Slice 1a of Feature 1, the single smallest
  step on the roadmap. It adds no code toward Slices 1b–1e (config, logging, database, graph).
  `docs/status.md` is updated once this slice is implemented and its tests pass. PASS.

No other principle applies yet: there is no model call, no write, no tool, no stored state and no
log output in this slice, so Principles 2–7 have nothing to check against here.

**Result**: PASS, no violations, no complexity to track.

**Post-design re-check**: Phase 1 design (`contracts/healthz.md`, `quickstart.md`) added no new
files, dependencies or folders beyond what this section already evaluated. The result is
unchanged: PASS.

## Project Structure

### Documentation (this feature)

```text
specs/001-run-a-web-app/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   └── healthz.md       # GET /healthz contract
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

There is no `data-model.md`: this slice has no data to model (see spec's Key Entities section —
none).

### Source Code (repository root)

```text
backend/
├── pyproject.toml        # uv project file: lists fastapi, uvicorn, and dev deps pytest, httpx
├── uv.lock                # uv's lock file, committed so every machine installs the same versions
├── app/
│   ├── __init__.py        # empty, makes app/ a Python package
│   ├── main.py             # creates the FastAPI app, includes the health router
│   └── api/
│       ├── __init__.py    # empty, makes app/api/ a Python package
│       └── health.py      # the one route: GET /healthz
└── tests/
    ├── __init__.py        # empty, makes tests/ a Python package
    └── test_health.py     # the one test: calls GET /healthz, checks status and body
```

**Structure Decision**: Single `backend/` project (no `frontend/`, this project has none, per
CLAUDE.md). This matches `docs/nodes/01-project-base.md`'s own folder list for Slice 1a:
`backend/app/main.py`, `backend/app/api/`. The `tests/` folder sits alongside `app/` inside
`backend/`, which is where the plan-owner's quickstart commands (run from `backend/`) expect it.
No `services/`, `agent/`, `tools/`, `policy/`, `safety/`, `llm/`, `db/` or `core/` folders are
created yet — they appear only when a later feature's node first needs them, per CLAUDE.md's
folder rules.

## Complexity Tracking

*No violations — this section is intentionally empty.*
