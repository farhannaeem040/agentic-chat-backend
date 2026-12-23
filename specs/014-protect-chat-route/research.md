# Phase 0 Research: Protect the chat route

## Decision 1: A FastAPI `Depends()` dependency, not middleware, and confirmed by hand to run before body validation

**Decision**: `get_current_caller` is declared as a parameter on the chat route,
`caller: TokenResult = Depends(get_current_caller)`, exactly like `Authorization`-header patterns
FastAPI itself documents. It is **not** a global `@app.middleware("http")` function.

**Rationale**: Spec FR-003 requires the 401 refusal to happen *before* the request body is parsed
or validated — an empty body with no token must give 401, never 422. This is not obvious from
FastAPI's docs alone, so it was checked by hand with a throwaway app: a dependency that
unconditionally raises `HTTPException(401, ...)`, combined with a body model using
`extra="forbid"`, was sent both an empty body and a body with an extra field. Both returned 401
with the dependency's own body, never FastAPI's 422 validation-error shape. This confirms FastAPI
resolves a route's declared dependencies (and raises on a dependency's exception) before it ever
calls into pydantic body validation, because the dependency's `HTTPException` is a raised Python
exception, not a collected validation error — it aborts the request immediately. The reverse was
also checked: a dependency that returns successfully still lets body validation run normally
afterward (a valid token plus an extra body field still returns FastAPI's own 422), and the
dependency's return value (not the body) is what the route function receives as the caller's
identity. Both behaviors are exactly what FR-002, FR-003, and FR-007 require, with no extra
mechanism.

**Alternatives considered**:
- *A global `@app.middleware("http")` function* (the pattern already used in `main.py` for
  `X-Request-ID`/logging): rejected — it runs on every route, so it would need its own path-based
  exclusion list to keep `/healthz` and `/readyz` open (FR-008), adding complexity a route-scoped
  dependency does not need at all. A dependency is also exactly where FastAPI's own security
  utilities (`OAuth2PasswordBearer`, `HTTPBearer`) are meant to be used, so this keeps the project
  idiomatic rather than fighting the framework.
- *Checking the header inside the route function body itself*: rejected — the request body would
  already have been parsed and validated by the time the route function runs (it is a declared
  parameter), so FR-003's ordering requirement could not be met this way.

## Decision 2: `get_current_caller` lives in `backend/app/api/auth.py`, not `gateway/`

**Decision**: One new file, `backend/app/api/auth.py`, holds `get_current_caller`. `gateway/` gains
no new file and no new code in this feature.

**Rationale**: Feature 2a's `research.md` (Decision 2) already drew the line: `gateway/` only ever
takes a token string and returns an identity or raises `TokenRejected` — it knows nothing about
HTTP, headers, dependency injection, or response shapes. Reading `Authorization`, splitting
`Bearer <token>`, and shaping a `WWW-Authenticate`-bearing 401 are all routing-layer concerns, so
they belong next to the route they protect, in `api/`. This also matches the spec's own
Assumptions section, written for exactly this reason.

**Alternatives considered**:
- *Inside `gateway/`*: rejected — would require `gateway/` to import `fastapi`, breaking the clean
  split feature 2a established and this feature's own spec Assumptions.
- *Inside `services/`*: rejected — `services/` holds business rules (`chat_service.run_chat`), not
  HTTP-layer concerns like reading a header or raising an `HTTPException`.

## Decision 3: One new layer-rule edge — `api` may now import `gateway`

**Decision**: In `backend/tests/test_layer_rules.py`'s `ALLOWED_TARGETS`, `"api"`'s list gains
`"gateway"`: `"api": ["services", "core", "gateway"]`. `CLAUDE.md`'s Layers line is updated to
say `` `api` calls `services` and `gateway` ``. Nothing else in the rule table changes — `gateway`
still may only import `core` (feature 2a's own rule, untouched).

**Rationale**: `backend/app/api/auth.py` imports `app.gateway.token` directly. Before this
feature, nothing was allowed to import `gateway` at all (feature 2a deliberately left it
unreachable); this is the one edge feature 2a's own plan anticipated adding later.

## Decision 4: `run_chat`'s signature becomes `run_chat(message: str, user_id: str) -> str`

**Decision**: `backend/app/services/chat_service.py`'s `run_chat` gains a required `user_id`
parameter; the line `user_id="anonymous"` is deleted, replaced with the parameter's value.

**Rationale**: Spec FR-005 requires the agent to run under the caller's own verified user id,
never a value the route or service invents itself. The simplest, most explicit way to guarantee
`chat_service.py` never reads or guesses a user id on its own is for the caller (the route) to be
the one place that supplies it — a plain required parameter, not a default, not an optional one
silently falling back to a placeholder.

**Alternatives considered**:
- *Keep a default of `"anonymous"` for backward compatibility*: rejected — spec FR-005 says the
  placeholder is removed, not made optional; a lingering default would let a future caller of
  `run_chat` accidentally skip supplying a real user id with no error at all.

## Decision 5: Role is read, carried in `TokenResult`, and simply unused

**Decision**: `get_current_caller` returns the full `TokenResult` (both `user_id` and `role`) from
`read_token`. The chat route reads only `caller.user_id` when calling `run_chat`; `caller.role` is
never passed anywhere.

**Rationale**: Spec FR-006 requires the role to be read (so verification is complete) but not used
by this feature. Returning the whole `TokenResult` — rather than inventing a second, role-stripped
type — is the simplest option: `read_token` already produces exactly this shape, and feature 4
(the context builder) can later read `caller.role` from the same dependency with no change to
`get_current_caller` itself.

## Decision 6: Proving FR-005 end to end — monkeypatch `run_chat` where the route imports it, not the agent

**Decision**: One test calls `monkeypatch.setattr(app.api.chat, "run_chat", fake_run_chat)` (or
equivalent, patching the name as imported into `app.api.chat`, not `app.services.chat_service`
directly — patching the wrong module would leave the route still calling the original function),
where `fake_run_chat` records the `user_id` it was called with. The test then sends a request with
a token for a known `sub` and asserts the recorded `user_id` matches that `sub` exactly.

**Rationale**: The compiled agent graph still ignores `user_id` functionally (no node reads it
yet) — feature 2a's own `AgentState` stores it, but nothing acts on it. Asserting against the
agent's final answer could never prove FR-005, since the answer is the same fixed placeholder text
regardless of who the caller is. Monkeypatching the one call boundary the route actually makes
(`run_chat`) is the simplest way to prove the right value reaches that boundary, without either
depending on future agent behavior or reading implementation details deeper than this feature
touches.

**Alternatives considered**:
- *Asserting on the agent's logged state or database row*: rejected — no state is persisted to a
  database yet (feature 2b adds none), and logs never carry a user id by design elsewhere in this
  project; inventing a new, temporary way to observe it would be more complex than monkeypatching
  the one function call already in place.

## Decision 7: One shared token-building helper in `conftest.py`, not duplicated per test file

**Decision**: `backend/tests/conftest.py` gains one function, `build_valid_token(sub="cus_8812",
role="customer", expired=False)`, signing with the same `Settings().jwt_secret` value already set
there for feature 2a. Both `test_api_auth.py` and the updated `test_chat_route.py` import and
reuse it, rather than each re-implementing `jwt.encode(...)` calls.

**Rationale**: `test_gateway_token.py` already builds its own tokens inline, since it is testing
`read_token` itself and needs fine control over every malformed shape (wrong algorithm, missing
claims, etc.) — duplicating that is appropriate there. This feature's tests, by contrast, mostly
need one well-formed valid token (or one expired/wrongly-signed one) to drive a route end to end;
a single shared helper keeps every chat-route test consistent and avoids seven copies of the same
four-line `jwt.encode` call.
