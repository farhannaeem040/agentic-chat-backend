---

description: "Task list for feature 2b, Protect the chat route"
---

# Tasks: Protect the chat route

**Input**: Design documents from `/specs/014-protect-chat-route/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/chat-endpoint.md, quickstart.md

**Tests**: Requested explicitly by the feature's own spec (FR-002, FR-003, FR-005, FR-007; SC-001
through SC-005) and by the user's own task request — every user story below is proved by a test,
not just by reading the code.

**Organization**: Tasks are grouped by user story. All three stories are proved by the same one
change — one new dependency (`get_current_caller`), one route edit, one service-signature edit —
which cannot be built in pieces per story (there is no way to wire "only the valid-token path"
without also wiring the refusal path, since both live in one function). That whole change, plus
getting every *existing* test green again under the new requirement, sits in Foundational. Each
story's own phase then holds only the test(s) that prove that story's particular behavior.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2 or US3)
- Every task names its exact file and its check.

---

## Phase 1: Setup

**Purpose**: The one shared test helper and the one layer-rule/doc edge, both needed before the
real implementation lands, neither depending on it.

- [X] T001 In `backend/tests/conftest.py`, add one new function, `build_valid_token(sub:
  str = "cus_8812", role: str = "customer", expired: bool = False) -> str` (research.md Decision
  7): builds the claims dict `{"sub": sub, "role": role, "exp": <now - 5 minutes if expired else
  now + 5 minutes, timezone-aware>}`, e.g. `{"sub": "cus_8812", "role": "customer", "exp":
  <future>}`, and returns `jwt.encode(claims, Settings().jwt_secret.get_secret_value(),
  algorithm="HS256")` — reading the secret fresh from `Settings()` each call, never a repeated
  literal, so it can never drift from the fake `JWT_SECRET` already set earlier in this same file.
  Add the two new imports this needs (`jwt`, `datetime`) alongside the existing ones.
  **Check**: `uv run pytest -q` from `backend/` still reports the same 75 tests passing as before
  this feature (nothing calls `build_valid_token` yet, so behavior is unchanged).

- [X] T002 [P] In `backend/tests/test_layer_rules.py`, change `"api": ["services", "core"]` to
  `"api": ["services", "core", "gateway"]` in `ALLOWED_TARGETS` (research.md Decision 3) — the one
  new edge this feature needs; `"gateway": ["core"]` (from feature 2a) is untouched.
  **Check**: `uv run pytest tests/test_layer_rules.py -v` from `backend/` — all 3 existing tests
  still pass (today's code does not yet import `gateway` from `api`, so widening the rule changes
  nothing yet).

- [X] T003 [P] In `CLAUDE.md`'s Layers line, change `` Layers: `api` calls `services`, which calls
  `agent`... `` to `` Layers: `api` calls `services` and `gateway`, `services` calls `agent`,
  which uses `tools`, `policy`, `safety` and `llm`. Only `db/` talks to the database. `` (research.md
  Decision 3).
  **Check**: `CLAUDE.md`'s Layers line reads `` `api` calls `services` and `gateway` ``.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The whole protected-route change, landed together, with every existing test green
again under the new requirement — nothing in any user story's phase can be tested before this.

**⚠️ CRITICAL**: No user story test can be written until this phase is complete — before it, every
existing chat-route test would fail with 401 the moment the dependency is wired in.

- [X] T004 In a new file, `backend/app/api/auth.py`, write `get_current_caller`, with a header
  comment in this project's required shape (the full workflow, what it returns, a sample input and
  a sample output — CLAUDE.md's rule for every API-adjacent file) and a comment on every line that
  does something, with an example value:
  - One module-level function, e.g. `def get_current_caller(authorization: str | None =
    Header(default=None)) -> TokenResult:`.
  - One small, reusable helper for the one fixed refusal
    (data-model.md's "Unauthorized refusal"), e.g. `def _unauthorized() -> HTTPException: return
    HTTPException(status_code=401, detail="Unauthorized", headers={"WWW-Authenticate": "Bearer"})`
    — used at every raise site below, so the shape is written once, not four times (contracts/
    chat-endpoint.md's response table).
  - If `authorization` is `None`: raise the refusal (missing header — spec FR-002).
  - Split `authorization` on the first space into `scheme` and `token`; if there is no space at
    all, or `scheme != "Bearer"` (exact, case-sensitive match — spec Assumptions), raise the
    refusal (wrong or missing scheme — spec FR-002, Edge Cases).
  - If `token` is empty (`"Bearer"` followed by nothing, or only whitespace), raise the refusal
    (spec FR-002, Edge Cases).
  - Call `read_token(token)` from `app.gateway.token` inside a `try`; on `TokenRejected`, raise the
    refusal `from None` the same way feature 2a's own raises do, so no part of `read_token`'s own
    exception chain reaches the response either.
  - On success, return the `TokenResult` `read_token` produced, unchanged (spec FR-006 — the role
    is carried through, not stripped, but nothing here reads it further).
  **Check**: `uv run python -c "from app.api.auth import get_current_caller"` from `backend/` runs
  with no error.

- [X] T005 In `backend/app/services/chat_service.py`, change `def run_chat(message: str) -> str:`
  to `def run_chat(message: str, user_id: str) -> str:`, and change the line building the state
  from `state = AgentState(user_id="anonymous", message=message)` to `state =
  AgentState(user_id=user_id, message=message)` — the fixed placeholder is gone; `user_id` is now
  always the caller's own value, supplied by whoever calls `run_chat` (research.md Decision 4).
  Update the file's header comment's Sample input to show the new two-argument call, e.g.
  `run_chat("I was charged twice for invoice INV-1043, please refund the extra payment.",
  user_id="cus_8812")`.
  **Check**: `uv run python -c "from app.services.chat_service import run_chat"` from `backend/`
  runs with no error (a call will fail until T006 and T007 catch up, but the import alone must
  succeed).

- [X] T006 In `backend/app/api/chat.py`: import `Depends` from `fastapi` and `TokenResult` and
  `get_current_caller` from `app.api.auth`; add one new parameter to `post_chat`, `caller:
  TokenResult = Depends(get_current_caller)`; change the one call site from `run_chat(request.
  message)` to `run_chat(request.message, user_id=caller.user_id)` (data-model.md's relationship
  diagram). Update the route's header comment: the workflow now starts with "a client sends a
  request carrying a verified bearer token," and the Sample input gains an `Authorization: Bearer
  <token>` header line.
  **Check**: `uv run python -c "from app.api.chat import router"` from `backend/` runs with no
  error.

- [X] T007 In `backend/tests/test_chat_route.py`, update every existing call so the suite passes
  again under the new requirement, with no new test added or removed in this task:
  - Add one module-level constant, e.g. `AUTH_HEADER = {"Authorization": f"Bearer
    {build_valid_token()}"}` (built once per test module run, from T001's helper, imported from
    `tests.conftest` or however this project's test modules already reach shared conftest
    functions — confirm the existing import style in this file and match it).
  - Add `headers=AUTH_HEADER` to every one of the existing `client.post("/api/v1/chat", ...)`
    calls: `test_refund_message_returns_fixed_reply`, `test_chat_response_carries_request_id`,
    `test_empty_message_is_rejected`, `test_missing_message_is_rejected`,
    `test_overlong_message_is_rejected`, `test_message_at_length_limit_is_accepted`,
    `test_extra_field_is_rejected`, and all three debug-log-gate tests
    (`test_local_env_logs_message_once_at_debug_level`,
    `test_local_env_message_never_appears_at_info_and_above`,
    `test_prod_env_message_never_appears_in_logs_even_at_debug_level`).
  - In `test_graph_is_built_once`, change `chat_service.run_chat("hi")` and
    `chat_service.run_chat("hello")` to `chat_service.run_chat("hi", user_id="cus_8812")` and
    `chat_service.run_chat("hello", user_id="cus_8812")`.
  **Check**: `uv run pytest tests/test_chat_route.py -v` from `backend/` — every one of these
  existing tests passes again, same count as before this feature (12 tests), none newly added.

**Checkpoint**: Foundational work is complete. The chat route now requires a verified token for
every request; every pre-existing test is green again. Every user story's own tests can now be
written.

---

## Phase 3: User Story 1 - A caller with a valid token reaches the agent, under their own identity (Priority: P1) 🎯 MVP

**Goal**: Prove a valid token both succeeds and carries the caller's own verified identity all the
way to `run_chat` — not a fixed placeholder (spec FR-001, FR-005).

**Independent Test**: Send the refund-dispute message with a valid token for `cus_8812`/`customer`
and confirm the call succeeds with the existing placeholder reply, with `run_chat` itself called
with `user_id="cus_8812"`.

- [X] T008 [US1] In a new file, `backend/tests/test_api_auth.py`, write
  `test_valid_token_returns_token_result`: call `get_current_caller(authorization=f"Bearer
  {build_valid_token(sub='cus_8812', role='customer')}")` directly (no HTTP, no `TestClient` — this
  file tests the dependency function in isolation, per plan.md's Structure Decision); assert the
  result equals `TokenResult(user_id="cus_8812", role="customer")`.
  **Check**: `uv run pytest tests/test_api_auth.py::test_valid_token_returns_token_result -v` from
  `backend/` passes.

- [X] T009 [US1] In `backend/tests/test_chat_route.py`, write
  `test_user_id_reaching_run_chat_is_the_tokens_sub`: with `monkeypatch`, replace `run_chat` as
  imported into `app.api.chat` (not `app.services.chat_service` — patching the wrong module would
  leave the route still calling the original function; research.md Decision 6) with a small fake
  that records the `user_id` keyword it was called with and returns the fixed string `"Not built
  yet"`; send the refund-dispute message with a token built for a distinctive `sub` (e.g.
  `build_valid_token(sub="cus_8812")`); assert the response is still `200` with `{"reply": "Not
  built yet"}`, and assert the fake's recorded `user_id` is exactly `"cus_8812"` — never a
  placeholder, never read from the body.
  **Check**: `uv run pytest tests/test_chat_route.py::test_user_id_reaching_run_chat_is_the_tokens_sub -v`
  from `backend/` passes.

**Checkpoint**: User Story 1 is fully functional and independently testable.

---

## Phase 4: User Story 2 - A caller with no valid token is refused before anything else runs (Priority: P2)

**Goal**: Prove every shape of missing or invalid token is refused with the one fixed 401, before
the chat agent (or even body validation) ever runs, and that nothing about the refusal leaks the
token or the secret (spec FR-002, FR-003, FR-004; contracts/chat-endpoint.md).

**Independent Test**: Send a request with no header, a non-`Bearer` scheme, an empty token, and
several `read_token`-rejected tokens (expired, wrongly signed, malformed); confirm every one is
refused with the identical `401` body and header, that the chat agent never runs, and that an
empty body with no token is refused for its missing token, not its missing message.

- [X] T010 [US2] In `backend/tests/test_api_auth.py`, write six rejection tests, each calling
  `get_current_caller` directly and asserting it raises `HTTPException` with `status_code == 401`,
  `detail == "Unauthorized"`, and `headers == {"WWW-Authenticate": "Bearer"}`:
  - `test_missing_header_is_rejected`: `get_current_caller(authorization=None)`.
  - `test_non_bearer_scheme_is_rejected`: `get_current_caller(authorization="Basic
    dXNlcjpwYXNz")`.
  - `test_empty_bearer_token_is_rejected`: loops over three empty shapes inside this one test,
    `"Bearer"` (no space), `"Bearer "` (one space) and `"Bearer   "` (spaces only), and asserts each
    raises the same 401 (one test function, so the test count does not change).
  - `test_expired_token_is_rejected`: `get_current_caller(authorization=f"Bearer
    {build_valid_token(expired=True)}")`.
  - `test_wrong_signature_token_is_rejected`: build a token signed with a different secret than
    `Settings().jwt_secret.get_secret_value()` (e.g. `jwt.encode({...}, "a-different-secret",
    algorithm="HS256")`), then `get_current_caller(authorization=f"Bearer {that_token}")`.
  - `test_malformed_token_is_rejected`: `get_current_caller(authorization="Bearer
    not-a-jwt-at-all")`.
  **Check**: `uv run pytest tests/test_api_auth.py -v` from `backend/` — all 7 tests in the file
  (the one from T008 plus these six) pass.

- [X] T011 [US2] In `backend/tests/test_chat_route.py`, write seven new tests through the real
  route (`client.post("/api/v1/chat", ...)`), each sending the refund-dispute message as the body
  unless noted, and each asserting `response.status_code == 401`, `response.json() == {"detail":
  "Unauthorized"}`, `response.headers["WWW-Authenticate"] == "Bearer"`, and
  `response.headers["X-Request-ID"] != ""` (contracts/chat-endpoint.md):
  - `test_no_header_gives_401`: no `headers=` argument at all.
  - `test_basic_scheme_gives_401`: `headers={"Authorization": "Basic dXNlcjpwYXNz"}`.
  - `test_empty_bearer_gives_401`: loops over the same three shapes, `"Bearer"`, `"Bearer "` and
    `"Bearer   "`, and asserts each gives the identical 401 (one test function).
  - `test_expired_token_gives_401`: `headers={"Authorization": f"Bearer
    {build_valid_token(expired=True)}"}`.
  - `test_wrong_signature_token_gives_401`: a token signed with a different secret, same shape as
    T010's equivalent case.
  - `test_malformed_token_gives_401`, using a distinctive marker string as the bogus token, e.g.
    `headers={"Authorization": "Bearer distinctive-bad-token-marker-7f3a"}`, with
    `caplog.set_level(logging.DEBUG)` active for the call: assert, in addition to the 401
    checks above, that `"distinctive-bad-token-marker-7f3a"` appears neither in `response.text`
    nor in `caplog.text` (spec FR-004, SC-003 — the token text never leaks, response or logs).
  - `test_empty_body_with_no_token_gives_401_not_422`: `client.post("/api/v1/chat", json={})` with
    no `headers=` argument at all — confirms the 401-before-body ordering (spec FR-003;
    contracts/chat-endpoint.md's last row), the one new guarantee this feature adds.
  **Check**: `uv run pytest tests/test_chat_route.py -v` from `backend/` — all 7 new tests pass,
  alongside the 12 from Phase 2 (T007) and the 1 from Phase 3 (T009): 20 tests in this file.

- [X] T012 [US2] Confirm `GET /healthz` and `GET /readyz` need no token (spec FR-008) — no code
  change and no new test; both routes were never given the new dependency.
  **Check**: `uv run pytest tests/test_health.py tests/test_ready.py -v` from `backend/` — both
  existing tests still pass unchanged, with no `Authorization` header sent by either.

**Checkpoint**: User Story 2 is fully functional and independently testable, alongside User Story
1 — every invalid-token shape is refused before the agent runs, and FR-004's no-leak guarantee is
proved for both the response and the logs.

---

## Phase 5: User Story 3 - A caller can never set their own user id, even with a valid token (Priority: P3)

**Goal**: Prove, with a real protected route for the first time, that a valid token changes
nothing about the standing rule that the request body may never carry an identity of its own —
closing the open item flagged when feature 2a was reviewed (spec Assumptions; `/speckit-analyze`
finding C1 on `013-read-token`).

**Independent Test**: Send a request with a valid token whose body also contains an attempted
`user_id`, and confirm it is rejected with `422` exactly as feature 1d3 already rejects any other
extra field — and that `run_chat` is never even called.

- [X] T013 [US3] In `backend/tests/test_chat_route.py`, strengthen the existing
  `test_extra_field_is_rejected` (already updated with a valid token in T007, already asserting
  `422`): add `monkeypatch` to the test's signature, replace `run_chat` as imported into
  `app.api.chat` with a fake that records whether it was ever called, and add one new assertion
  after the existing `422` checks — the fake was never called at all. This is the explicit proof
  that a valid token does not make the body's attempted `user_id` reach anywhere: the request is
  rejected before `run_chat` runs, the same as any other invalid body.
  **Check**: `uv run pytest tests/test_chat_route.py::test_extra_field_is_rejected -v` from
  `backend/` passes, including the new assertion.

**Checkpoint**: All three user stories are independently functional — `uv run pytest
tests/test_chat_route.py tests/test_api_auth.py -v` passes as one combined run.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the whole feature together, and close out the slice's own documentation.

- [X] T014 Run the project's full offline test suite: `uv run pytest` from `backend/`. Report the
  total pass count. Confirm it equals 75 (the count at the end of feature 2a) plus exactly 15 new
  tests (7 in `test_api_auth.py` from T008/T010, plus 8 in `test_chat_route.py` from T009/T011 —
  T007 and T013 change existing tests, adding none) — 90 in total, with no existing test's
  behavior changed beyond what T007/T013 intentionally updated.
  **Check**: `uv run pytest` from `backend/` reports 90 passed, 0 failed.

- [X] T015 Walk through `specs/014-protect-chat-route/quickstart.md` by hand, steps 1 through 5
  (step 6 is optional/manual), and report what was seen for each step (quote the actual command
  output, not just "it worked").
  **Check**: all five required quickstart steps behave exactly as quickstart.md describes.

- [X] T016 [P] Update `docs/status.md`: add one new bullet under "Where we are" for "Feature 2b,
  Protect the chat route, is done," describing the new `backend/app/api/auth.py`
  (`get_current_caller`), the one fixed 401 shape, `run_chat`'s new required `user_id` argument
  with the `"anonymous"` placeholder removed, the new `api` → `gateway` layer-rule edge, and that
  the open item from feature 2a's analyze report is now closed (a real request proves the user id
  never comes from the body). Change the "Next step" line to `"1. Start feature 2c (rate limit)
  with /speckit-specify."` (per `docs/roadmap.md`'s next row after 2b).
  **Check**: `docs/status.md`'s "Where we are" list has a new 2b bullet; its "Next step" line
  names feature 2c.

- [X] T017 [P] Update `docs/roadmap.md`: change the `2b` row's **Status** column from `not started`
  to `done`.
  **Check**: the `2b` row in `docs/roadmap.md`'s table reads `done` in its last column.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately.
- **Foundational (Phase 2)**: Depends on Setup (T001's helper is used by T007). BLOCKS all three
  user stories: none of their tests can pass until the real dependency exists (T004), `run_chat`
  accepts `user_id` (T005), the route wires both together (T006), and every pre-existing test is
  green again under the new requirement (T007).
- **User Story 1 (Phase 3)**: Depends on Foundational completion. No dependency on US2 or US3.
- **User Story 2 (Phase 4)**: Depends on Foundational completion. No dependency on US1 or US3 —
  but T011 and T009 (US1) both edit `test_chat_route.py`, so in practice they are written one
  after the other, not concurrently.
- **User Story 3 (Phase 5)**: Depends on Foundational completion (specifically, T007's update to
  `test_extra_field_is_rejected`, which T013 then strengthens). No dependency on US1 or US2's own
  tests, only on the one existing test T013 edits further.
- **Polish (Phase 6)**: Depends on Phases 3, 4 and 5 all being complete (T014 counts tests from
  all three; T016 describes the whole feature).

### Within Foundational

- T004 (the dependency) before T006 (the route imports it).
- T005 (`run_chat`'s new signature) before T006 (the route calls it with the new signature) and
  before T007 (the two direct `run_chat(...)` calls in `test_graph_is_built_once` would otherwise
  fail with a missing-argument error).
- T006 before T007 (every `client.post` call in `test_chat_route.py` would otherwise get 401 with
  no dependency wired in, well before any token is even involved).

### Within Each User Story

- T008 (US1) and T010 (US2) both add functions to `test_api_auth.py`; they are listed in story
  order but could be written in either order, or together, since neither depends on the other.
- T009 (US1), T011 (US2) and T013 (US3) all edit `test_chat_route.py`, so they are written one
  after the other, in the order listed, even though none depends on another's result.
- T012 (US2) has no file dependency on T010 or T011 — it only re-runs two untouched test files.

### Parallel Opportunities

- T002 and T003 (Setup) can run in parallel with each other and with T001 — three different
  files, none touching code the others depend on.
- T008 and T010 (both in `test_api_auth.py`) are not marked `[P]` against each other since they
  share one file, but neither blocks the other's own correctness.
- T016 and T017 (Polish) can run in parallel with each other — different files — once T014 and
  T015 have produced the numbers/observations they describe.

---

## Parallel Example

```bash
# Once Setup's T001 is done, in parallel:
Task: "Add gateway to api's ALLOWED_TARGETS entry in test_layer_rules.py"
Task: "Update CLAUDE.md's Layers line to mention gateway"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T003).
2. Complete Phase 2: Foundational (T004–T007) — the route is fully protected and every
   pre-existing test is green again.
3. Complete Phase 3: User Story 1 (T008–T009).
4. **STOP and VALIDATE**: run `uv run pytest tests/test_api_auth.py tests/test_chat_route.py -v`
   — the valid-token path succeeds, and the caller's own verified identity is proved to reach
   `run_chat`. This alone already satisfies GW-1's downstream promise: a real caller is now known.

### Incremental Delivery

1. Setup + Foundational → the route is protected; nothing proves the refusal or body-vs-token
   ordering yet.
2. Add User Story 1 → the happy path, and the real identity reaching the agent, are both proved.
3. Add User Story 2 → every refusal shape, the 401-before-422 ordering, and the no-leak guarantee
   are all proved.
4. Add User Story 3 → the open item from feature 2a's review is closed: a real request proves the
   user id never comes from the body.
5. Polish → the whole suite is confirmed together, and `docs/status.md` / `docs/roadmap.md` close
   out feature 2b.

## Notes

- [P] tasks = different files, no dependencies.
- [Story] label maps each task to US1, US2 or US3.
- No task in this feature adds rate limiting, a daily budget check, use of the token's role, a
  login/refresh flow, a new package, or a Docker change (spec FR-010) — confirmed by the file list
  above: every edited or created file is under `backend/app/api/`, `backend/app/services/`,
  `backend/tests/`, `CLAUDE.md`, or `docs/`.
- T004–T006 are the one task group that implements the whole protected-route change at once, in
  Foundational rather than split across US1/US2/US3, because the dependency, the route, and the
  service signature are not independently buildable — only the *tests* in Phases 3–5 are cleanly
  separated by story.
- T007 and T013 are the two tasks that edit a pre-existing test from feature 1d3
  (`test_chat_route.py`) rather than only adding new ones — both are called out explicitly so
  neither edit is mistaken for scope creep: T007 only adds what is needed to keep the suite green
  under the new requirement, and T013 only adds the one assertion needed to prove US3.
