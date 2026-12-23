# Implementation Plan: Rate limit

**Branch**: `015-rate-limit` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/015-rate-limit/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add one new setting, `RATE_LIMIT_PER_MINUTE` (default 20, minimum 1, not a secret), and one new
class, `RateLimiter`, in `backend/app/gateway/rate_limit.py`. It keeps, per verified user id, the
monotonic timestamps of that user's requests still inside the trailing 60-second window, behind a
lock (routes may run on more than one thread); its one method, `check(user_id) -> int | None`,
either records the request and returns `None` (allowed), or returns the whole number of seconds
(rounded up, at least 1) until the user's oldest counted request ages out (refused, and **not**
recorded). The clock is a constructor argument, defaulting to `time.monotonic`, so tests can
substitute a controllable one. One module-level instance, `limiter`, is built once at import time
from the setting. One new dependency, `enforce_rate_limit`, is added to `backend/app/api/auth.py`
— the same file feature 2b's `get_current_caller` already lives in — that itself depends on
`get_current_caller` (so it only ever runs for an already-verified caller) and raises
`HTTPException(429, detail="Too many requests", headers={"Retry-After": "<n>"})` on refusal. The
chat route's one dependency parameter changes from `Depends(get_current_caller)` to
`Depends(enforce_rate_limit)`, which both guarantees the 401-then-429-then-422 ordering (confirmed
by hand; see research.md Decision 1) and passes the same `TokenResult` through unchanged. No route
other than the chat route is touched; `/healthz` and `/readyz` are untouched.

## Technical Context

**Language/Version**: Python 3.12 (`backend/pyproject.toml`'s `requires-python = ">=3.12"`), same
as every existing feature in this project.

**Primary Dependencies**: Python's own standard library only — `threading.Lock` (thread safety),
`time.monotonic` (the default clock; monotonic, so it is never affected by the system clock being
adjusted), `math.ceil` (rounds a wait time up to a whole second). No new third-party package (spec
FR-011).

**Storage**: N/A — the count lives only in one process's own memory (spec's Key Entities; no
database table is added or changed).

**Testing**: `pytest`, run with `uv run pytest` from `backend/`, fully offline. Unit tests build
their own standalone `RateLimiter` instances with a small fake clock function (a plain closure
returning a mutable counter's value), never real waiting. Route-level tests monkeypatch the one
shared module-level `limiter`'s clock attribute the same way, and use one new autouse fixture
(`conftest.py`) to reset its recorded requests before every test (research.md Decision 4).

**Target Platform**: Same backend server process as every other feature (Windows dev machine or
Linux CI, FastAPI app under `uv`). No new runtime surface — one new class and one new dependency,
wired into the one existing route that already has dependencies.

**Performance Goals**: N/A. One dictionary lookup, a short list comprehension over at most
`RATE_LIMIT_PER_MINUTE` timestamps, and one lock acquisition per request — negligible next to the
rest of the request.

**Constraints**: Must check the limit only after the token is verified and before the body is
validated (spec FR-007 — confirmed achievable the same way feature 2b's own ordering was, by
nesting one `Depends()` inside another; research.md Decision 1); must never leak the token, the
secret, or the user id in a 429 (spec FR-004); a refusal must not itself be recorded (spec FR-003);
`/healthz`/`/readyz` must stay untouched (spec FR-009); no new package, no shared store, no daily
budget, no per-IP limit, no Docker change (spec FR-011); `uv run pytest` must keep passing,
including every existing test that sends a chat request as the project's own example customer
(research.md Decision 4).

**Scale/Scope**: One new setting, one new class (~30 lines), one new dependency function (~10
lines), one small chat-route edit, one new test file, one `conftest.py` addition (the autouse reset
fixture), two documentation edits (`.env.example`/`.env`). No change to the layer-rule table itself
— `gateway`'s own allowed imports (`core` only) are unchanged, and `api`'s (`services`, `core`,
`gateway`) already cover this feature's one new `api → gateway` import of `rate_limit.py`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|-----------|--------|-------|
| 1 | Spec First | PASS | Traces to `spec.md` FR-001…FR-011 and `docs/nodes/02-gateway.md`'s GW-3. The spec's own Assumptions already flag the class/lock/clock/file-location choices as planning-phase decisions; this plan confirms them. |
| 2 | Model Proposes, Code Decides | PASS | The limit is plain code (a dictionary and a lock), not a model call; it is keyed only by the verified user id from feature 2b's `get_current_caller`, never anything read from the request body. |
| 3 | Denied Stops, Writes Run Once | N/A | No approval, write, or idempotency concern — this feature only paces how often an already-verified caller may reach a still-placeholder chat reply. |
| 4 | Tool Results Are Data | N/A | No tool call is involved. |
| 5 | State Lives In Our Tables | N/A | The count is deliberately **not** in a table (spec Key Entities, Edge Cases) — it is explicitly per-process, in-memory, and reset on restart; this is the one documented exception the spec itself calls out, not an oversight. |
| 6 | Free, Repeatable Tests | PASS | Every test uses a fake, controllable clock — no real waiting, no model provider, no database, no network call (spec SC-008). |
| 7 | Private By Default | PASS | The 429's body is the one fixed string `"Too many requests"`; the user id and token never appear in it (spec FR-004), confirmed by hand alongside the ordering check (research.md Decision 1). |
| 8 | Simple And Readable | PASS | One small class with a plain `for`/`if` loop to prune old timestamps — no comprehension-heavy filtering, no clever one-liner for the wait-time math (`math.ceil`, one explicit `max(..., 1)` floor). The rate-limit dependency lives beside `get_current_caller` in the same file rather than a new one, since both are small, single-purpose, pre-body-validation gates (research.md Decision 2). |
| 9 | Small Steps | PASS | One bounded slice (feature 2c of `docs/roadmap.md`), closing slice 2 (Gateway); `docs/status.md` is updated at the end. |

No violations to justify — **Complexity Tracking** section is omitted.

**Post-Phase-1 re-check**: After Phase 0 (research.md) and Phase 1 (data-model.md, contracts/,
quickstart.md) were written, the table above still holds unchanged. Decision 1's nested-dependency
ordering (401 → 429 → 422) was confirmed by hand with a throwaway app, the same way feature 2b's
own 401-before-422 ordering was confirmed; no new gate failure was found.

## Project Structure

### Documentation (this feature)

```text
specs/015-rate-limit/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md         # Phase 1 output (/speckit-plan command)
├── contracts/            # Phase 1 output (/speckit-plan command)
│   └── chat-endpoint-429.md
├── quickstart.md         # Phase 1 output (/speckit-plan command)
└── tasks.md              # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

Unlike `013-read-token` (no route touched) and like `014-protect-chat-route`, this feature changes
the chat endpoint's own contract, so one small `contracts/chat-endpoint-429.md` is included,
documenting only what this feature adds on top of `014-protect-chat-route`'s own contract (not
duplicating its whole table).

### Source Code (repository root)

```text
backend/
├── pyproject.toml                  # UNCHANGED — no new package
├── .env.example                     # EDITED: new RATE_LIMIT_PER_MINUTE=20 line
├── .env                              # EDITED on the developer's own machine: same new key
├── app/
│   ├── core/
│   │   └── config.py                 # EDITED: Settings gains rate_limit_per_minute: int
│   ├── gateway/
│   │   ├── token.py                   # UNCHANGED — feature 2a, untouched
│   │   └── rate_limit.py              # NEW: RateLimiter class + the one module-level `limiter`
│   ├── api/
│   │   ├── auth.py                    # EDITED: gains enforce_rate_limit, beside get_current_caller
│   │   ├── chat.py                    # EDITED: Depends(get_current_caller) -> Depends(enforce_rate_limit)
│   │   ├── health.py                  # UNCHANGED — no rate limit (spec FR-009)
│   │   └── ready.py                    # UNCHANGED — no rate limit (spec FR-009)
│   └── services/                      # UNCHANGED
└── tests/
    ├── conftest.py                    # EDITED: adds the one autouse limiter-reset fixture
    ├── test_rate_limit.py             # NEW: the RateLimiter class's own behavior, in isolation
    ├── test_chat_route.py             # EDITED: new 429-related tests through the real route
    ├── test_api_auth.py                # UNCHANGED — tests get_current_caller only, still correct
    └── test_layer_rules.py             # UNCHANGED — gateway's own allowed imports stay ["core"];
                                          #   api's allowed imports already include "gateway"

CLAUDE.md                              # UNCHANGED — no new layer, no new layer-rule edge
```

**Structure Decision**: Single existing backend project; no new folder. `RateLimiter` and the one
shared `limiter` instance live in `backend/app/gateway/rate_limit.py`, a second file in the
existing `gateway/` layer (alongside `token.py`), since both are small, framework-agnostic pieces
of logic `gateway/` already exists to hold, and `rate_limit.py` needs nothing `token.py` doesn't
already have permission to use (`core` only, for the one setting). `enforce_rate_limit` lives
beside `get_current_caller` in the existing `backend/app/api/auth.py` rather than a new file, since
both are small, single-purpose FastAPI dependencies that gate a route before its body is ever
validated — splitting them into two files would add file count without adding clarity (Principle
8). No change to any layer-rule table entry: `gateway` already may import `core`, and `api` already
may import `gateway` (added in `014-protect-chat-route`).

## Complexity Tracking

> No Constitution Check violations — this section is not needed.
