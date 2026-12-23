# Implementation Plan: Protect the chat route

**Branch**: `014-protect-chat-route` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/014-protect-chat-route/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add one FastAPI dependency, `get_current_caller`, in a new file `backend/app/api/auth.py`. It
reads the `Authorization` header, requires the exact form `Bearer <token>`, calls feature 2a's
`read_token` from `app.gateway.token`, and returns its `TokenResult` on success. Any failure —
missing header, wrong scheme, empty token, or a token `read_token` itself rejects — raises
`HTTPException(401, detail="Unauthorized", headers={"WWW-Authenticate": "Bearer"})`. Because this
is a FastAPI dependency (not a body parameter), it is resolved, and can fail, before the request
body is ever parsed — confirmed by hand (research.md Decision 1) — which is exactly how FR-003 is
satisfied with no extra mechanism. `POST /api/v1/chat` gains one new parameter,
`caller: TokenResult = Depends(get_current_caller)`, and passes `caller.user_id` into
`run_chat`, whose signature changes to `run_chat(message: str, user_id: str) -> str` — the fixed
`"anonymous"` placeholder is deleted. The role is read by `get_current_caller` (it is part of
`TokenResult`) but nothing in this feature uses it. One new layer-rule edge is added:
`api` may now import `gateway`. `GET /healthz` and `GET /readyz` are untouched. Every existing chat
route test gains a valid token, built by one shared helper now in `conftest.py`.

## Technical Context

**Language/Version**: Python 3.12 (`backend/pyproject.toml`'s `requires-python = ">=3.12"`), same
as every existing feature in this project.

**Primary Dependencies**: `fastapi` (already a dependency — `Depends()`, `Header()`,
`HTTPException`, all already used elsewhere in this project, e.g. `app/api/ready.py`'s pattern of
raising on failure), feature 2a's `app.gateway.token` (`read_token`, `TokenRejected`,
`TokenResult`). No new third-party package (spec FR-010).

**Storage**: N/A — this feature reads no row from, and writes no row to, PostgreSQL.

**Testing**: `pytest`, run with `uv run pytest` from `backend/`, fully offline. Every token used in
a test is built by one shared helper in `conftest.py`, signed with the same fake `JWT_SECRET`
feature 2a already sets there.

**Target Platform**: Same backend server process as every other feature (Windows dev machine or
Linux CI, FastAPI app under `uv`). No new runtime surface — one new dependency function, wired
into one existing route.

**Performance Goals**: N/A. Verifying one JWT per chat request is negligible next to the rest of
the request; this feature sets no performance target of its own.

**Constraints**: Must refuse an invalid/missing token before the request body is parsed at all
(spec FR-003 — confirmed achievable with a plain `Depends()` dependency, research.md Decision 1);
must never leak the token, the secret, or the specific failure reason in the 401 response (spec
FR-004); must leave `GET /healthz` and `GET /readyz` reachable with no token (spec FR-008); must
add no new package, no rate limiting, no daily budget, no use of the token's role, and no Docker
change (spec FR-010); `uv run pytest` must keep passing, including every existing chat-route test
once each is given a valid token.

**Scale/Scope**: One new file (`backend/app/api/auth.py`), two small edits
(`backend/app/api/chat.py`, `backend/app/services/chat_service.py`), one new test file, one
existing test file updated throughout, one `conftest.py` addition, one layer-rule table edge, two
documentation edits (`CLAUDE.md`'s Folders and Layers lines).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|-----------|--------|-------|
| 1 | Spec First | PASS | Traces to `spec.md` FR-001…FR-010 and `docs/nodes/02-gateway.md`'s GW-2 and GW-5. The spec's own Assumptions flag the exact file/function split and the new layer-rule edge as planning-phase decisions; this plan confirms both. |
| 2 | Model Proposes, Code Decides | PASS | `get_current_caller` and `read_token` are plain code, not a model call; the user id reaching `run_chat` comes only from a verified token, never the request body (FR-005) — and, for the first time, this is proved by a real request (spec User Story 3 / SC-004, closing the open item from feature 2a's `/speckit-analyze` report). |
| 3 | Denied Stops, Writes Run Once | N/A | No approval, write, or idempotency concern — this feature only verifies a caller's identity before an existing read-only (still-placeholder) chat reply. |
| 4 | Tool Results Are Data | N/A | No tool call is involved. |
| 5 | State Lives In Our Tables | N/A | No persisted state is added or changed. |
| 6 | Free, Repeatable Tests | PASS | Every test builds its own signed token with the existing fake `JWT_SECRET` (`conftest.py`); no model provider, no database, no network call. |
| 7 | Private By Default | PASS | The 401 response is the one fixed body/header pair, never the token, the secret, or which check failed (FR-004); confirmed empirically (research.md Decision 1). |
| 8 | Simple And Readable | PASS | One small dependency function with a plain `if`/`raise` chain; no clever one-liner, comprehension, or metaprogramming. The auth check is a FastAPI dependency, the idiomatic and simplest way to gate a route before its body runs — not a hand-rolled middleware with path-exclusion logic (research.md Decision 1's rejected alternative). |
| 9 | Small Steps | PASS | One bounded slice (feature 2b of `docs/roadmap.md`); `docs/status.md` is updated at the end. |

No violations to justify — **Complexity Tracking** section is omitted.

**Post-Phase-1 re-check**: After Phase 0 (research.md) and Phase 1 (data-model.md, contracts/,
quickstart.md) were written, the table above still holds unchanged. Decision 1 (a `Depends()`
dependency, not middleware) was confirmed by hand to satisfy FR-003 exactly, so no gate failure
was found, and no alternative approach needed to be adopted.

## Project Structure

### Documentation (this feature)

```text
specs/014-protect-chat-route/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   └── chat-endpoint.md
├── quickstart.md        # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

Unlike `013-read-token` (which added no route), this feature changes the chat endpoint's own
request/response contract, so one `contracts/chat-endpoint.md` is included.

### Source Code (repository root)

```text
backend/
├── app/
│   ├── api/
│   │   ├── auth.py                # NEW: get_current_caller — the one FastAPI dependency
│   │   ├── chat.py                # EDITED: Depends(get_current_caller); passes caller.user_id to run_chat
│   │   ├── health.py              # UNCHANGED — no token required (FR-008)
│   │   └── ready.py                # UNCHANGED — no token required (FR-008)
│   ├── gateway/                    # UNCHANGED — read_token, TokenRejected, TokenResult, from feature 2a
│   ├── services/
│   │   └── chat_service.py        # EDITED: run_chat(message, user_id) — "anonymous" placeholder removed
│   └── core/                       # UNCHANGED
└── tests/
    ├── conftest.py                 # EDITED: adds the one shared build_valid_token() helper
    ├── test_api_auth.py            # NEW: every case of get_current_caller, in isolation
    ├── test_chat_route.py          # EDITED: every existing call gains a valid token; new 401/422/user-id tests
    ├── test_layer_rules.py         # EDITED: "gateway" added to api's entry in ALLOWED_TARGETS
    ├── test_health.py              # UNCHANGED
    └── test_ready.py                # UNCHANGED

CLAUDE.md                            # EDITED: Layers line — "api calls services and gateway"
```

**Structure Decision**: Single existing backend project; no new folder. `get_current_caller` lives
in `backend/app/api/auth.py` — the routing layer, not `gateway/` — per the spec's own Assumptions:
`gateway/` only ever handles a token string and knows nothing about HTTP, headers, or responses;
reading a header and shaping a 401 is routing-layer work (research.md Decision 2). One new test
file, `test_api_auth.py`, isolates the dependency's own behavior from the full route; the full
route's behavior (including the 422/401 ordering and the user-id pass-through) stays proven in
`test_chat_route.py`, alongside the tests feature 1d3 already wrote there.

## Complexity Tracking

> No Constitution Check violations — this section is not needed.
