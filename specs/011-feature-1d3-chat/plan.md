# Implementation Plan: Chat route

**Branch**: `011-feature-1d3-chat` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/011-feature-1d3-chat/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add the project's first reachable endpoint, `POST /api/v1/chat`, on top of the state (1d1) and
eleven-node graph (1d2) built in earlier features. The route validates the request body with a
Pydantic model (message required, 1–4000 characters, no extra fields), then calls exactly one
function, `run_chat()`, in a new `backend/app/services/chat_service.py`. That function builds an
`AgentState` with the fixed placeholder user id `"anonymous"`, runs the graph (built once at module
import, not per request), and returns the fixed placeholder answer. Separately, this feature adds
the project's first and only intentional free-text log line: a debug-level line, in
`backend/app/core/logging.py`, that carries the full message text but only when the project's
`APP_ENV` setting is `"local"` or `"test"` — never in `"prod"`, regardless of what log level happens
to be active. This satisfies the clarification recorded in spec.md (2026-12-21): the no-leak rule
(constitution Principle 7) is scoped to INFO and above, so a lower-level, environment-gated debug
line does not violate it.

## Technical Context

**Language/Version**: Python 3.13 (matches `backend/pyproject.toml`, carried over from earlier features)

**Primary Dependencies**: FastAPI (routing, Pydantic validation), LangGraph (the existing compiled
graph from 1d1/1d2), pydantic-settings (reading `APP_ENV` via the existing `Settings` class) — all
already present; no new dependency (FR-013)

**Storage**: N/A — this feature does not read or write the database (FR-012)

**Testing**: pytest + FastAPI's `TestClient`, offline, matching every earlier feature's test style
(`backend/tests/`)

**Target Platform**: Linux server (the project's Docker image) and the developer's own machine via
`uv run uvicorn`, unchanged from earlier features

**Project Type**: web-service (backend only, per `CLAUDE.md`; no frontend)

**Performance Goals**: N/A — no performance target is called for by the spec; the graph is built
once at startup specifically so the route itself stays cheap per request (FR-008)

**Constraints**: The route holds no logic beyond calling `run_chat()` (FR-006); `app/api/` may import
only `app/services/`, never `app/agent/` directly, matching the project's layer rule in `CLAUDE.md`
("api calls services, which calls agent")

**Scale/Scope**: One route, one request/response pair, one service function, one debug-log helper —
nothing else (FR-012)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Result |
|---|---|---|
| 1. Spec First | This plan is driven only by `spec.md`'s FRs; no invented requirement | PASS |
| 2. The Model Proposes, Code Decides | No model call in this feature at all; the fixed placeholder user id is plain code, and the comment on it (FR-009) states it will come only from the verified login token once feature 2 exists | PASS |
| 3. Denied Stops, Writes Run Once | N/A — no permission check, no write, in this feature's scope | PASS (N/A) |
| 4. Tool Results Are Data | N/A — no tool call in this feature | PASS (N/A) |
| 5. State Lives In Our Tables | `AgentState` stays in-memory per request, same as 1d1/1d2; no checkpointer added; no database touched | PASS |
| 6. Free, Repeatable Tests | All six test groups (FR-level + the clarified logging behavior) run offline with `TestClient`, no model, no network | PASS |
| 7. Private By Default | The one new log line is gated so it never appears in production and never appears at INFO or above anywhere — exactly the scope this principle itself draws; the gate (`APP_ENV`, checked inside the one helper function) is the only place in the project allowed a free-text parameter, and that is called out in its own comment | PASS |
| 8. Simple And Readable | Pydantic's own `min_length`/`max_length`/`extra="forbid"` are used instead of hand-written checks; the route is a single `def` with no branching; the prod-check lives inside one small function, not duplicated at call sites; every design choice below picks the plainer of two options (see research.md) | PASS |
| 9. Small Steps | This is one feature, 1d3, with its own tests; nothing from a later feature (login, card masking, tools) is pulled forward | PASS |

No violations. No entry needed in Complexity Tracking.

**Post-Phase-1 re-check**: After writing research.md, data-model.md, contracts/chat-api.md, and
quickstart.md, the table above was re-read against the finished design. Nothing in the design
(the two Pydantic models, the one service function, the module-level graph, the environment-gated
debug helper) introduces a new principle risk beyond what the table already covers. No change.

## Project Structure

### Documentation (this feature)

```text
specs/011-feature-1d3-chat/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   └── chat-api.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── api/
│   │   ├── health.py          # existing, unchanged
│   │   ├── ready.py            # existing, unchanged
│   │   └── chat.py             # NEW: ChatRequest, ChatResponse, POST /api/v1/chat
│   ├── services/                # NEW folder
│   │   ├── __init__.py          # NEW: empty, matches every other folder's __init__.py
│   │   └── chat_service.py      # NEW: run_chat(message) -> str
│   ├── core/
│   │   ├── config.py            # existing, unchanged (already has app_env)
│   │   └── logging.py           # EDIT: setup_logging(app_env=...), log_message_for_debug()
│   ├── agent/
│   │   ├── state.py             # existing, unchanged
│   │   └── graph.py             # existing, unchanged
│   └── main.py                  # EDIT: include_router(chat_router); setup_logging(..., settings.app_env)
└── tests/
    ├── test_chat_route.py        # NEW: FR-001..FR-011 request/response behavior
    └── test_logging.py           # EDIT: add the three debug-log-gate cases; existing cases untouched
```

**Structure Decision**: Single backend project (no frontend, per `CLAUDE.md`). This feature adds one
new top-level folder, `backend/app/services/`, exactly as the project's own layer rule names it
("api calls services, which calls agent"), and otherwise only adds or edits files inside folders
earlier features already created (`app/api/`, `app/core/`, `backend/tests/`). No new top-level
folder beyond `services/` is needed.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

*No violations — table omitted.*
