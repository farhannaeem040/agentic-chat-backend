# Implementation Plan: Read a token

**Branch**: `013-read-token` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/013-read-token/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add one new, self-contained capability, `read_token(token: str) -> TokenResult`, in a new
`backend/app/gateway/` layer. It decodes an HS256-signed JWT using the new required `JWT_SECRET`
setting, requires the token to carry a not-expired `exp`, a non-empty string `sub`, and a
non-empty string `role`, and returns a small `TokenResult(user_id, role)` only when every check
passes. Every other case — no token, an empty token, an expired token, a token signed with the
wrong secret or a different algorithm, a malformed string, or a token missing/misshaping `sub` or
`role` — raises one dedicated error, `TokenRejected`, carrying the fixed message `"token rejected"`
and never the token or the secret. `PyJWT` is the one new dependency. No route, middleware, or
chat-service change is included — this capability is built but not yet wired to anything.

## Technical Context

**Language/Version**: Python 3.12 (`backend/pyproject.toml`'s `requires-python = ">=3.12"`), same
as every existing feature in this project.

**Primary Dependencies**: `PyJWT` (new — signs/verifies the JWT; see research.md Decision 1),
`pydantic-settings` (already a dependency — holds the new `JWT_SECRET` setting the same way every
other setting is held).

**Storage**: N/A — this feature reads no row from, and writes no row to, PostgreSQL. It reads only
one configuration value (`JWT_SECRET`) and the token string it is given.

**Testing**: `pytest`, run with `uv run pytest` from `backend/`, fully offline. Every test token is
built and signed in the test file itself with a fake `JWT_SECRET` set in `conftest.py`; no network
call, no database, no real secret.

**Target Platform**: Same backend server process as every other feature (Windows dev machine or
Linux CI, FastAPI app under `uv`). This feature adds no new runtime surface — `read_token` is a
plain function nothing outside this feature calls yet.

**Project Type**: Single backend project (existing structure under `backend/app/` and
`backend/tests/`) — no frontend, no new project.

**Performance Goals**: N/A. Decoding one small JWT is negligible next to the rest of the suite;
this feature sets no performance target of its own.

**Constraints**: Must not require a database connection or a model call (spec SC-004); must add no
package beyond `PyJWT` (spec, user instruction); must not add or change any route, middleware, HTTP
response, rate limiting, or the chat service's placeholder user id (spec FR-008); must never write
the token text or the configured secret to an error message, a log, or `.env` output (standing
project rule, spec FR-007); `backend/.env.example` and the developer's own `backend/.env` must keep
the same keys (CLAUDE.md's settings rule); `uv run pytest` must keep passing.

**Scale/Scope**: One new function, one new error class, one new result type, one new setting, one
new test file with roughly a dozen small cases. No change to any file outside what is listed in
Project Structure below, other than the two documentation edits (CLAUDE.md, `.env.example`/`.env`).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|-----------|--------|-------|
| 1 | Spec First | PASS | Traces to `spec.md` FR-001…FR-009 and `docs/nodes/02-gateway.md`'s GW-1 and the refusal part of GW-2. The spec's Assumptions already flag the new `gateway/` layer as a planning-phase decision; this plan confirms it (research.md Decision 2). |
| 2 | Model Proposes, Code Decides | PASS | `read_token` is plain code, not a model call; the user id and role come only from a verified, signed token, never from the request body or the model (FR-002). |
| 3 | Denied Stops, Writes Run Once | N/A | No approval, write, or idempotency concern — this feature reads and verifies a token, nothing else. |
| 4 | Tool Results Are Data | N/A | No tool call is involved. |
| 5 | State Lives In Our Tables | N/A | No persisted state is added or changed; nothing is read from or written to PostgreSQL. |
| 6 | Free, Repeatable Tests | PASS | Every test builds its own signed token with a fake `JWT_SECRET` (`conftest.py`); no model provider, no database, no network call (FR-009). |
| 7 | Private By Default | PASS | `TokenRejected`'s message is the one fixed string `"token rejected"` — never the token, never the secret, never logged (FR-007). `JWT_SECRET` is a `SecretStr`, like `postgres_password` before it. |
| 8 | Simple And Readable | PASS | One small function, one dataclass, one error class, one file. A plain `if` chain checks `sub`/`role` presence and type rather than a clever one-liner; no comprehension, lambda, walrus operator, or metaprogramming (research.md Decision 5). |
| 9 | Small Steps | PASS | One bounded slice (feature 2a of `docs/roadmap.md`); `docs/status.md` is updated at the end, per the constitution and this project's established pattern. |

No violations to justify — **Complexity Tracking** section is omitted.

**Post-Phase-1 re-check**: After Phase 0 (research.md) and Phase 1 (data-model.md, quickstart.md)
were written, the table above still holds unchanged. Decision 2's new `gateway/` layer (import
rule: `gateway` → `core` only, nothing else allowed to import `gateway` yet) keeps Principle 8
satisfied — the layer-rule test's existing table-driven shape absorbs the new layer with one more
entry, no new kind of check. No new gate failure was found.

## Project Structure

### Documentation (this feature)

```text
specs/013-read-token/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

No `contracts/` folder: this feature exposes no route, CLI, or other external interface — it is
one internal function nothing outside this feature calls yet (spec FR-008).

### Source Code (repository root)

```text
backend/
├── pyproject.toml              # EDITED: uv add pyjwt (dependencies list only)
├── .env.example                 # EDITED: new JWT_SECRET line, key names only, no real value
├── .env                          # EDITED on the developer's own machine: same new key, a real value
├── app/
│   ├── core/
│   │   └── config.py             # EDITED: Settings gains jwt_secret: SecretStr
│   ├── gateway/                  # NEW layer
│   │   ├── __init__.py           # NEW: empty, marks the package
│   │   └── token.py              # NEW: TokenRejected, TokenResult, read_token()
│   ├── api/                      # UNCHANGED
│   ├── services/                 # UNCHANGED
│   ├── agent/                    # UNCHANGED
│   ├── db/                       # UNCHANGED
│   └── main.py                   # UNCHANGED
└── tests/
    ├── conftest.py                # EDITED: sets a fake JWT_SECRET alongside the existing fakes
    ├── test_gateway_token.py      # NEW: every valid/rejection case from the spec
    ├── test_layer_rules.py        # EDITED: "gateway" added to ALLOWED_TARGETS (-> ["core"])
    └── test_settings_sync.py      # UNCHANGED: already compares Settings fields to .env.example
                                     #   generically, so it covers JWT_SECRET with no edit needed
                                     #   (confirmed in research.md Decision 6)

CLAUDE.md                          # EDITED: "gateway/" added to the Folders line
```

**Structure Decision**: Single existing backend project; one new folder, `backend/app/gateway/`,
holding exactly the two files this feature needs. `TokenRejected`, `TokenResult`, and `read_token`
all live in the one file, `token.py`, since they are small, used only together, and splitting them
would add file count without adding clarity (Principle 8). The layer-rule test and CLAUDE.md are
both edited in place to register the new layer, not worked around.

## Complexity Tracking

> No Constitution Check violations — this section is not needed.
