---

description: "Task list for feature 4a, Read name, role and language"
---

# Tasks: Read name, role and language

**Input**: Design documents from `/specs/016-feature-read-name/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/token-claims.md,
quickstart.md

**Tests**: Requested explicitly by the feature's own spec (FR-001 through FR-010; SC-001 through
SC-006) and by the feature description's own Tests list — every user story below is proved by a
test, not just by reading the code.

**Organization**: Tasks are grouped by user story. The one core change — `name` becomes a required
claim, `language` becomes an optional, validated one, and `TokenResult` carries both — lands once,
together, in Foundational, since `read_token()`'s single `jwt.decode(...)` call and its three new
stage checks cannot be split per story (there is no way to accept a valid name without also
rejecting an invalid one in the same code path). Each story's own phase then holds the tests (and,
for US3, the state-propagation code) that prove that story's particular behavior, exactly as
`015-rate-limit`'s own tasks.md split its `RateLimiter` the same way.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2 or US3)
- Every task names its exact file and its check.

---

## Phase 1: Setup

**Purpose**: Project initialization.

No setup tasks are needed — this feature adds no new package, no new setting, and no new layer
(plan.md Technical Context; user input "No new dependency ... no new setting"). Proceed directly
to Foundational.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The whole claim-reading change, landed together — nothing in any user story's phase
can be tested before this.

**⚠️ CRITICAL**: No user story test can be written until this phase is complete — before it,
neither the new valid-token cases nor the new refusal cases have anything new to call.

- [X] T001 In `backend/app/gateway/token.py`, extend `TokenResult` and `read_token()`, with a
  comment on every line that does something and an example value (CLAUDE.md style rule):
  - `TokenResult` gains two fields, appended after the existing two, in this exact order:
    `user_id`, `role`, `user_name: str` (no default — as mandatory as `user_id`/`role`;
    data-model.md), `language: str = "en"` (the one field with a default, since `read_token()`
    itself always computes and passes an explicit value, but a default lets a test construct one
    without naming every field; data-model.md).
  - In the one `jwt.decode(...)` call, change `options={"require": ["exp", "sub", "role"]}` to
    `options={"require": ["exp", "sub", "role", "name"]}` (research.md Decision 1) — a token
    missing `name` now fails through the same existing `except jwt.InvalidTokenError` clause as a
    token missing `sub` or `role` already does, raising the same `TokenRejected("token rejected")`.
  - Immediately after the existing `role` non-empty-string check (stage 3), add one more check in
    the same style: `user_name = payload["name"]` then
    `if not isinstance(user_name, str) or not user_name: raise TokenRejected("token rejected") from None`
    (data-model.md's validation rule: non-empty string, same as `user_id`/`role` — this one check
    covers a missing name, an empty name, *and* a non-string name such as a number, since
    `isinstance(user_name, str)` is `False` for a number regardless of emptiness; spec FR-003).
  - After that, read the optional claim: `language = payload.get("language", "en")` (absent claim
    → `"en"`, research.md Decision 1/2), then
    `if language not in ("en", "ar"): raise TokenRejected("token rejected") from None` (a present
    value that is not exactly `"en"` or `"ar"` — including wrong case, another language, an empty
    string, or a non-string value — is refused; research.md Decision 2; spec FR-004).
  - Change the final `return TokenResult(user_id=user_id, role=role)` to
    `return TokenResult(user_id=user_id, role=role, user_name=user_name, language=language)`.
  - Update the file's header comment: "Sample input" gains `name="Sara Khan", language="ar"`;
    "Sample output" becomes
    `TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="ar")`.
  **Check**: `uv run python -c "from app.gateway.token import TokenResult, read_token"` from
  `backend/` runs with no error.

- [X] T002 In `backend/app/api/auth.py`, update only the file's header comment (no logic change —
  research.md Decision 3: `get_current_caller()` and `enforce_rate_limit()` already `return` the
  whole `TokenResult` object unchanged, so T001's new fields reach this file's callers for free).
  Change the "Sample output" line from `TokenResult(user_id="cus_8812", role="customer")` to
  `TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="ar")`.
  **Check**: `git diff backend/app/api/auth.py` shows only the comment line changed — no line
  starting with anything other than `#` is touched.

- [X] T003 [P] In `backend/tests/conftest.py`, extend `build_valid_token()`:
  - Add `name: str = "Sara Khan"` as a new parameter (so every existing caller that does not pass
    `name` still gets a valid one — research.md Decision 5).
  - Add `language: str | None = None` as a new parameter — `None` (the default) omits the
    `"language"` key from `claims` entirely (exercising the "absent → `en`" path by default);
    any other value (for example `"ar"`) includes `"language": language` in `claims`.
  - Update `claims = {"sub": sub, "role": role, "exp": exp}` to also include `"name": name`, and to
    conditionally include `"language"` only when the parameter is not `None`.
  **Check**: `uv run python -c "from tests.conftest import build_valid_token; print(build_valid_token())"`
  from `backend/` runs with no error and prints a JWT string.

- [X] T004 Update the two pre-existing "valid token" assertions that T001 changes the shape of, so
  the full suite is green again before any story work begins:
  - In `backend/tests/test_gateway_token.py`'s `test_valid_token_returns_user_id_and_role`: add
    `"name": "Sara Khan"` to the token's claims dict, and change the assertion to
    `assert result == TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="en")`.
  - In `backend/tests/test_api_auth.py`'s `test_valid_token_returns_token_result`: change
    `token = build_valid_token(sub="cus_8812", role="customer")` to also pass `name="Sara Khan"`
    (or rely on the new default from T003 — either way the assertion must match it), and change the
    assertion to
    `assert result == TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="en")`.
  **Check**: `uv run pytest -q` from `backend/` reports the same 103 tests passing as before this
  feature — no new test yet, nothing broken.

**Checkpoint**: Foundational work is complete. `read_token()` now requires `name` and validates
`language`; every user story's own tests can now be written.

---

## Phase 3: User Story 1 - A genuine token carries the caller's whole identity (Priority: P1) 🎯 MVP

**Goal**: Prove that a verified, complete token now yields the caller's name and language, not
only the user id and role it yielded before this feature (spec FR-001; SC-001, SC-004).

**Independent Test**: Build a token signed with the project's configured secret, carrying user id
`cus_8812`, name `Sara Khan`, role `customer` and language `ar`, and confirm reading it returns
exactly that user id, name, role and language; and confirm a token with no language claim at all
reads with language `en`.

- [X] T005 [US1] In `backend/tests/test_gateway_token.py`, write
  `test_valid_token_with_language_returns_it`: build a token with
  `{"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "ar", "exp": _future_exp()}`,
  signed with `SECRET`; call `read_token(token)`; assert the result equals
  `TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="ar")`.
  **Check**: `uv run pytest tests/test_gateway_token.py::test_valid_token_with_language_returns_it -v`
  from `backend/` passes.

- [X] T006 [US1] In `backend/tests/test_gateway_token.py`, write
  `test_valid_token_without_language_defaults_to_en`: build a token with
  `{"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "exp": _future_exp()}` (no
  `"language"` key at all), signed with `SECRET`; call `read_token(token)`; assert
  `result.language == "en"` and every other field is unchanged (`user_id == "cus_8812"`,
  `role == "customer"`, `user_name == "Sara Khan"`).
  **Check**: `uv run pytest tests/test_gateway_token.py::test_valid_token_without_language_defaults_to_en -v`
  from `backend/` passes.

**Checkpoint**: User Story 1 is fully functional and independently testable.

---

## Phase 4: User Story 2 - A token missing a name, or claiming an unsupported language, is refused (Priority: P2)

**Goal**: Prove that a token with no name, an empty name, or a non-string name is refused, and
that a token whose language claim is an unsupported string, an empty string, or a non-string value
is refused — every case exactly the same way every other bad token is refused, no identity
produced, no more specific message leaked (spec FR-003, FR-004, FR-005; SC-002, SC-003).

**Independent Test**: Attempt to read a token that is otherwise genuine but has no name, and a
second token that is otherwise genuine but gives language `fr`, and confirm both are refused the
same single way every other bad token is refused, with no identity produced from either.

- [X] T007 [US2] In `backend/tests/test_gateway_token.py`, write `test_token_with_no_name_is_rejected`:
  build a token with `{"sub": "cus_8812", "role": "customer", "exp": _future_exp()}` (no `"name"`
  claim at all), signed with `SECRET`; call `_assert_rejected_safely(token, SECRET)` (the file's
  existing helper — same pattern as `test_token_with_no_sub_is_rejected`).
  **Check**: `uv run pytest tests/test_gateway_token.py::test_token_with_no_name_is_rejected -v`
  from `backend/` passes.

- [X] T008 [US2] In `backend/tests/test_gateway_token.py`, write `test_token_with_empty_name_is_rejected`:
  build a token with `{"sub": "cus_8812", "name": "", "role": "customer", "exp": _future_exp()}`
  (`name` present but empty), signed with `SECRET`; call `_assert_rejected_safely(token, SECRET)`.
  **Check**: `uv run pytest tests/test_gateway_token.py::test_token_with_empty_name_is_rejected -v`
  from `backend/` passes.

- [X] T009 [US2] In `backend/tests/test_gateway_token.py`, write
  `test_token_with_numeric_name_is_rejected`: build a token with
  `{"sub": "cus_8812", "name": 8812, "role": "customer", "exp": _future_exp()}` (`name` present but
  a number, not a string — same pattern as the file's existing `test_token_with_numeric_sub_is_rejected`),
  signed with `SECRET`; call `_assert_rejected_safely(token, SECRET)`.
  **Check**: `uv run pytest tests/test_gateway_token.py::test_token_with_numeric_name_is_rejected -v`
  from `backend/` passes.

- [X] T010 [US2] In `backend/tests/test_gateway_token.py`, write
  `test_token_with_unsupported_language_is_rejected`: build a token with
  `{"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "fr", "exp": _future_exp()}`,
  signed with `SECRET`; call `_assert_rejected_safely(token, SECRET)`.
  **Check**: `uv run pytest tests/test_gateway_token.py::test_token_with_unsupported_language_is_rejected -v`
  from `backend/` passes.

- [X] T011 [US2] In `backend/tests/test_gateway_token.py`, write
  `test_token_with_non_string_language_is_rejected`: build a token with
  `{"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": 7, "exp": _future_exp()}`
  (`language` present but a number, not a string — the spec's own Edge Cases call this out by name,
  separately from a wrong-but-still-text value like `"fr"`), signed with `SECRET`; call
  `_assert_rejected_safely(token, SECRET)`.
  **Check**: `uv run pytest tests/test_gateway_token.py::test_token_with_non_string_language_is_rejected -v`
  from `backend/` passes.

- [X] T012 [US2] In `backend/tests/test_gateway_token.py`, write
  `test_token_with_empty_language_is_rejected`: build a token with
  `{"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "", "exp": _future_exp()}`
  (`language` present but an empty string — the spec's Edge Cases explicitly distinguish this from
  an *absent* language, which defaults to `en` instead of being refused), signed with `SECRET`;
  call `_assert_rejected_safely(token, SECRET)`.
  **Check**: `uv run pytest tests/test_gateway_token.py::test_token_with_empty_language_is_rejected -v`
  from `backend/` passes.

- [X] T013 [US2] In `backend/tests/test_api_auth.py`, write `test_token_with_no_name_is_rejected`:
  build a raw token with `jwt.encode({"sub": "cus_8812", "role": "customer", "exp": <future>},
  Settings().jwt_secret.get_secret_value(), algorithm="HS256")` (no `name` claim); call
  `_assert_unauthorized(f"Bearer {token}")` (the file's existing helper) to confirm
  `get_current_caller()` raises the identical `HTTPException(401, detail="Unauthorized",
  headers={"WWW-Authenticate": "Bearer"})` every other rejection in this file already raises.
  **Check**: `uv run pytest tests/test_api_auth.py::test_token_with_no_name_is_rejected -v` from
  `backend/` passes.

- [X] T014 [US2] In `backend/tests/test_api_auth.py`, write
  `test_token_with_unsupported_language_is_rejected`: build a raw token with
  `jwt.encode({"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "fr",
  "exp": <future>}, Settings().jwt_secret.get_secret_value(), algorithm="HS256")`; call
  `_assert_unauthorized(f"Bearer {token}")`.
  **Check**: `uv run pytest tests/test_api_auth.py::test_token_with_unsupported_language_is_rejected -v`
  from `backend/` passes.

**Checkpoint**: User Story 2 is fully functional and independently testable, alongside User Story
1 — every new refusal is correct and indistinguishable from every pre-existing one, including
both ways a `language` claim can be invalid (wrong-but-text, and not text at all/empty).

---

## Phase 5: User Story 3 - The caller's whole identity reaches the rest of the turn (Priority: P3)

**Goal**: Prove that once a token is read, its user id, name, role and language all reach the
information carried through the rest of that turn, that a request body's own attempt to set any of
them is ignored, and that the name never reaches a log line at INFO level or above (spec FR-002,
FR-007, FR-008, FR-009; SC-005).

**Independent Test**: Send a chat request with a valid token carrying a name, a role and a
language, and confirm the turn's carried-forward information (`AgentState`) holds that exact name,
role and language; confirm a request body that also tries to set its own `user_name` or `role` has
no effect; and confirm the name never appears in a log captured at INFO level or above.

- [X] T015 [US3] In `backend/app/agent/state.py`, add three new fields to `AgentState`, placed
  right after `user_id` (grouping the caller's identity fields together): `user_name: str = ""`,
  `role: str = ""`, `language: str = "en"` — plain defaults, the same style every existing field
  already uses, so `AgentState()` with no arguments still always succeeds. Update the file's header
  comment's "Sample output" line to include `user_name='', role='', language='en'` in the right
  position.
  **Check**: `uv run python -c "from app.agent.state import AgentState; print(AgentState())"` from
  `backend/` runs with no error and shows the three new fields at their defaults.

- [X] T016 [US3] In `backend/tests/test_agent_state.py`, update `EXPECTED_FIELDS` to add
  `"user_name": ""`, `"role": "", "language": "en"` (matching T015's field order and defaults
  exactly), and update the test name/assertion that currently says "exactly nine fields" to say
  "exactly twelve fields" (the loop body itself needs no change — it already iterates
  `EXPECTED_FIELDS.items()`).
  **Check**: `uv run pytest tests/test_agent_state.py -v` from `backend/` passes, covering all
  twelve fields.

- [X] T017 [US3] In `backend/app/services/chat_service.py`, change `run_chat()`'s signature from
  `run_chat(message: str, user_id: str) -> str` to
  `run_chat(message: str, user_id: str, user_name: str = "", role: str = "", language: str = "en") -> str`
  (defaults match `AgentState`'s own, per research.md Decision 4 — so the two existing direct calls
  in `test_graph_is_built_once` that pass only `message`/`user_id` keep working unchanged). Change
  `state = AgentState(user_id=user_id, message=message)` to
  `state = AgentState(user_id=user_id, user_name=user_name, role=role, language=language, message=message)`.
  Update the file's header comment: "Sample input" gains `user_name="Sara Khan", role="customer",
  language="ar"`.
  **Check**: `uv run python -c "from app.services.chat_service import run_chat"` from `backend/`
  runs with no error.

- [X] T018 [US3] In `backend/app/api/chat.py`, change `post_chat`'s call from
  `run_chat(request.message, user_id=caller.user_id)` to
  `run_chat(request.message, user_id=caller.user_id, user_name=caller.user_name, role=caller.role, language=caller.language)`
  (never read from `request` — `caller` is the only source, per FR-002; `ChatRequest`'s existing
  `extra="forbid"` already rejects a body that tries to add its own `user_name`/`role`/`language`
  field, so no change to `ChatRequest` itself is needed). Update the route's header comment: the
  workflow line gains one sentence noting the caller's name, role and language now also reach the
  state, unused by anything yet.
  **Check**: `uv run python -c "from app.api.chat import router"` from `backend/` runs with no
  error.

- [X] T019 [US3] In `backend/tests/test_chat_route.py`, write
  `test_extra_identity_fields_in_body_are_rejected`: send
  `client.post("/api/v1/chat", json={"message": "hi", "user_name": "Someone Else", "role": "admin",
  "language": "ar"}, headers=AUTH_HEADER)` (three fields `ChatRequest` does not define); assert
  `response.status_code == 422` (the same `extra="forbid"` mechanism `test_extra_field_is_rejected`
  already proves generically, named here specifically for `user_name`/`role`/`language` per spec
  FR-002/Edge Cases).
  **Check**: `uv run pytest tests/test_chat_route.py::test_extra_identity_fields_in_body_are_rejected -v`
  from `backend/` passes.

- [X] T020 [US3] In `backend/tests/test_chat_route.py`, write
  `test_state_built_for_request_holds_tokens_identity(monkeypatch)`: define
  `captured = {}` and a small wrapper function
  `def spy_agent_state(**kwargs): captured.update(kwargs); from app.agent.state import AgentState as RealAgentState; return RealAgentState(**kwargs)`;
  `monkeypatch.setattr(chat_service, "AgentState", spy_agent_state)`; build a token with
  `build_valid_token(sub="cus_8812", role="customer", name="Sara Khan", language="ar")`; send
  `client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers={"Authorization":
  f"Bearer {token}"})`; assert `response.status_code == 200` (the real graph still runs, unaffected
  — `spy_agent_state` returns a real `AgentState`); assert `captured["user_name"] == "Sara Khan"`,
  `captured["role"] == "customer"`, `captured["language"] == "ar"`.
  **Check**: `uv run pytest tests/test_chat_route.py::test_state_built_for_request_holds_tokens_identity -v`
  from `backend/` passes.

- [X] T021 [US3] In `backend/tests/test_chat_route.py`, write
  `test_name_never_appears_in_logs_at_info_or_above(caplog)`: define a marker unique to this test,
  e.g. `NAME_MARKER = "distinctive-name-marker-9c1f-feature-4a"` (not reusing `DISTINCTIVE_TEXT`
  from feature 1d3's own tests, per this file's existing convention of never sharing one marker
  across files that write to the same shared daily log); build a token with
  `build_valid_token(sub="cus_8812", role="customer", name=NAME_MARKER)`;
  `caplog.set_level(logging.DEBUG)` (the widest capture, so a leak at any level would be caught);
  send `client.post("/api/v1/chat", json={"message": REFUND_MESSAGE}, headers={"Authorization":
  f"Bearer {token}"})`; assert `response.status_code == 200`; assert `NAME_MARKER not in
  caplog.text` and `NAME_MARKER not in response.text` (spec FR-009 — nothing this feature adds
  logs the name, and nothing added here changes that, but this is the first test that actually
  proves it, the same way `test_429_body_and_headers_never_contain_sensitive_values` already
  proves it for the token/secret/user id).
  **Check**: `uv run pytest tests/test_chat_route.py::test_name_never_appears_in_logs_at_info_or_above -v`
  from `backend/` passes.

**Checkpoint**: All three user stories are independently functional — `uv run pytest
tests/test_gateway_token.py tests/test_api_auth.py tests/test_agent_state.py
tests/test_chat_route.py -v` passes as one combined run.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the whole feature together, and close out the slice's own documentation.

- [X] T022 Run the project's full offline test suite: `uv run pytest` from `backend/`. Confirm the
  total equals 103 (the count at the end of feature 2c) plus exactly 13 new tests (T005, T006 in
  Phase 3; T007–T014 in Phase 4; T019–T021 in Phase 5) — 116 in total, with every pre-existing
  test (including `test_layer_rules.py`, untouched by this feature) still passing.
  **Check**: `uv run pytest` from `backend/` reports 116 passed, 0 failed.

- [X] T023 Walk through `specs/016-feature-read-name/quickstart.md` by hand, every step, and report
  what was seen for each (quote the actual output, not just "it worked").
  **Check**: every quickstart step behaves exactly as quickstart.md describes, including the two
  `curl.exe` checks against the real running app.

- [X] T024 [P] Update `docs/nodes/02-gateway.md`: extend GW-1 from "The user id is the `sub` field
  and the role is the `role` field" to also name `name` (required) and `language` (optional,
  `en`/`ar`, defaults to `en`); update the Example line to also show `name = "Sara Khan"` and
  `language = "ar"` giving `user_name = "Sara Khan"` and `language = "ar"` (research.md Decision 6).
  **Check**: `docs/nodes/02-gateway.md`'s GW-1 line and Example both mention `name` and `language`.

- [X] T025 [P] Update `docs/roadmap.md`: change the `4a` row's **Status** column from
  `not started` to `done`.
  **Check**: the `4a` row in `docs/roadmap.md`'s table reads `done` in its last column.

- [X] T026 [P] Update `docs/status.md`: add one new bullet under "Where we are" for "Feature 4a,
  Read name, role and language, is done," describing `TokenResult`'s two new fields
  (`user_name`, `language`), `read_token()`'s new required `name` claim and validated optional
  `language` claim (default `en`, only `en`/`ar` accepted), `AgentState`'s three new fields
  (`user_name`, `role`, `language`, all with plain defaults, none read by any graph node yet),
  the fact that `api/auth.py` needed no logic change (research.md Decision 3), and the new
  log-leak test proving the name never reaches INFO-level logs. Use T022's and T023's actual
  results (the new total test count, and the quickstart walkthrough's outcome). Change the
  "Next step" line to start feature 4b (Sign tokens with RS256) with `/speckit-specify`, per
  `docs/roadmap.md`'s next row after 4a.
  **Check**: `docs/status.md`'s "Where we are" list has a new 4a bullet; its "Next step" line names
  feature 4b.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No tasks — nothing to initialize.
- **Foundational (Phase 2)**: No dependency on Setup (there is none). BLOCKS all three user
  stories: neither `test_gateway_token.py` nor `test_api_auth.py` has a new claim to test against
  until T001 exists, and T004 must land before any story work, so the suite is never left broken
  mid-feature.
- **User Story 1 (Phase 3)**: Depends on Foundational completion. No dependency on US2 or US3.
- **User Story 2 (Phase 4)**: Depends on Foundational completion. No dependency on US1 or US3 — but
  T005–T012 (US1/US2) all edit `test_gateway_token.py`, so in practice they are written one after
  another, not concurrently; same for T013–T014 (US2) and T004 (Foundational) in
  `test_api_auth.py`.
- **User Story 3 (Phase 5)**: Depends on Foundational completion for `TokenResult`'s shape (T018
  reads `caller.user_name`/`.language`, which only exist after T001). No dependency on US1's or
  US2's own tests. T015 (state.py) before T016 (its test) and before T017 (chat_service.py, which
  constructs `AgentState` with the new fields); T017 before T018 (chat.py calls `run_chat` with
  the new parameters); T018 before T019, T020 and T021 (all three exercise the real route).
- **Polish (Phase 6)**: Depends on Phases 3, 4 and 5 all being complete (T022 counts tests from all
  three; T026 describes the whole feature using T022's and T023's results).

### Within Foundational

- T001 (`token.py`) before T004 (the two assertions it changes the shape of).
- T003 (`conftest.py`) has no code dependency on T001 — it only adds claims to a dict `jwt.encode`
  signs, never imports `TokenResult` — so it may be written in parallel with T001.
- T002 (`auth.py` comment) has no code dependency on T001 either, but its *content* describes
  T001's result, so it is written after T001 even though nothing would break if it were not.

### Within Each User Story

- T005, T006 (US1) and T007–T012 (US2) all add functions to `test_gateway_token.py`; listed in
  story order but could be written in any order, since each builds its own standalone token.
- T013, T014 (US2) add functions to `test_api_auth.py`, alongside T004's edit (Foundational) to
  the same file — written one after another.
- T019, T020, T021 (US3) all edit `test_chat_route.py`, written one after another.

### Parallel Opportunities

- T003 can run in parallel with T001 (Foundational) — different files, no code dependency.
- T024, T025, T026 (Polish) can run in parallel with each other — three different files — once
  T022 and T023 have produced the results T026 describes.

---

## Parallel Example

```bash
# Once T001 is underway, in parallel:
Task: "Add name/language parameters to build_valid_token() in backend/tests/conftest.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2: Foundational (T001–T004) — `read_token()` now requires `name` and validates
   `language`; the full suite is green again.
2. Complete Phase 3: User Story 1 (T005–T006).
3. **STOP and VALIDATE**: run `uv run pytest tests/test_gateway_token.py -v` — the new identity
   (name, language) is proved to reach a successful token read. This alone already satisfies the
   roadmap's "a valid token gives user id, name, role and language" half of feature 4a's done-when.

### Incremental Delivery

1. Foundational → `name` is required, `language` is validated and defaulted; nothing proves either
   direction yet.
2. Add User Story 1 → the valid-token path (with and without a language claim) is proved.
3. Add User Story 2 → every new refusal (no name, empty name, non-string name, an unsupported-but-
   text language, a non-string language, and an empty-string language) is proved indistinguishable
   from a pre-existing one.
4. Add User Story 3 → the whole identity is proved to reach `AgentState`, a body's own attempt to
   set it is proved to have no effect, and the name is proved never to reach an INFO-level log.
5. Polish → the whole suite is confirmed together, the quickstart is walked by hand, and
   `docs/status.md` / `docs/roadmap.md` close out feature 4a.

## Notes

- [P] tasks = different files, no dependencies.
- [Story] label maps each task to US1, US2 or US3.
- No task in this feature adds a new package, a new setting, or a new layer (user input) —
  confirmed by the file list in plan.md's Project Structure: every edited file already existed.
- T001 is the one task that implements the whole claim-reading change at once, in Foundational
  rather than split across US1/US2/US3, because `read_token()`'s accept and refuse paths for
  `name`/`language` are not independently buildable in isolation — only the *tests* in Phases 3–4
  are cleanly separated by story.
- T015–T018 (US3) are the only tasks in this feature that touch code outside `gateway/` — they are
  still grouped under US3, not Foundational, because they are not required for US1 or US2's own
  tests to pass; only the state-propagation story needs them.
- T011, T012 and T021 were added after this feature's own `/speckit-analyze` pass flagged two
  coverage gaps before any code was written: the spec's Edge Cases named a non-string and an
  empty-string `language` as distinct invalid shapes, but only a wrong-but-text value (`"fr"`) had
  a task; and FR-009 (the name never reaches an INFO-level log) had no dedicated test at all, only
  the pre-existing message-text and token/secret/user-id leak tests from earlier features. Both are
  fixed here, before implementation.
