---

description: "Task list for feature 2c, Rate limit"
---

# Tasks: Rate limit

**Input**: Design documents from `/specs/015-rate-limit/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/chat-endpoint-429.md, quickstart.md

**Tests**: Requested explicitly by the feature's own spec (FR-001 through FR-010; SC-001 through
SC-008) and by this project's established pattern for every Gateway feature so far — every user
story below is proved by a test, not just by reading the code.

**Organization**: Tasks are grouped by user story. All three stories are proved by the same one
change — the `RateLimiter` class, the one module-level `limiter`, and the one
`enforce_rate_limit` dependency — which cannot be built in pieces per story (there is no way to
wire "only the allow path" without the refuse path living in the same `check()` method). That whole
change sits in Foundational. Each story's own phase then holds only the tests that prove that
story's particular behavior — split between `test_rate_limit.py` (the class alone, no HTTP) and
`test_chat_route.py` (the real route, end to end), exactly as quickstart.md's own two-part
structure already shows.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2 or US3)
- Every task names its exact file and its check.

---

## Phase 1: Setup

**Purpose**: The one new, non-secret setting, in both places the project's settings-sync rule
requires.

- [ ] T001 In `backend/app/core/config.py`'s `Settings` class, add one new field:
  `rate_limit_per_minute: int = Field(default=20, ge=1, validation_alias=
  "RATE_LIMIT_PER_MINUTE")`, with a comment on the field line and one above it, e.g.
  `# rate_limit_per_minute = e.g. 20; optional (default 20), and ge=1 means Settings() raises if
  it is ever set to 0 or less`. Unlike `jwt_secret`/`postgres_password`, this is not a `SecretStr`
  — its value may be shown anywhere (spec FR-010, Assumptions).
  **Check**: `uv run python -c "from app.core.config import Settings; import os;
  os.environ['RATE_LIMIT_PER_MINUTE']='0'"` followed by building `Settings()` (with every other
  required var set) raises a `pydantic_core.ValidationError` naming `RATE_LIMIT_PER_MINUTE`; with
  `RATE_LIMIT_PER_MINUTE` unset entirely, `Settings().rate_limit_per_minute == 20`.

- [ ] T002 [P] In `backend/.env.example`, add one new line, `RATE_LIMIT_PER_MINUTE=20`, directly
  under the `JWT_SECRET=` line, with a comment above it reading, e.g.: `# RATE_LIMIT_PER_MINUTE:
  how many chat requests one caller may make per minute (feature 2, Gateway). Default is 20,
  minimum is 1. Not a secret.`
  **Check**: `uv run pytest tests/test_settings_sync.py -v` from `backend/` passes (this test is
  generic and needs no edit of its own, the same way it needed none for `JWT_SECRET`).

- [ ] T003 [P] In the developer's own `backend/.env`, add the line `RATE_LIMIT_PER_MINUTE=20` —
  unlike `JWT_SECRET`, this value is not a secret and may be written directly and shown.
  **Check**: `backend/.env` contains the line `RATE_LIMIT_PER_MINUTE=20`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The whole rate-limiting mechanism, landed together — nothing in any user story's
phase can be tested before this.

**⚠️ CRITICAL**: No user story test can be written until this phase is complete — before it,
neither `test_rate_limit.py` nor any new `test_chat_route.py` test has anything to call.

- [ ] T004 In a new file, `backend/app/gateway/rate_limit.py`, write the whole capability, with a
  header comment in this project's required shape and a comment on every line that does something,
  with an example value:
  - `import math`, `import threading`, `import time` (standard library only — plan.md Primary
    Dependencies).
  - `from app.core.config import Settings` (`gateway` may import `core` only — unchanged rule).
  - `class RateLimiter:` with `__init__(self, max_per_minute: int, clock: Callable[[], float] =
    time.monotonic)`: stores `max_per_minute`, `clock` as `self._clock`, one
    `threading.Lock()` as `self._lock`, and one empty `dict[str, list[float]]` as
    `self._requests` (data-model.md).
  - `def check(self, user_id: str) -> int | None:` implementing, inside `with self._lock:`:
    1. `now = self._clock()`.
    2. **Sweep every user**, not only `user_id` (research.md Decision 7): loop over
       `list(self._requests.keys())` (a snapshot copy of the keys, never `self._requests` itself,
       because deleting a key while looping over the same dict raises `RuntimeError: dictionary
       changed size during iteration`). For each key, build `kept` with a plain `for` loop and an
       `if`, appending each timestamp `t` where `t > now - 60` to a new empty list (no list or
       dict comprehension, per CLAUDE.md's Simple And Readable rule). If `kept` is empty, delete
       the key entirely; otherwise write `kept` back.
    3. Read `user_id`'s own (already-swept) list — empty list if the key is absent.
    4. If `len(that list) < self.max_per_minute`: append `now` to it, write it back into
       `self._requests[user_id]`, and `return None` (allowed; spec FR-001, FR-003 — the request is
       recorded only on this path).
    5. Otherwise (refused; **do not** append anything — spec FR-002, FR-003): compute
       `oldest = that list[0]` (the list is built in append order, so the first entry is the
       oldest still inside the window); `wait = math.ceil(oldest + 60 - now)`; `return
       max(1, wait)` (research.md Decision 5 — never less than one whole second).
  - `limiter = RateLimiter(Settings().rate_limit_per_minute)` — the one module-level instance,
    built once at import time, using the real clock default (data-model.md's lifecycle note).
  **Check**: `uv run python -c "from app.gateway.rate_limit import RateLimiter, limiter"` from
  `backend/` runs with no error.

- [ ] T005 In `backend/app/api/auth.py`, add one new dependency, beside `get_current_caller`
  (research.md Decision 2), with a comment on every line that does something:
  - `from app.gateway.rate_limit import limiter` (new import, alongside the existing
    `app.gateway.token` one).
  - `def enforce_rate_limit(caller: TokenResult = Depends(get_current_caller)) -> TokenResult:` —
    depending on `get_current_caller` guarantees this only ever runs for an already-verified caller
    (research.md Decision 1), and that a 401 always wins over a 429.
  - `wait_seconds = limiter.check(caller.user_id)` — note: this call itself is what records an
    allowed request (T004's step 4), so a request that passes this dependency but later fails body
    validation still counts (spec FR-008) with no extra code needed here.
  - `if wait_seconds is not None: raise HTTPException(status_code=429, detail="Too many requests",
    headers={"Retry-After": str(wait_seconds)}) from None` (data-model.md's "Rate-limit refusal"
    shape; `from None` matches every other refusal raise in this file).
  - `return caller` — passed through unchanged on the allowed path (data-model.md's relationship
    diagram).
  **Check**: `uv run python -c "from app.api.auth import enforce_rate_limit"` from `backend/` runs
  with no error.

- [ ] T006 In `backend/app/api/chat.py`: change the import from `app.api.auth` to bring in
  `enforce_rate_limit` instead of `get_current_caller`, and change `post_chat`'s one dependency
  parameter from `Depends(get_current_caller)` to `Depends(enforce_rate_limit)` (the return type is
  still `TokenResult`, unchanged — `enforce_rate_limit` passes it straight through). Update the
  route's header comment: the workflow now also mentions the rate-limit check and the new 429
  case; the Returns line gains the 429 case (contracts/chat-endpoint-429.md).
  **Check**: `uv run python -c "from app.api.chat import router"` from `backend/` runs with no
  error.

- [ ] T007 In `backend/tests/conftest.py`, add one new `@pytest.fixture(autouse=True)` function,
  placed after the existing module-level `os.environ[...]` lines and `build_valid_token`, e.g.:
  ```python
  @pytest.fixture(autouse=True)
  def reset_rate_limiter():
      from app.gateway.rate_limit import limiter
      limiter._requests.clear()
      yield
  ```
  with a comment explaining why (research.md Decision 4 — the shared `limiter` lives for the whole
  test session, and several existing tests already send chat requests as `cus_8812`; without this,
  their combined count would eventually exceed `RATE_LIMIT_PER_MINUTE` and fail with 429 for a
  reason unrelated to what each test checks). Add the one new import this needs (`pytest`).
  **Check**: `uv run pytest -q` from `backend/` still reports the same 90 tests passing as before
  this feature (nothing yet relies on the reset; this proves it does not itself break anything).

**Checkpoint**: Foundational work is complete. The chat route now enforces a per-caller rate
limit; every user story's own tests can now be written.

---

## Phase 3: User Story 1 - A user working normally is never interrupted (Priority: P1) 🎯 MVP

**Goal**: Prove that requests within the configured limit succeed exactly as before this feature
(spec FR-001; SC-001).

**Independent Test**: Send the configured number of requests (default 20) from one verified caller
within one minute, and confirm every one succeeds.

- [ ] T008 [US1] In a new file, `backend/tests/test_rate_limit.py`, write
  `test_requests_within_limit_are_allowed`: build `fake_now = [0.0]` and `clock = lambda:
  fake_now[0]`; construct `limiter = RateLimiter(max_per_minute=3, clock=clock)` (a fresh, private
  instance — never the shared module-level one, so this test needs no reset fixture to matter);
  call `limiter.check("cus_8812")` three times without advancing `fake_now`; assert all three
  calls return `None`.
  **Check**: `uv run pytest tests/test_rate_limit.py::test_requests_within_limit_are_allowed -v`
  from `backend/` passes.

- [ ] T009 [US1] In `backend/tests/test_chat_route.py`, write
  `test_default_limit_of_requests_all_succeed`: send the refund-dispute message with `AUTH_HEADER`
  (the default `cus_8812` token) to `/api/v1/chat` exactly `20` times in a plain `for` loop (the
  real, unfaked shared `limiter`'s default `RATE_LIMIT_PER_MINUTE`, per T001); assert every one of
  the 20 responses has `status_code == 200`.
  **Check**: `uv run pytest tests/test_chat_route.py::test_default_limit_of_requests_all_succeed -v`
  from `backend/` passes.

**Checkpoint**: User Story 1 is fully functional and independently testable.

---

## Phase 4: User Story 2 - A user who sends too many requests too quickly is told to slow down, and only that user (Priority: P2)

**Goal**: Prove the refusal itself — correct wait time, never recorded, isolated to one caller,
never leaking anything sensitive, and the 401-doesn't-count / 422-does-count distinction (spec
FR-002 through FR-004, FR-007, FR-008; SC-002, SC-003, SC-005, SC-006).

**Independent Test**: Send one more request than the limit allows from one caller; confirm it is
refused with a wait time, a different caller is unaffected, and the refusal itself was never
counted.

- [ ] T010 [US2] In `backend/tests/test_rate_limit.py`, write
  `test_request_over_limit_is_refused_with_wait_time`: `limiter = RateLimiter(max_per_minute=3,
  clock=lambda: 0.0)`; call `check("cus_8812")` three times (all `None`); call it a fourth time and
  assert the result equals `60` exactly (`math.ceil(0 + 60 - 0)`, research.md Decision 5).
  **Check**: `uv run pytest tests/test_rate_limit.py::test_request_over_limit_is_refused_with_wait_time -v`
  from `backend/` passes.

- [ ] T011 [US2] In `backend/tests/test_rate_limit.py`, write
  `test_refusal_does_not_record_a_request` — the precise, distinguishing test from research.md:
  build `fake_now = [0.0]`, `clock = lambda: fake_now[0]`,
  `limiter = RateLimiter(max_per_minute=2, clock=clock)`; call `check("cus_8812")` at `fake_now[0]
  = 0.0` (allowed), then at `fake_now[0] = 10.0` (allowed — two genuine requests recorded, at `t=0`
  and `t=10`), then at `fake_now[0] = 20.0` (refused — this is the call that must **not** be
  recorded). Set `fake_now[0] = 61.0` and call `check("cus_8812")` once more: assert the result is
  `None` (allowed). Explain in a comment why this proves non-recording: only the two genuine
  requests (`t=0`, `t=10`) exist, so by `t=61` only `t=0` has aged out of the 60-second window,
  leaving one (`t=10`) — one is below the limit of two, so the caller is allowed. If the refusal at
  `t=20` had wrongly been recorded, three timestamps would exist (`0, 10, 20`); by `t=61` only `t=0`
  ages out, leaving two (`10, 20`) — still at the limit, so the caller would wrongly be refused
  again. The test's assertion (`None`, i.e. allowed) only holds if the refusal was never recorded.
  **Check**: `uv run pytest tests/test_rate_limit.py::test_refusal_does_not_record_a_request -v`
  from `backend/` passes.

- [ ] T012 [US2] In `backend/tests/test_rate_limit.py`, write
  `test_different_user_is_not_affected`: `limiter = RateLimiter(max_per_minute=1, clock=lambda:
  0.0)`; call `check("cus_8812")` (allowed), then `check("cus_8812")` again (refused); call
  `check("cus_9999")` and assert it returns `None` — a different user id is never affected by
  another's own count.
  **Check**: `uv run pytest tests/test_rate_limit.py::test_different_user_is_not_affected -v` from
  `backend/` passes.

- [ ] T013 [US2] In `backend/tests/test_chat_route.py`, write
  `test_21st_request_is_refused_with_429_and_retry_after`: send 20 requests with `AUTH_HEADER`
  (all succeed, same as T009); send a 21st; assert `status_code == 429`,
  `response.json() == {"detail": "Too many requests"}`, and `"Retry-After" in response.headers`
  with an integer value `>= 1` (contracts/chat-endpoint-429.md); also assert
  `response.headers["X-Request-ID"] != ""` (FR-005: the request id is on a 429 too).
  **Check**: `uv run pytest tests/test_chat_route.py::test_21st_request_is_refused_with_429_and_retry_after -v`
  from `backend/` passes.

- [ ] T014 [US2] In `backend/tests/test_chat_route.py`, write
  `test_different_user_not_affected_by_rate_limit`: send 20 requests with `AUTH_HEADER` (`cus_8812`
  exhausts their limit); send one more request using a token for a different `sub` (e.g.
  `build_valid_token(sub="cus_9999")`); assert that one succeeds with `status_code == 200`.
  **Check**: `uv run pytest tests/test_chat_route.py::test_different_user_not_affected_by_rate_limit -v`
  from `backend/` passes.

- [ ] T015 [US2] In `backend/tests/test_chat_route.py`, write
  `test_401_does_not_count_toward_limit`: send 25 requests with **no** `Authorization` header at
  all (each gets `401`, more than `RATE_LIMIT_PER_MINUTE`); then send one request with a valid
  token for `cus_8812`; assert it succeeds with `status_code == 200` — no number of 401s ever
  affects any caller's own count (spec FR-007).
  **Check**: `uv run pytest tests/test_chat_route.py::test_401_does_not_count_toward_limit -v`
  from `backend/` passes.

- [ ] T016 [US2] In `backend/tests/test_chat_route.py`, write `test_422_counts_toward_limit`: send
  20 requests with `AUTH_HEADER` and an invalid body (e.g. `json={"message": ""}`, each gets
  `422`); send a 21st request with `AUTH_HEADER` and a **valid** body; assert it is refused with
  `status_code == 429`, not `200` — proving the 20 preceding `422`s each still counted (spec
  FR-008).
  **Check**: `uv run pytest tests/test_chat_route.py::test_422_counts_toward_limit -v` from
  `backend/` passes.

- [ ] T017 [US2] In `backend/tests/test_chat_route.py`, write
  `test_429_body_and_headers_never_contain_sensitive_values(caplog)`: exhaust `cus_8812`'s limit
  (20 requests with `AUTH_HEADER`), `caplog.set_level(logging.DEBUG)`, then send the 21st; assert
  the `429` response's full text, and `caplog.text`, contain neither the literal token string used
  in `AUTH_HEADER`, the fake `JWT_SECRET` value, nor the literal string `"cus_8812"` (spec FR-004,
  SC-005).
  **Check**: `uv run pytest tests/test_chat_route.py::test_429_body_and_headers_never_contain_sensitive_values -v`
  from `backend/` passes.

**Checkpoint**: User Story 2 is fully functional and independently testable, alongside User Story
1 — every refusal is correct, isolated, uncounted, and safe, and the 401/422 counting distinction
holds.

---

## Phase 5: User Story 3 - A limited caller can resume once enough time has passed (Priority: P3)

**Goal**: Prove the limit is temporary, not a lockout, and that memory does not grow forever for an
abandoned caller (spec FR-001 Edge Cases; SC-004).

**Independent Test**: Exhaust a caller's limit, let the full window elapse, and confirm that same
caller's next request succeeds.

- [ ] T018 [US3] In `backend/tests/test_rate_limit.py`, write
  `test_user_is_allowed_again_after_window_passes`: `fake_now = [0.0]`, `clock = lambda:
  fake_now[0]`, `limiter = RateLimiter(max_per_minute=1, clock=clock)`; call `check("cus_8812")`
  (allowed), then again (refused); set `fake_now[0] = 60.0` (the oldest request, at `t=0`, is now
  exactly at the boundary — `0 > 60 - 60` is `0 > 0`, false, so it is pruned); call
  `check("cus_8812")` once more and assert it returns `None`.
  **Check**: `uv run pytest tests/test_rate_limit.py::test_user_is_allowed_again_after_window_passes -v`
  from `backend/` passes.

- [ ] T019 [US3] In `backend/tests/test_rate_limit.py`, write
  `test_stale_user_entry_is_removed_from_memory`: `fake_now = [0.0]`, `clock = lambda:
  fake_now[0]`, `limiter = RateLimiter(max_per_minute=1, clock=clock)`; call
  `check("cus_8812")` (allowed; `limiter._requests` now has a `"cus_8812"` key); set `fake_now[0] =
  100.0` (well past the window, with no further request from `cus_8812`); call
  `check("cus_9999")` (a **different** user — research.md Decision 7's point: cleanup is triggered
  by any call, not only the stale user's own); assert `"cus_8812" not in limiter._requests`
  afterward.
  **Check**: `uv run pytest tests/test_rate_limit.py::test_stale_user_entry_is_removed_from_memory -v`
  from `backend/` passes.

- [ ] T020 [US3] In `backend/tests/test_chat_route.py`, write
  `test_user_allowed_again_after_window_passes_through_route(monkeypatch)`: import the shared
  `limiter` from `app.gateway.rate_limit`; `fake_now = [0.0]`;
  `monkeypatch.setattr(limiter, "_clock", lambda: fake_now[0])`; send 20 requests with
  `AUTH_HEADER` (all `200`, at `fake_now[0] == 0.0`); send a 21st and assert `429`; set
  `fake_now[0] = 61.0`; send one more request with `AUTH_HEADER` and assert `status_code == 200`.
  **Check**: `uv run pytest tests/test_chat_route.py::test_user_allowed_again_after_window_passes_through_route -v`
  from `backend/` passes.

**Checkpoint**: All three user stories are independently functional — `uv run pytest
tests/test_rate_limit.py tests/test_chat_route.py -v` passes as one combined run.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Confirm the whole feature together, and close out the slice's own documentation.

- [ ] T021 Confirm `GET /healthz` and `GET /readyz` are still never subject to the rate limit (spec
  FR-009) — no code change and no new test; neither route was given the new dependency.
  **Check**: `uv run pytest tests/test_health.py tests/test_ready.py -v` from `backend/` — both
  existing tests still pass unchanged.

- [ ] T022 Run the project's full offline test suite: `uv run pytest` from `backend/`. Report the
  total pass count. Confirm it equals 90 (the count at the end of feature 2b) plus exactly 13 new
  tests (6 in `test_rate_limit.py` from T008/T010–T012/T018–T019, plus 7 in `test_chat_route.py`
  from T009/T013–T017/T020) — 103 in total, with no existing test's behavior changed.
  **Check**: `uv run pytest` from `backend/` reports 103 passed, 0 failed.

- [ ] T023 Walk through `specs/015-rate-limit/quickstart.md` by hand, steps 1 through 5 (step 6 is
  optional/manual), and report what was seen for each step (quote the actual command output, not
  just "it worked").
  **Check**: all five required quickstart steps behave exactly as quickstart.md describes.

- [ ] T024 [P] Update `docs/status.md`: add one new bullet under "Where we are" for "Feature 2c,
  Rate limit, is done, closing slice 2 (Gateway)," describing the new `RATE_LIMIT_PER_MINUTE`
  setting (default 20, not a secret), the new `RateLimiter` class and its one module-level
  `limiter` in `backend/app/gateway/rate_limit.py` (full-dict sweep on every call, so an abandoned
  caller's own entry is eventually cleaned up too), the new `enforce_rate_limit` dependency beside
  `get_current_caller` in `backend/app/api/auth.py`, and the autouse `conftest.py` fixture that
  resets it before every test. Change the "Next step" line to `"1. Start feature 3 (Check input)
  with /speckit-specify."` (per `docs/roadmap.md`'s next row after 2c).
  **Check**: `docs/status.md`'s "Where we are" list has a new 2c bullet; its "Next step" line
  names feature 3.

- [ ] T025 [P] Update `docs/roadmap.md`: change the `2c` row's **Status** column from `not started`
  to `done`.
  **Check**: the `2c` row in `docs/roadmap.md`'s table reads `done` in its last column.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately.
- **Foundational (Phase 2)**: Depends on Setup (T004's module-level `limiter` reads the setting
  T001 adds). BLOCKS all three user stories: neither test file can import anything meaningful
  until T004–T006 exist, and T007's fixture must exist before any story test that exhausts a
  shared limit runs, or later, unrelated tests would start failing.
- **User Story 1 (Phase 3)**: Depends on Foundational completion. No dependency on US2 or US3.
- **User Story 2 (Phase 4)**: Depends on Foundational completion. No dependency on US1 or US3 —
  but T013–T017 (US2) and T009 (US1) all edit `test_chat_route.py`, so in practice they are written
  one after the other, not concurrently.
- **User Story 3 (Phase 5)**: Depends on Foundational completion. No dependency on US1 or US2's own
  tests — but T020 also edits `test_chat_route.py`, same file-ordering note as above.
- **Polish (Phase 6)**: Depends on Phases 3, 4 and 5 all being complete (T022 counts tests from
  all three; T024 describes the whole feature).

### Within Foundational

- T004 (`RateLimiter` + `limiter`) before T005 (`enforce_rate_limit` imports `limiter`).
- T005 before T006 (the route imports `enforce_rate_limit`, which must already exist).
- T001 before T004 (the module-level `limiter` reads `Settings().rate_limit_per_minute`, which must
  already exist as a field).
- T007 has no strict ordering dependency on T004–T006 themselves (it only imports `limiter`, which
  must exist — so T004 before T007), but logically closes out Foundational since no story test
  should run without it.

### Within Each User Story

- T008 (US1), T010–T012 (US2), T018–T019 (US3) all add functions to `test_rate_limit.py`; listed
  in story order but could be written in any order, or together, since each builds its own private
  `RateLimiter` instance with no shared state between tests.
- T009 (US1), T013–T017 (US2) and T020 (US3) all edit `test_chat_route.py`, so they are written
  one after another, in the order listed, even though none depends on another's result.

### Parallel Opportunities

- T002 and T003 (Setup) can run in parallel with each other and with T001 — three different files.
- T008, T010, T011, T012, T018, T019 (all in `test_rate_limit.py`) are not marked `[P]` against
  each other since they share one file, but none blocks another's own correctness.
- T024 and T025 (Polish) can run in parallel with each other — different files — once T022 and
  T023 have produced the numbers/observations they describe.

---

## Parallel Example

```bash
# Once Setup's T001 is done, in parallel:
Task: "Add RATE_LIMIT_PER_MINUTE=20 to backend/.env.example with its comment"
Task: "Add RATE_LIMIT_PER_MINUTE=20 to the developer's own backend/.env"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T003).
2. Complete Phase 2: Foundational (T004–T007) — the rate limit is fully wired in and the test
   suite is safe to run without spurious 429s.
3. Complete Phase 3: User Story 1 (T008–T009).
4. **STOP and VALIDATE**: run `uv run pytest tests/test_rate_limit.py tests/test_chat_route.py -v`
   — normal use within the limit is proved untouched. This alone already satisfies the safest half
   of GW-3: the limit exists and does not get in the way of ordinary use.

### Incremental Delivery

1. Setup + Foundational → the limit exists; nothing proves the refusal or the resume-after-window
   behavior yet.
2. Add User Story 1 → normal use is proved untouched.
3. Add User Story 2 → the refusal itself — wait time, non-recording, isolation, no-leak, and the
   401/422 counting distinction — is fully proved.
4. Add User Story 3 → the limit is proved temporary, not a lockout, and memory cleanup is proved.
5. Polish → the whole suite is confirmed together, and `docs/status.md` / `docs/roadmap.md` close
   out feature 2c, and slice 2 (Gateway) as a whole.

## Notes

- [P] tasks = different files, no dependencies.
- [Story] label maps each task to US1, US2 or US3.
- No task in this feature adds a shared/external store, the daily token budget, a per-IP limit, a
  new package, or a Docker change (spec FR-010) — confirmed by the file list above: every edited
  or created file is under `backend/app/gateway/`, `backend/app/api/`, `backend/app/core/`,
  `backend/tests/`, `backend/.env.example`, `backend/.env`, or `docs/`.
- T004 is the one task that implements all of `RateLimiter` at once, in Foundational rather than
  split across US1/US2/US3, because `check()`'s allow and refuse paths are not independently
  buildable or testable in isolation — only the *tests* in Phases 3–5 are cleanly separated by
  story.
- `RATE_LIMIT_PER_MINUTE` is the first setting in this project that is deliberately **not** a
  secret — T003 writes its real value directly and this file states that plainly, unlike the
  generated-and-never-shown treatment `JWT_SECRET` got in feature 2a.
