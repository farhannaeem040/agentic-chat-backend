---

description: "Task list for feature 1a: Run a web app"
---

# Tasks: Run a web app

**Input**: Design documents from `specs/001-run-a-web-app/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md),
[quickstart.md](./quickstart.md), [contracts/healthz.md](./contracts/healthz.md)

**Tests**: Included — the spec requires exactly one automated test (FR-004).

**Scope**: This list is fixed at exactly 7 tasks, as requested. No configuration, logging,
database, Docker or extra-route tasks are included. Task numbers match the order they appear in this file.
It is the requested list with one change: running the app now comes before writing the test, so
the tasks follow the two stories (US1: start the app and see it respond; US2: confirm it works
by running the test).

## Phase 1: Setup

**Purpose**: Create the backend folder and the uv-managed project

- [X] T001 Create `backend/` and initialize it as a uv project, per
  [quickstart.md](./quickstart.md)'s "How the project was first created": from the repo root run
  `mkdir backend`, `cd backend`, `uv init --bare --name agentic-chat-backend`,
  `uv add fastapi uvicorn`, `uv add --dev pytest httpx`.
  **Check**: `Test-Path backend/pyproject.toml` and `Test-Path backend/uv.lock` are both `True`,
  and `backend/pyproject.toml` lists `fastapi`, `uvicorn` under dependencies and `pytest`,
  `httpx` under the dev group.

---

## Phase 2: Foundational

**Purpose**: The app object both user stories depend on

- [X] T002 Create `backend/app/__init__.py` (empty) and `backend/app/main.py`, which creates the
  FastAPI app and includes the health router from `app/api/health.py`. One comment per line that
  does something, with an example value (per CLAUDE.md).
  **Check**: from `backend/`, `uv run python -c "from app.main import app; print(app)"` prints
  the FastAPI app object with no error.

**Checkpoint**: The app object exists; both user stories below can now be built.

---

## Phase 3: User Stories

### User Story 1 - Start the app and see it respond (Priority: P1)

**Goal**: A developer runs the start command and sees `{"status": "ok"}` at
`http://localhost:8000/healthz` in a browser.

**Independent Test**: Run the start command from `backend/` and open the URL in a browser — no
test file is needed to see this story work.

- [X] T003 [US1] Create `backend/app/api/__init__.py` (empty) and `backend/app/api/health.py`
  with the `GET /healthz` route. Start the file with the required header comment (the workflow,
  what it returns, a sample input, a sample output), and put a comment on every line that does
  something, with an example value (e.g. `# status = "ok"`), per CLAUDE.md and
  [contracts/healthz.md](./contracts/healthz.md).
  **Check**: from `backend/`, `uv run python -c "from app.api.health import router"` imports
  with no error.

- [X] T004 [US1] Run the app with `uv run uvicorn app.main:app --reload` from `backend/`, then
  open `http://localhost:8000/healthz` in a browser.
  **Check**: the page shows `{"status":"ok"}` (spaces inside the braces do not matter), matching
  [contracts/healthz.md](./contracts/healthz.md). Stop the server with `Ctrl+C` once confirmed.

**Checkpoint**: User Story 1 is fully functional and testable independently (by eye, in a
browser).

---

### User Story 2 - Confirm the app works by running the test (Priority: P2)

**Goal**: A developer runs one test command and sees one automated test pass, confirming the
health check works without opening a browser.

**Independent Test**: Run the test command from `backend/` — no browser or manual step needed.

- [X] T005 [US2] Create `backend/tests/__init__.py` (empty) and `backend/tests/test_health.py`,
  using FastAPI's `TestClient` to call `GET /healthz` and assert the response status is `200` and
  the body is exactly `{"status": "ok"}`, per [contracts/healthz.md](./contracts/healthz.md).
  **Check**: the file exists and defines exactly one test function.

- [X] T006 [US2] Run `uv run pytest` from `backend/`.
  **Check**: the output reports exactly `1 passed`, with no failures or errors.

**Checkpoint**: User Stories 1 and 2 both work independently — the app runs and is proven by an
automated test.

---

## Phase 4: Polish

- [X] T007 Update [docs/status.md](../../docs/status.md) to record that Feature 1a is done, and
  mark the 1a row's **Status** column as `done` in [docs/roadmap.md](../../docs/roadmap.md).
  **Check**: `docs/roadmap.md`'s table shows `done` in the Status column for row `1a`, and
  `docs/status.md` names Feature 1a as complete.

---

## Dependencies & Execution Order

- **Setup (T001)**: No dependencies. Start immediately.
- **Foundational (T002)**: Depends on T001 (needs `backend/` and its uv project to exist).
- **User Story 1 (T003, T004)**: Depends on T002. T004 depends on T003 (the app can't serve
  `/healthz` until the route exists).
- **User Story 2 (T005, T006)**: Depends on T002 and T003 (the test imports the app, which
  includes the health route). T006 depends on T005 (nothing to run until the test file exists).
  T004 is not a prerequisite for T005/T006: the test calls the app in-process via `TestClient`
  and does not need the server running.
- **Polish (T007)**: Depends on T004 and T006 both having passed. Only then is 1a actually
  "done" per the roadmap's own rule ("A feature is done when its check passes, not when code
  exists.").

### Parallel Opportunities

None worth calling out: this feature is seven sequential, fast tasks for one developer. T003 and
T005 touch different files and could in principle be written in parallel, but T005 reads clearer
once T003's route already exists, so no `[P]` markers are used here.

## Implementation Strategy

Do the tasks in order, T001 to T007. There is no smaller MVP slice than User Story 1 (T002, T003,
T004): one app, one route. User Story 2 (T005, T006) adds the automated proof requested by the
spec and is done right after, before marking the feature complete in Phase 4.
