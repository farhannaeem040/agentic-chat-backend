# Implementation Plan: JSON logs and request id

**Branch**: `003-json-logs-request-id` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/003-json-logs-request-id/spec.md`

## Summary

Change the app's one logging helper so every log line it writes is a single JSON object with
`time`, `level`, `message` and `request_id`, and extend the existing per-request middleware so
every response carries an `X-Request-ID` header — reused from the caller when it is a short,
plain id (FR-011), otherwise generated — with that same id placed in the request's log line. No
new package, route, model, database or Docker setup. Only `backend/app/core/logging.py` and
`backend/app/main.py` change; two small tests are added/extended.

## Technical Context

**Language/Version**: Python 3.12 (unchanged from features 1a/1b)

**Primary Dependencies**: FastAPI + uvicorn (existing); standard library `logging`, `json`, `uuid`
and `re` only — no new package, per the user's explicit instruction

**Storage**: N/A (no data is persisted; a request id lives only for the life of one request)

**Testing**: pytest + `fastapi.testclient.TestClient` + `caplog` (existing, no new dev dependency)

**Target Platform**: Windows, run locally at `http://localhost:8000` (unchanged)

**Project Type**: single backend web-service (`backend/`)

**Performance Goals**: N/A (no performance requirement stated; building one small dict and calling
`json.dumps` per log line is negligible next to handling one HTTP request)

**Constraints**: tests must stay offline and free (Principle 6); the no-leak rule (Principle 7)
must keep holding through this change; no database, Docker, login, models, new routes, or new
dependency (explicit user instruction, matches FR-010)

**Scale/Scope**: minimal — one changed file (`logging.py`), one changed file (`main.py`), one
changed test file, one new test file

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Principle 1 (Spec First)**: PASS. This plan follows `spec.md`, which cites
  `docs/nodes/01-project-base.md`'s Slice 1b2 (`BASE-3`, rest) and nothing beyond it.
- **Principle 6 (Free, Repeatable Tests)**: PASS. Both new/changed tests use `TestClient` and
  `caplog` in-process; no network, no new dependency, no cost.
- **Principle 7 (Private By Default)**: PASS, and central to this feature. Every log line still
  goes through the one existing logging helper; the JSON formatter only adds structure around the
  same facts (method, path, status code, now also request id) — it never adds message text, a
  prompt or a tool argument. FR-011's length/character check also keeps a caller from smuggling
  arbitrary text into the logs through the id itself.
- **Principle 8 (Simple And Readable)**: PASS. One small `Formatter` subclass, one `re` check, one
  `uuid.uuid4()` call; every line gets a comment with an example value, per instruction.
- **Principle 9 (Small Steps)**: PASS. This is feature 1b2, a single small step on top of 1b, with
  its own tests, and `docs/status.md`/`docs/roadmap.md` will be updated as part of its tasks.

**Result**: PASS. No violations; Complexity Tracking is not needed.

**Post-design re-check**: PASS, unchanged — Phase 1 design below introduces no new file, package
or route beyond what the Constitution Check above already covers.

## Project Structure

### Documentation (this feature)

```text
specs/003-json-logs-request-id/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

`data-model.md` and `/contracts/` are intentionally omitted: this feature adds no persisted entity
(a request id lives only for one request, per the spec's Assumptions) and no new route or external
interface — it only changes the shape of existing log lines and adds one response header to the
existing `/healthz` route.

### Source Code (repository root)

```text
backend/
├── app/
│   ├── core/
│   │   ├── config.py           # unchanged (feature 1b)
│   │   └── logging.py          # CHANGED: JSON formatter; log_request() gains a request_id param
│   ├── api/
│   │   └── health.py           # unchanged
│   └── main.py                 # CHANGED: middleware reads/validates/generates the request id,
│                                #          sets the response header, passes the id to log_request()
└── tests/
    ├── test_health.py          # unchanged (feature 1a)
    ├── test_config.py          # unchanged (feature 1b)
    ├── test_logging.py         # CHANGED: existing no-leak test kept; two tests added: a log
    │                            #          line is valid JSON with the four required fields, and
    │                            #          calling setup_logging() twice gives one line per event (FR-012)
    └── test_request_id.py      # NEW: one test covering FR-005/006/007/011 together — a supplied
                                 #      id is echoed and matches the log line, an omitted id still
                                 #      produces a matching header/log-line pair, and an oversized
                                 #      (100-character) id is replaced with a generated one
```

**Structure Decision**: Same single `backend/` project as features 1a/1b. No new folder is needed;
`app/core/` already exists from feature 1b and `logging.py` is simply extended in place.

## Complexity Tracking

*No violations — this section is intentionally empty.*
