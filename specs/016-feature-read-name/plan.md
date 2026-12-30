# Implementation Plan: Read name, role and language

**Branch**: `016-feature-read-name` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/016-feature-read-name/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Extend feature 2a's one existing token-reading capability (`backend/app/gateway/token.py`) so a
verified token also yields the caller's name and language, not only the user id and role it
returns today. `name` joins `exp`, `sub` and `role` as a claim PyJWT's own `options={"require":
[...]}` demands (one `jwt.decode` call, one `except jwt.InvalidTokenError` clause, exactly as
today — FR-001, FR-003); a present-but-empty or non-string `name` is still rejected by one new
stage-style check, in the same pattern `sub`/`role` already use (FR-003). `language` is read with
`payload.get("language", "en")` — deliberately **not** added to PyJWT's `require` list, since it is
optional — and then checked against the fixed set `{"en", "ar"}`; anything else (absent is fine,
present-but-wrong is not) raises the same single `TokenRejected("token rejected")` every other bad
token raises (FR-004, FR-005). `TokenResult` gains `user_name: str` and `language: str`, alongside
the existing `user_id` and `role`. Nothing in `backend/app/api/auth.py` needs a logic change: both
`get_current_caller` and `enforce_rate_limit` already return the whole `TokenResult` object, so the
two new fields reach the chat route for free; only its header comment's sample output needs
updating (FR-007). `backend/app/api/chat.py`'s route reads `caller.user_name`, `caller.role` and
`caller.language` (never the request body — `ChatRequest`'s existing `extra="forbid"` already
rejects a body that tries to set any of them) and passes them to `run_chat()`.
`backend/app/services/chat_service.py`'s `run_chat()` gains two new parameters, `user_name: str =
""` and `role: str = ""`, plus `language: str = "en"` (defaults chosen so the handful of existing
tests that call `run_chat()` directly, without these new arguments, keep passing unchanged), and
places all three into the `AgentState` it builds. `backend/app/agent/state.py`'s `AgentState`
dataclass gains three new fields — `user_name: str = ""`, `role: str = ""`, `language: str =
"en"` — with no graph node reading any of them yet (FR-008).

## Technical Context

**Language/Version**: Python 3.12 (`backend/pyproject.toml`'s `requires-python = ">=3.12"`), same
as every existing feature in this project.

**Primary Dependencies**: PyJWT, already a dependency since feature 2a — no new package (spec
Assumptions; user input "No new dependency"). `name` is added to the same `jwt.decode(...,
options={"require": [...]})` call feature 2a already uses for `exp`, `sub` and `role`; `language`
is read with the standard-library dict method `payload.get("language", "en")`, nothing else new.

**Storage**: N/A — no database table is added or changed; the caller's name, role and language
exist only for the duration of one request's handling, inside `TokenResult` and then `AgentState`.

**Testing**: `pytest`, run with `uv run pytest` from `backend/`, fully offline — no database, no
model provider (spec FR-010). Every token is still built and signed in-process with the same fake
`JWT_SECRET` `conftest.py` already sets. The shared `build_valid_token()` helper in
`conftest.py` gains a `name: str = "Sara Khan"` parameter (so it always sets a valid name, since
every pre-existing test that calls it now needs one) and a `language: str | None = None` parameter
(`None` omits the claim entirely, exercising the "missing language becomes `en`" path by default;
passing `"ar"` or another value includes that claim explicitly). Tests for a *bad* name or language
(missing name, empty name, non-string name, unsupported language) build their own raw token with
`jwt.encode(...)` directly, the same way feature 2a's existing bad-`sub`/bad-`role` tests already
do, rather than extending the shared helper to produce intentionally-broken tokens.

**Target Platform**: Same backend server process as every other feature (Windows dev machine or
Linux CI, FastAPI app under `uv`). No new runtime surface.

**Performance Goals**: N/A. Two extra dictionary/claim checks per token read; negligible next to
the rest of the request.

**Constraints**: Every refusal behavior that exists today (missing/expired/wrongly-signed token, no
`sub`, no `role`) must keep working unchanged (spec FR-006); every new refusal (no name, empty
name, unsupported language) must be reported identically to those existing ones — the same fixed
`TokenRejected("token rejected")` / 401 `{"detail": "Unauthorized"}`, never a more specific message
naming which claim was wrong (spec FR-005, user input "same plain message as other bad tokens");
`user_name`, `role` and `language` must come only from the verified token, never the request body
or the model (spec FR-002); no log line at INFO or above may contain the name or any message text
(spec FR-009); no new setting, no new dependency, no new layer (user input).

**Scale/Scope**: Five existing files edited (`gateway/token.py`, `api/auth.py` header comment only,
`api/chat.py`, `services/chat_service.py`, `agent/state.py`); no new file, no new folder, no layer-
rule table change. `conftest.py` and four test files gain or update tests; no new test file.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|-----------|--------|-------|
| 1 | Spec First | PASS | Traces to `spec.md` FR-001…FR-010 and `docs/nodes/02-gateway.md`'s GW-1 (the token is a signed JWT; the user id is `sub`, the role is `role`) — this feature's name/language claims extend that same rule, and the node doc itself will gain a line recording that (research.md Decision 6). |
| 2 | Model Proposes, Code Decides | PASS | The new checks (name non-empty, language in `{"en", "ar"}`) are plain code inside `read_token()`, never a prompt; `user_name`, `role` and `language` all come only from the verified token (FR-002), never the request body (already enforced by `ChatRequest`'s existing `extra="forbid"`) and never the model. |
| 3 | Denied Stops, Writes Run Once | N/A | No approval, write, or idempotency concern — this feature only widens what a verified token must carry. |
| 4 | Tool Results Are Data | N/A | No tool call is involved. |
| 5 | State Lives In Our Tables | N/A | `user_name`, `role` and `language` live only in `AgentState` for the current turn, same as `user_id` and `message` already do — no table is added or changed. |
| 6 | Free, Repeatable Tests | PASS | Every test signs its own token with the existing fake `JWT_SECRET`; no database, no model provider (spec FR-010). |
| 7 | Private By Default | PASS | No log line this feature touches prints the name or any message text (spec FR-009); the 401 body stays the one fixed `"Unauthorized"` string for every new refusal too, never naming which claim failed. |
| 8 | Simple And Readable | PASS | The new checks extend `read_token()`'s existing stage-by-stage style (one `if` per check, a comment with an example value on each line that does something) — no comprehension, no `lambda`, no metaprogramming. `language`'s default is one `payload.get("language", "en")` call, not a branch. |
| 9 | Small Steps | PASS | One bounded slice (feature 4a of `docs/roadmap.md`); `docs/status.md` and the roadmap row are updated to "done" at the end of implementation. |

No violations to justify — **Complexity Tracking** section is omitted.

**Post-Phase-1 re-check**: After Phase 0 (research.md) and Phase 1 (data-model.md, contracts/,
quickstart.md) were written, the table above still holds unchanged. No new gate failure was found;
in particular, confirming that `api/auth.py` needs no logic change (research.md Decision 3) does
not weaken Principle 2 — `TokenResult`'s new fields still reach the route only because they were
already part of the one object `get_current_caller`/`enforce_rate_limit` pass through whole.

## Project Structure

### Documentation (this feature)

```text
specs/016-feature-read-name/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   └── token-claims.md
├── quickstart.md        # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

This feature changes the token's own accepted-claims contract (name becomes required, language
becomes an optional, validated claim), so one small `contracts/token-claims.md` is included,
documenting only what this feature adds on top of `013-read-token`'s original contract (not
duplicating its whole table). No HTTP-response contract changes (the 401 shape is unchanged), so
no `chat-endpoint-*.md` file is needed the way `015-rate-limit` needed one for its new 429.

### Source Code (repository root)

```text
backend/
├── pyproject.toml                     # UNCHANGED — no new package
├── .env.example                        # UNCHANGED — no new setting
├── .env                                  # UNCHANGED on the developer's own machine
├── app/
│   ├── core/                            # UNCHANGED
│   ├── gateway/
│   │   ├── token.py                      # EDITED: TokenResult gains user_name, language; read_token()
│   │   │                                 #   requires "name", validates it, and validates/defaults "language"
│   │   └── rate_limit.py                 # UNCHANGED
│   ├── api/
│   │   ├── auth.py                       # EDITED (header comment only): sample output now shows
│   │   │                                 #   user_name and language; get_current_caller/enforce_rate_limit
│   │   │                                 #   keep returning the same TokenResult object unchanged
│   │   ├── chat.py                       # EDITED: reads caller.user_name/.role/.language, passes them
│   │   │                                 #   to run_chat(); header comment's sample output updated
│   │   ├── health.py                     # UNCHANGED
│   │   └── ready.py                      # UNCHANGED
│   ├── services/
│   │   └── chat_service.py               # EDITED: run_chat() gains user_name/role/language parameters,
│   │                                      #   places them into the AgentState it builds
│   └── agent/
│       ├── state.py                       # EDITED: AgentState gains user_name, role, language fields
│       ├── graph.py                        # UNCHANGED — no node reads the new fields yet
│       └── nodes/                          # UNCHANGED — every node still returns {} or the fixed answer
└── tests/
    ├── conftest.py                        # EDITED: build_valid_token() gains name/language parameters
    ├── test_gateway_token.py              # EDITED: new valid-with-language, valid-without-language,
    │                                      #   no-name, empty-name, non-string-name, bad-language cases
    ├── test_api_auth.py                   # EDITED: a bad name/language still gives the same 401
    ├── test_chat_route.py                 # EDITED: a body's own user_name/role/language is ignored;
    │                                      #   the state built for a request holds the token's own values
    ├── test_agent_state.py                # EDITED: EXPECTED_FIELDS gains user_name, role, language
    └── test_layer_rules.py                # UNCHANGED — no new layer, no new import edge

docs/
├── nodes/02-gateway.md                   # EDITED: GW-1 extended to name name/language; example updated
├── roadmap.md                            # EDITED: row 4a status -> done
└── status.md                             # EDITED: new entry for feature 4a

CLAUDE.md                                 # UNCHANGED — no new layer, no new layer-rule edge
```

**Structure Decision**: Single existing backend project; no new folder, no new layer. Every change
lands inside a file that already exists and already owns the behavior being extended:
`gateway/token.py` already owns every token-claim check, `agent/state.py` already owns every
`AgentState` field, and `services/chat_service.py` already owns building the turn's starting state
from the verified caller. `api/auth.py` needs no logic edit at all, since `TokenResult` already
flows through it whole (research.md Decision 3) — its edit here is a documentation-only header-
comment update, included for completeness rather than because the code changes. No change to the
layer-rule table itself: `gateway`'s allowed imports (`core` only) and `api`'s (`services`, `core`,
`gateway`) already cover every import this feature needs.

## Complexity Tracking

> No Constitution Check violations — this section is not needed.
