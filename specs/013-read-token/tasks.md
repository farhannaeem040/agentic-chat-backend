---

description: "Task list for feature 2a, Read a token"
---

# Tasks: Read a token

**Input**: Design documents from `/specs/013-read-token/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, quickstart.md

**Tests**: Requested explicitly by the feature's own spec (FR-009, SC-002, SC-003) and by the
user's own task request — every rejection case and the one valid case each get their own test.

**Organization**: Tasks are grouped by user story. Both stories are proved by the same one
function, `read_token` (there is no way to build "only the valid path" or "only the rejection
paths" separately — one function covers both), so building `backend/app/gateway/token.py` itself
sits in Foundational, and each story's phase holds only the tests that prove that story's half of
the behavior: US1 proves the valid case, US2 proves every rejection case.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 or US2)
- Every task names its exact file and its check.

---

## Phase 1: Setup

**Purpose**: Get the one new dependency in place and the new layer's folder on disk.

- [ ] T001 Add the new dependency: from `backend/`, run `uv add pyjwt`. This adds `pyjwt` to the
  `dependencies` list in `backend/pyproject.toml` and updates `backend/uv.lock`. No other package
  is added (spec Assumptions; plan.md Primary Dependencies).
  **Check**: `uv run python -c "import jwt; print(jwt.__name__)"` from `backend/` prints `jwt`
  with no error.

- [ ] T002 [P] Create the new layer's package folder: `backend/app/gateway/__init__.py`, empty
  except for one short comment line explaining the folder's purpose, e.g. `# gateway: the front
  door — reads a signed token into a user id and role. Nothing else may import this yet (feature
  2b wires it in).`
  **Check**: `uv run python -c "from app import gateway"` from `backend/` runs with no error.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Everything both user stories need before either one can be tested: the new setting,
the new layer's import rule, and the `read_token` function itself (research.md Decision 5;
data-model.md).

**⚠️ CRITICAL**: No user story test can be written until this phase is complete — there is nothing
for either story's tests to call yet.

- [ ] T003 In `backend/app/core/config.py`'s `Settings` class, add one new required field,
  `jwt_secret: SecretStr = Field(validation_alias="JWT_SECRET")` (no `default=`, matching
  `postgres_password`'s existing pattern exactly), with a comment on the field line and one on the
  line above it, e.g. `# jwt_secret = e.g. SecretStr("a-48-character-random-string"); required, so
  building Settings() without it raises an error naming JWT_SECRET`.
  **Check**: `uv run python -c "from app.core.config import Settings; Settings()"` from
  `backend/`, with `JWT_SECRET` unset and every other required env var set, raises a
  `pydantic_core.ValidationError` whose message names `JWT_SECRET`.

- [ ] T004 [P] In `backend/.env.example`, add one new line, `JWT_SECRET=`, directly under the
  existing `POSTGRES_HOST` block, with a comment above it reading, e.g.: `# JWT_SECRET: required,
  no default. The signing secret for login tokens (feature 2, Gateway). Generate your own with:
  python -c "import secrets; print(secrets.token_urlsafe(48))" — use at least 32 characters.`
  **Check**: `uv run pytest tests/test_settings_sync.py -v` from `backend/` passes (research.md
  Decision 6 — this test is generic and needs no edit of its own).

- [ ] T005 [P] In `backend/tests/conftest.py`, add one new line alongside the existing fake
  settings, before any test module import can run: `os.environ["JWT_SECRET"] =
  "test-jwt-secret-at-least-32-characters-long"  # JWT_SECRET = a fake, 44-character secret; real
  tokens in test_gateway_token.py are signed with this same value, never a real one`.
  **Check**: `uv run pytest -v` from `backend/` still collects and runs every existing test with
  no new failure (confirms `Settings()` now builds successfully everywhere a test imports
  `app.main` or `app.core.config`).

- [ ] T006 In `backend/tests/test_layer_rules.py`, add one new entry to `ALLOWED_TARGETS`:
  `"gateway": ["core"],  # gateway -> core` (comment matching the existing table's style exactly).
  Do **not** add `"gateway"` to `api`'s list — nothing outside `gateway/` itself may import it yet;
  that is feature 2b's job (plan.md Decision 2; spec FR-008).
  **Check**: `uv run pytest tests/test_layer_rules.py -v` from `backend/` — both existing tests in
  that file still pass unchanged.

- [ ] T007 [P] In `CLAUDE.md`'s "Folders (backend/app)" line, add `` `gateway/` the front door, reads
  the login token `` in the same comma-separated style as the other folders, positioned right
  after `` `api/` routes only `` (matching the request order in `docs/overview.md`: Gateway sits
  before Check input).
  **Check**: `CLAUDE.md`'s Folders line contains the text `` `gateway/` ``.

- [ ] T008 In a new file, `backend/app/gateway/token.py`, write the whole capability, with a
  comment on every line that does something and an example value (CLAUDE.md's style rule):
  - `class TokenRejected(Exception):` — one plain, empty exception class (data-model.md). A short
    module-level comment states it always carries the one fixed message `"token rejected"` and
    nothing else (spec FR-006, FR-007).
  - `@dataclass` `class TokenResult:` with two fields, `user_id: str` and `role: str`
    (data-model.md), each with a comment and an example value (e.g. `"cus_8812"`, `"customer"`).
  - `def read_token(token: str) -> TokenResult:` implementing the three stages from research.md
    Decision 5, each as a plain, commented `if`/`try` block — never one broad `except Exception`:
    1. **Before decoding**: `if not token:` (catches both `None` and `""`) →
       `raise TokenRejected("token rejected") from None`.
    2. **Decoding**: one `try:` around exactly one call, `jwt.decode(token,
       Settings().jwt_secret.get_secret_value(), algorithms=["HS256"], options={"require": ["exp",
       "sub", "role"]})`, with one `except jwt.InvalidTokenError:` clause that raises
       `TokenRejected("token rejected") from None` — this one clause covers every case verified by
       hand in research.md Decision 5 (expired, wrong signature, wrong/absent algorithm including
       an unsigned "none" token, and a missing `exp`/`sub`/`role` claim).
    3. **After decoding**: plain `if`/`isinstance` checks that `payload["sub"]` and
       `payload["role"]` are each a non-empty `str` (e.g. `if not isinstance(payload["sub"], str)
       or not payload["sub"]:` → raise the same way) — PyJWT itself never checks a claim's type,
       only whether the key exists (research.md Decision 5).
    4. Only once every check above has passed: `return TokenResult(user_id=payload["sub"],
       role=payload["role"])`.
  **Check**: `uv run python -c "from app.gateway.token import TokenRejected, TokenResult,
  read_token"` from `backend/` runs with no error.

**Checkpoint**: Foundational work is complete. `read_token` exists and is fully implemented; both
user stories' tests can now be written.

---

## Phase 3: User Story 1 - A genuine token is recognized (Priority: P1) 🎯 MVP

**Goal**: Prove that a correctly signed, complete, not-expired token is read into exactly the
right user id and role (spec FR-001, FR-002, FR-003; data-model.md).

**Independent Test**: Build a token, signed with the test `JWT_SECRET` from T005, for `sub =
"cus_8812"`, `role = "customer"`, not expired; call `read_token`; confirm it returns a
`TokenResult` with those exact values.

- [ ] T009 [US1] In a new file, `backend/tests/test_gateway_token.py`, write
  `test_valid_token_returns_user_id_and_role`: build a token with `jwt.encode({"sub": "cus_8812",
  "role": "customer", "exp": <now + 5 minutes, timezone-aware>}, "test-jwt-secret-at-least-32-characters-long",
  algorithm="HS256")` (the same fake secret T005 put in the environment — read it back via
  `Settings().jwt_secret.get_secret_value()` rather than repeating the literal string, so the test
  can never drift from what `conftest.py` actually sets); call `read_token(token)`; assert the
  result equals `TokenResult(user_id="cus_8812", role="customer")` — the project's own
  example customer and role (`docs/examples/refund_dispute.md`).
  **Check**: `uv run pytest tests/test_gateway_token.py::test_valid_token_returns_user_id_and_role -v`
  from `backend/` passes.

**Checkpoint**: User Story 1 is fully functional and independently testable.

---

## Phase 4: User Story 2 - Every kind of bad token is refused the same safe way (Priority: P2)

**Goal**: Prove every one of the twelve bad-token cases from spec FR-005 is refused with
`TokenRejected`, and that inspecting the error never reveals the token text or the secret (spec
FR-006, FR-007, SC-002, SC-003).

**Independent Test**: Attempt to read each of the twelve cases below in turn; confirm each raises
`TokenRejected`, and that `str(error)` is exactly `"token rejected"` — never the token, never the
secret — every time.

- [ ] T010 [US2] In `backend/tests/test_gateway_token.py`, write the three "not a real token at
  all" cases, each its own small test function, each asserting
  `pytest.raises(TokenRejected)` and then `str(excinfo.value) == "token rejected"`:
  - `test_missing_token_is_rejected`: `read_token(None)`.
  - `test_empty_token_is_rejected`: `read_token("")`.
  - `test_malformed_token_is_rejected`: `read_token("not-a-jwt-at-all")`.
  **Check**: `uv run pytest tests/test_gateway_token.py -k "missing_token or empty_token or
  malformed_token" -v` from `backend/` — all three pass.

- [ ] T011 [US2] In `backend/tests/test_gateway_token.py`, write the three signing/algorithm
  cases, building each token with the same fake secret as T009 (via `Settings()`, never a repeated
  literal), each asserting the same `TokenRejected` / `"token rejected"` shape as T010:
  - `test_wrong_secret_is_rejected`: a token with a valid shape (`sub`, `role`, future `exp`),
    signed with a *different* string than the configured secret, e.g. `"a-completely-different-secret"`.
  - `test_unsigned_token_is_rejected`: `jwt.encode({...}, key=None, algorithm="none")` — the
    classic "alg: none" attack (confirmed by hand in research.md Decision 5 to raise
    `jwt.InvalidAlgorithmError`, a subclass of `jwt.InvalidTokenError`).
  - `test_wrong_algorithm_is_rejected`: the same valid shape, signed with `algorithm="HS512"`
    instead of `"HS256"`, using the correct secret (confirmed by hand to raise
    `jwt.InvalidAlgorithmError`, since `algorithms=["HS256"]` is the only one `read_token` accepts).
  **Check**: `uv run pytest tests/test_gateway_token.py -k "wrong_secret or unsigned_token or
  wrong_algorithm" -v` from `backend/` — all three pass.

- [ ] T012 [US2] In `backend/tests/test_gateway_token.py`, write the six claim-shape cases, each
  built from the same valid base payload (`sub="cus_8812"`, `role="customer"`, a future `exp`)
  with exactly one field removed or changed, each asserting the same `TokenRejected` /
  `"token rejected"` shape as T010:
  - `test_expired_token_is_rejected`: `exp` set to 5 minutes in the past.
  - `test_token_with_no_exp_is_rejected`: `exp` left out of the payload entirely (confirmed by
    hand in research.md Decision 5 to raise `jwt.MissingRequiredClaimError("exp")`).
  - `test_token_with_no_sub_is_rejected`: `sub` left out of the payload entirely.
  - `test_token_with_no_role_is_rejected`: `role` left out of the payload entirely (confirmed by
    hand to raise `jwt.MissingRequiredClaimError("role")`).
  - `test_token_with_numeric_sub_is_rejected`: `sub` set to `8812` (a number, not a string) —
    this one passes `jwt.decode` itself (PyJWT does not check claim types) and is caught only by
    `read_token`'s own stage-3 `isinstance` check.
  - `test_token_with_empty_role_is_rejected`: `role` set to `""` — passes `jwt.decode`'s own
    `require` check (the key is present) and is caught only by stage 3's non-empty check.
  **Check**: `uv run pytest tests/test_gateway_token.py -k "expired_token or no_exp or no_sub or
  no_role or numeric_sub or empty_role" -v` from `backend/` — all six pass.

- [ ] T013 [US2] Run the whole new test file together: `uv run pytest
  tests/test_gateway_token.py -v` from `backend/`. Confirm the one valid-case test (T009) and all
  twelve rejection-case tests (T010–T012) pass — thirteen tests in total, matching the spec's
  Success Criteria SC-001 through SC-003 exactly.
  **Check**: `uv run pytest tests/test_gateway_token.py -v` reports 13 passed, 0 failed.

**Checkpoint**: User Story 2 is fully functional and independently testable, alongside User Story
1 — every case from spec FR-005 is proved refused, and FR-007's no-leak guarantee is proved by
every one of the thirteen tests, not just asserted.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the whole feature together, and close out the slice's own documentation.

- [ ] T014 Run the project's full offline test suite: `uv run pytest` from `backend/`. Report the
  total pass count. Confirm it equals the count reported at the end of feature 1e, plus exactly
  13 (T009's one test plus T010–T012's twelve tests) — no existing test's behavior changed.
  **Check**: `uv run pytest` from `backend/` reports all tests passing, with exactly 13 more tests
  than before this feature.

- [ ] T015 Walk through `specs/013-read-token/quickstart.md` by hand, steps 1 through 5 (step 6 is
  optional/manual), and report what was seen for each step (quote the actual command output, not
  just "it worked").
  **Check**: all five required quickstart steps behave exactly as quickstart.md describes.

- [ ] T016 [P] Update `docs/status.md`: add one new bullet under "Where we are" for "Feature 2a,
  Read a token, is done," describing the new `JWT_SECRET` setting, the new `gateway/` layer and
  `read_token`/`TokenResult`/`TokenRejected`, and that nothing outside `gateway/` calls it yet
  (feature 2b does that next). Change the "Next step" line to `"1. Start feature 2b (Protect the
  chat route) with /speckit-specify."` (per `docs/roadmap.md`'s next row after 2a).
  **Check**: `docs/status.md`'s "Where we are" list has a new 2a bullet; its "Next step" line
  names feature 2b.

- [ ] T017 [P] Update `docs/roadmap.md`: change the `2a` row's **Status** column from `not started`
  to `done`.
  **Check**: the `2a` row in `docs/roadmap.md`'s table reads `done` in its last column.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately.
- **Foundational (Phase 2)**: Depends on Setup (T001's `pyjwt` and T002's folder must exist first)
  — BLOCKS both user stories: neither story's test file can import `read_token` until T008 exists.
- **User Story 1 (Phase 3)**: Depends on Foundational completion. No dependency on User Story 2.
- **User Story 2 (Phase 4)**: Depends on Foundational completion. No dependency on User Story 1 —
  but both stories' tasks edit the same new file, `backend/tests/test_gateway_token.py`, so in
  practice they run one after the other, not concurrently, regardless of priority order.
- **Polish (Phase 5)**: Depends on both Phase 3 and Phase 4 being complete (T014 counts tests from
  both; T016 describes the whole feature).

### Within Foundational

- T003 (the `Settings` field) before T008 (`read_token` reads `Settings().jwt_secret`).
- T005 (fake secret in `conftest.py`) before T008 can be exercised by any test, though T008 itself
  does not import `conftest.py` — only T009–T012 (the tests) depend on T005 directly.
- T004, T006, T007 have no order dependency on each other or on T003/T005/T008 — four different
  files.

### Within Each User Story

- T009 (US1) depends only on Foundational (T008 must exist).
- T010, T011, T012 (US2) each depend only on Foundational (T008 must exist); they are listed in
  this order for readability (grouped by kind of failure) but could be written in any order.
- T013 depends on T009–T012 all being written first (it runs the whole file together).

### Parallel Opportunities

- T002 (Phase 1) can run in parallel with nothing else in Phase 1 — T001 must finish first so
  `uv add pyjwt` has already touched `pyproject.toml`/`uv.lock` before anything else edits it.
- T004, T006, T007 (Phase 2) can all run in parallel with each other and with T003/T005 — five
  different files.
- Phase 3 (T009) and Phase 4 (T010–T012) touch the same file (`test_gateway_token.py`), so they
  are written sequentially even though neither depends on the other's result.
- T016 and T017 (Phase 5) can run in parallel with each other — different files — once T014 and
  T015 have produced the numbers/observations they describe.

---

## Parallel Example

```bash
# Once Phase 2's T003 and T005 are both done, in parallel:
Task: "Add JWT_SECRET= to backend/.env.example with its generation comment"
Task: "Add gateway: [core] to ALLOWED_TARGETS in test_layer_rules.py"
Task: "Add gateway/ to CLAUDE.md's Folders line"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T002).
2. Complete Phase 2: Foundational (T003–T008) — `read_token` fully exists.
3. Complete Phase 3: User Story 1 (T009).
4. **STOP and VALIDATE**: run `uv run pytest tests/test_gateway_token.py -v` — the one valid-case
   test passes. This alone already proves the Gateway can recognize a genuine token (GW-1).

### Incremental Delivery

1. Setup + Foundational → the capability exists, nothing can test it refuse badly yet.
2. Add User Story 1 → the happy path is proved, independently.
3. Add User Story 2 → every refusal is proved safe, independently — GW-1 and the refusal part of
   GW-2 are both now proved.
4. Polish → the whole suite is confirmed together, and `docs/status.md` / `docs/roadmap.md` close
   out feature 2a.

## Notes

- [P] tasks = different files, no dependencies.
- [Story] label maps each task to US1 or US2.
- No task in this feature adds, changes, or touches a route, middleware, HTTP response, rate
  limiting, or the chat service's placeholder user id (spec FR-008) — confirmed by the file list
  above: every edited or created file is under `backend/app/gateway/`, `backend/app/core/`,
  `backend/tests/`, `backend/.env.example`, `backend/pyproject.toml`, `backend/.env`, `CLAUDE.md`,
  or `docs/`.
- T008 is the one task that implements all of `read_token` at once, in Foundational rather than
  split across US1/US2, because the function's three stages are not independently buildable or
  testable in isolation — only the *tests* in Phase 3 and Phase 4 can be cleanly separated by
  story.
