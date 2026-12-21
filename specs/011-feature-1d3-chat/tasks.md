---

description: "Task list for feature 1d3, Chat route"
---

# Tasks: Chat route

**Input**: Design documents from `/specs/011-feature-1d3-chat/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/chat-api.md, quickstart.md

**Tests**: Included — the feature description and plan.md explicitly ask for offline tests.

**Organization**: Tasks are grouped by user story (from spec.md), except for one shared logging
change in Phase 2 that both US1's service code and US3's tests depend on, placed first per the
user's own requested order.

All paths are relative to `backend/`. Run every `uv` command from `backend/`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)

---

## Phase 1: Setup

- [X] T001 Create the new services package: add an empty `app/services/__init__.py` (matching every
  other folder's empty `__init__.py`, e.g. `app/api/__init__.py`, `app/agent/__init__.py`).
  **Check**: `uv run python -c "import app.services"` runs with no error and no output.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The one place in the project allowed to log free text (research.md §5), and the level
switch that controls it (research.md §6), built before the service that calls it (US1) and before
the tests that prove its behavior (US3).

**⚠️ CRITICAL**: T006 (`chat_service.py`) calls `log_message_for_debug`, so this phase must finish
first.

- [X] T002 In `app/core/logging.py`, change `setup_logging`'s signature from `setup_logging(log_dir:
  str = "logs") -> None` to `setup_logging(log_dir: str = "logs", app_env: str = "prod") -> None`.
  Replace the unconditional `logger.setLevel(logging.INFO)` with: `logging.DEBUG` when `app_env` is
  `"local"` or `"test"` (e.g. `app_env="local"` → `logging.DEBUG`), otherwise `logging.INFO` (e.g.
  `app_env="prod"` → `logging.INFO`, the function's old, unconditional behavior, preserved as the
  default so every existing bare `setup_logging()` call keeps working unchanged). Comment the new
  line with an example value for each branch.
  **Check**: `uv run pytest tests/test_logging.py tests/test_log_file.py -q` — every existing test in
  both files still passes (neither file is edited by this task; this proves the default preserves old
  behavior).

- [X] T003 In `app/core/logging.py`, add `log_message_for_debug(message: str, app_env: str) -> None`.
  It returns immediately, writing nothing, when `app_env == "prod"` (e.g. `app_env="prod"` → no log
  line at all) — this check is the first thing the function does, before any logger call. Otherwise
  it writes `message` in full at `DEBUG` level through the existing `"app"` logger, with
  `request_id=""` (e.g. `app_env="local"`, `message="refund the extra payment for invoice
  INV-1043"` → one DEBUG line carrying that exact text). Add a comment stating: this is the only
  function in the project with a free-text parameter; why (research.md §5 — one place to audit, one
  place that already knows the environment rule); and that feature 3
  (`docs/nodes/03-check-input.md`'s "Follow up from feature 1d3" note) must move this call so it logs
  the masked text once card masking exists, not the raw text.
  **Check**: re-read the function and confirm the `app_env == "prod"` check is the function's first
  statement, before the logger is touched.

- [X] T004 In `backend/tests/test_logging.py`, add three tests: (1)
  `test_setup_logging_sets_debug_for_local_and_test_env` — call `setup_logging(app_env="local")`,
  assert `logging.getLogger("app").level == logging.DEBUG`; repeat for `app_env="test"`; then call
  `setup_logging(app_env="prod")` and assert the level is `logging.INFO`. (2)
  `test_log_message_for_debug_writes_full_text_outside_prod` — with `caplog.set_level(logging.DEBUG,
  logger="app")` active, call `log_message_for_debug("refund the extra payment for invoice
  INV-1043", app_env="local")` and assert that exact text appears exactly once in `caplog.text`. (3)
  `test_log_message_for_debug_never_writes_in_prod` — with the same `caplog.set_level(logging.DEBUG,
  logger="app")` still active (to prove the gate is the environment, not the level), call
  `log_message_for_debug("refund the extra payment for invoice INV-1043", app_env="prod")` and
  assert that text never appears in `caplog.text`.
  **Check**: `uv run pytest tests/test_logging.py -q` — all three new tests pass, and every
  pre-existing test in the file still passes.

**Checkpoint**: The logging gate exists and is proven correct on its own, independent of the route.

---

## Phase 3: User Story 1 - Send a message and get a reply (Priority: P1) 🎯 MVP

**Goal**: A caller can POST a message to `/api/v1/chat` and get back the fixed placeholder reply,
proving the route, the one service function, and the existing graph are wired together end to end.

**Independent Test**: Send the refund-dispute message to the endpoint and confirm a 200 reply
carrying `{"reply": "Not built yet"}` and an `X-Request-ID` header.

- [ ] T005 [P] [US1] Add `ChatRequest`, `ChatResponse`, and the route to `app/api/chat.py`.
  `ChatRequest.message: str` with `Field(min_length=1, max_length=4000)` — quoting data-model.md's
  constraints verbatim — and `model_config = ConfigDict(extra="forbid")`, so any field besides
  `message` (e.g. a caller-supplied `"user_id": "me"`) is rejected. `ChatResponse.reply: str`. A
  plain `def` route, `@router.post("/api/v1/chat")`, that calls only `run_chat(request.message)`
  from `app.services.chat_service` and returns `ChatResponse(reply=...)` — no other logic in the
  route body. Header comment at the top of the file: the full workflow, what it returns, a sample
  input (the refund message from `docs/examples/refund_dispute.md`: "I was charged twice for invoice
  INV-1043, please refund the extra payment."), and a sample output
  (`{"reply": "Not built yet"}`). Comment every line that does something, with an example value.
  **Check**: `uv run python -m py_compile app/api/chat.py` succeeds (this only checks syntax — the
  route's import of `app.services.chat_service` is not executed yet, since that module does not
  exist until T006); re-read the file and confirm `min_length=1`, `max_length=4000`, and
  `extra="forbid"` are all present.

- [ ] T006 [P] [US1] Add `app/services/chat_service.py`. At module level: `_compiled_graph =
  build_graph()` (from `app.agent.graph`), built once, when this module is first imported — not
  per request (FR-008). `run_chat(message: str) -> str`: reads `app_env = Settings().app_env` fresh
  on every call (research.md §4 — a fresh `Settings()` each time, not cached alongside the graph, so
  a test can override `APP_ENV` per call); calls `log_message_for_debug(message, app_env)`; builds
  `AgentState(user_id="anonymous", message=message)` with a comment that `user_id` is a fixed
  placeholder until feature 2 adds login, after which it will come only from the verified token,
  never from this function's own input; invokes `_compiled_graph.invoke(state)`; returns
  `result["answer"]` (e.g. `run_chat("hi")` → `"Not built yet"`).
  **Check**: `uv run python -c "from app.services.chat_service import run_chat; print(run_chat('hi'))"`
  prints `Not built yet`.

- [ ] T007 [US1] Wire the route into the app. In `app/main.py`: import `router as chat_router` from
  `app.api.chat`; add `app.include_router(chat_router)` next to the existing `health_router` and
  `ready_router` lines; change the startup call from `setup_logging(settings.log_dir)` to
  `setup_logging(settings.log_dir, settings.app_env)` (so the real app's logger level follows
  `APP_ENV`, per T002). `app/api/chat.py` is imported here, never `app/agent/` directly — `api`
  still only imports `app/services/`.
  **Check**: `uv run python -c "from app.main import app; print([r.path for r in app.routes])"`
  includes `/api/v1/chat` in the printed list.

- [ ] T008 [US1] Create `backend/tests/test_chat_route.py` with the success-path tests:
  `test_refund_message_returns_fixed_reply` — POST
  `{"message": "I was charged twice for invoice INV-1043, please refund the extra payment."}` to
  `/api/v1/chat`, assert status `200` and body `{"reply": "Not built yet"}` (FR-005, SC-001).
  `test_chat_response_carries_request_id` — on that same response, assert the `X-Request-ID` header
  is present and non-empty (FR-011, SC-003).
  **Check**: `uv run pytest tests/test_chat_route.py -q` — both tests pass.

**Checkpoint**: User Story 1 is fully functional and independently testable.

---

## Phase 4: User Story 2 - Bad or oversized input is rejected before anything runs (Priority: P2)

**Goal**: An empty message, an over-length message, a missing message, or an extra field (for
example a caller-supplied `user_id`) is rejected with 422 before the graph ever runs.

**Independent Test**: Send each of the four invalid request shapes and confirm each returns 422
with no reply generated.

- [ ] T009 [US2] Add to `backend/tests/test_chat_route.py`: `test_empty_message_is_rejected` — POST
  `{"message": ""}`, assert `422` (data-model.md: `min_length=1`). `test_missing_message_is_rejected`
  — POST `{}`, assert `422` (spec.md Edge Cases: a missing field is rejected the same way as an
  empty one). In `test_empty_message_is_rejected` also assert the response has a non-empty
  `X-Request-ID` header (FR-011 and SC-003: the id is on a rejected call too).
  **Check**: `uv run pytest tests/test_chat_route.py -k "empty_message or missing_message" -q` — both
  pass.

- [ ] T010 [US2] Add `test_overlong_message_is_rejected` — POST a message of 4001 characters, assert
  `422` (data-model.md: `max_length=4000`; FR-003). Add
  `test_message_at_length_limit_is_accepted` — POST a message of exactly 4000 characters, assert
  `200` (spec.md Edge Cases: exactly at the limit is accepted, only longer is rejected).
  **Check**: `uv run pytest tests/test_chat_route.py -k "overlong or length_limit" -q` — both pass.

- [ ] T011 [US2] Add `test_extra_field_is_rejected` — POST
  `{"message": "hi", "user_id": "someone-else"}`, assert `422` and that no reply was generated
  (FR-004; spec.md Edge Cases: a caller-supplied user id is rejected outright, never used in place
  of the placeholder identity).
  **Check**: `uv run pytest tests/test_chat_route.py -k extra_field -q` — passes.

- [ ] T011b [US2] Add two small structure tests to `backend/tests/test_chat_route.py`.
  `test_graph_is_built_once` (FR-008): call `run_chat("hi")` twice, read
  `chat_service._compiled_graph` before and after, assert it is the same object (`is`).
  `test_route_file_does_not_import_agent` (FR-006, FR-007): read the text of `app/api/chat.py`
  and assert the text `app.agent` does not appear in it.
  **Check**: `uv run pytest tests/test_chat_route.py -k "built_once or does_not_import" -q` — both pass.

**Checkpoint**: User Stories 1 and 2 both work, independently testable.

---

## Phase 5: User Story 3 - Message text never reaches the logs in production, and stays a debug aid elsewhere (Priority: P3)

**Goal**: Through the real route (not just the direct-call unit tests from Phase 2), prove the
clarified logging behavior: a debug-level line with the full message appears outside production, the
no-leak rule at INFO and above holds regardless, and in production the message never appears at any
level.

**Independent Test**: With `APP_ENV` patched per test, send a chat request containing distinctive
text and check the captured log output at the right level.

- [ ] T012 [US3] Add to `backend/tests/test_chat_route.py`:
  `test_local_env_logs_message_once_at_debug_level` — `monkeypatch.setenv("APP_ENV", "local")`,
  `caplog.set_level(logging.DEBUG, logger="app")`, POST a message with distinctive text through
  `/api/v1/chat`, assert that text appears exactly once in `caplog.text` (spec.md US3 Acceptance
  Scenario 2; SC-004's "outside production" clause).
  **Check**: `uv run pytest tests/test_chat_route.py::test_local_env_logs_message_once_at_debug_level -q`
  passes.

- [ ] T013 [US3] Add `test_local_env_message_never_appears_at_info_and_above` — same
  `monkeypatch.setenv("APP_ENV", "local")`, but `caplog.set_level(logging.INFO)` (no `logger=`
  argument, matching the existing pattern in `tests/test_logging.py`), POST the same distinctive
  message, assert the text never appears in `caplog.text` (constitution Principle 7; FR-010's
  INFO-and-above clause, which still applies even outside production).
  **Check**:
  `uv run pytest tests/test_chat_route.py::test_local_env_message_never_appears_at_info_and_above -q`
  passes.

- [ ] T014 [US3] Add `test_prod_env_message_never_appears_in_logs_even_at_debug_level` —
  `monkeypatch.setenv("APP_ENV", "prod")`, `caplog.set_level(logging.DEBUG, logger="app")`, POST the
  same distinctive message through the real route, assert the text never appears anywhere in
  `caplog.text` (spec.md US3 Acceptance Scenario 1; SC-004's "in production" clause). This proves
  the environment gate end to end, through the real service, not only the direct-call unit test
  already covered by T004.
  **Check**:
  `uv run pytest tests/test_chat_route.py::test_prod_env_message_never_appears_in_logs_even_at_debug_level -q`
  passes.

**Checkpoint**: All three user stories are independently functional and tested.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T015 [P] Update `docs/status.md`: record that feature 1d3 (chat route) is done — the route,
  `chat_service.py`, and the environment-gated debug log all exist and are tested — and set the
  "Next step" line to the next feature per `docs/roadmap.md` (slice 1e: layer rules and test
  commands).
  **Check**: the file's "Next step" line names that next feature.

- [ ] T016 [P] Update `docs/roadmap.md`: change the `1d3` row from "not started"/blank to "done".
  **Check**: `grep` (or a direct read) of the row confirms the new status.

- [ ] T017 Run the whole test suite: `uv run pytest` from `backend/`.
  **Check**: every test passes — every pre-existing test file, plus T004's three logging tests and
  T008–T014's chat-route tests.

- [ ] T018 Walk through `specs/011-feature-1d3-chat/quickstart.md` by hand: start the app with `uv
  run uvicorn app.main:app --reload`; POST the refund message and confirm `{"reply": "Not built
  yet"}` plus an `X-Request-ID` header; POST the three 422 cases (missing/empty message, oversized
  message, extra field); with `APP_ENV=local` confirm a DEBUG line containing the message appears
  under `logs/`; with `APP_ENV=prod` confirm it does not.
  **Check**: every step's expected outcome in quickstart.md is observed exactly as written.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks T006 (US1's service calls
  `log_message_for_debug`) and all of Phase 5 (US3's tests exercise this phase's behavior through
  the route).
- **User Story 1 (Phase 3)**: Depends on Foundational (T006 needs T002/T003). Delivers the MVP.
- **User Story 2 (Phase 4)**: Depends on User Story 1 (its tests POST to the same route T007 wires
  up, and append to the test file T008 creates).
- **User Story 3 (Phase 5)**: Depends on User Story 1 (same reason) and on Foundational (the
  behavior under test).
- **Polish (Phase 6)**: Depends on all three user stories being complete.

### Within Each Phase

- T002 before T003 (same file, `app/core/logging.py`).
- T003 before T004 (tests exercise `log_message_for_debug`, which T003 adds).
- T005 and T006 have no dependency on each other's content, but both must exist before T007 (which
  imports from both, transitively).
- T007 before T008 (the route must be wired into `app` before `TestClient` can reach it).
- T008 before T009–T014 (each appends tests to the file T008 creates; all edit the same file, so
  none of them are marked `[P]` against each other).

### Parallel Opportunities

- T005 and T006 can be done in parallel (different files, no dependency on each other).
- T015 and T016 can be done in parallel (different files).
- Everything else in Phases 2 and 4–6 touches a file another task in the same phase also touches, or
  depends on a task that has not yet completed, so it is not marked `[P]`.

---

## Parallel Example: User Story 1

```bash
# T005 and T006 can be done together — different files, no shared dependency:
Task: "Add ChatRequest, ChatResponse, and the route to app/api/chat.py"
Task: "Add app/services/chat_service.py with the module-level compiled graph"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational — the logging gate).
2. Complete Phase 3 (User Story 1): the route, the service, the wiring, the success tests.
3. **Stop and validate**: `uv run pytest tests/test_chat_route.py -q` passes on its own.

### Incremental Delivery

1. Setup + Foundational → the logging gate is proven correct in isolation (T004).
2. Add User Story 1 → the route works end to end (MVP).
3. Add User Story 2 → bad input is rejected, same route.
4. Add User Story 3 → the clarified logging behavior is proven through the real route, not just the
   unit-level logging tests from Phase 2.
5. Polish → docs updated, full suite green, quickstart walked through by hand.
