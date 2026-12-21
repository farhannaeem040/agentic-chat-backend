---

description: "Task list for feature 1d1, State and one node"
---

# Tasks: State and one node

**Input**: Design documents from `specs/009-state-and-one-node/` (plan.md, spec.md, research.md, data-model.md, quickstart.md — no `contracts/`, this feature adds no API route)

**Tests**: Automated and offline, both requested directly in spec.md's Independent Tests: `test_agent_state.py` (FR-001/FR-002/FR-003, and the no-shared-list guarantee from research.md §2) and `test_agent_graph.py` (FR-004/FR-005, and the one-node structure from FR-004/SC-004).

**Organization**: Grouped by user story (US1 = a turn's state starts ready to use with defaults, US2 = the one-node graph runs end to end), per spec.md's priorities P1/P2. All paths are relative to `backend/`, since `uv` commands run from there.

## Phase 1: Setup

- [X] T001 Add LangGraph: from `backend/`, run `uv add langgraph`. Check: `backend/pyproject.toml` lists `langgraph` under `dependencies`, and `uv run python -c "import langgraph; print(langgraph.__version__)"` prints a version (research.md §1 confirms `1.3.5` was resolved when this plan was written).

**Checkpoint**: LangGraph is installed; no user story work depends on anything else before this.

---

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: Both tasks below must be done before any user story task.

- [X] T002 [P] Create `backend/app/agent/__init__.py`: empty file, makes `app.agent` a Python package, per Project Structure in plan.md (the agent layer `CLAUDE.md` already names). Check: the file exists at that path and is empty.
- [X] T003 [P] Create `backend/app/agent/nodes/__init__.py`: empty file, makes `app.agent.nodes` a Python package, so each node can stay in its own small file as the project grows. Check: the file exists at that path and is empty.

**Checkpoint**: The `app.agent` package skeleton exists; `state.py`, `graph.py` and `nodes/reply_to_user.py` can now be added.

---

## Phase 3: User Story 1 - Start a conversation turn with nothing but defaults (Priority: P1) 🎯 MVP

**Goal**: `AgentState()` with no arguments succeeds, with every one of the nine fields set to its plain starting value from data-model.md, and `status` starting as `"new"`.

**Independent Test**: Create `AgentState()` with no values and confirm all nine fields are present, each holding its documented default (quickstart.md, `test_agent_state.py`).

### Implementation for User Story 1

- [X] T004 [US1] Create `backend/app/agent/state.py`: one `@dataclass AgentState` with exactly the nine fields and defaults from data-model.md — `user_id: str = ""`, `message: str = ""`, `context: dict = field(default_factory=dict)`, `plan: list[dict] = field(default_factory=list)`, `step_index: int = 0`, `results: list[dict] = field(default_factory=list)`, `replan_count: int = 0`, `status: str = "new"`, `answer: str = ""` (FR-001, FR-002, FR-003). A comment on each `default_factory` field explaining that a plain `{}`/`[]` default would be one shared object reused by every `AgentState()` instance, not a fresh one each time (research.md §2). A comment on `user_id` noting it is set only from the verified login token once a caller exists, never from the message text (FR-001, `CLAUDE.md`'s non-negotiable). Comment every line that does something, with an example value. Check: `uv run python -c "from app.agent.state import AgentState; print(AgentState())"` shows all nine fields with `user_id=''`, `message=''`, `context={}`, `plan=[]`, `step_index=0`, `results=[]`, `replan_count=0`, `status='new'`, `answer=''`.

### Tests for User Story 1

- [X] T005 [P] [US1] Create `backend/tests/test_agent_state.py`: one offline test asserting `AgentState()` has exactly the nine field names from data-model.md (e.g. via `dataclasses.fields(AgentState())`), each matching its documented default; a second offline test creating two separate `AgentState()` instances, appending one dict (e.g. `{"step": 1}`) to the first instance's `plan`, and asserting the second instance's `plan` is still `[]` — proving `default_factory` gives each instance its own list, not a shared one (research.md §2). No database connection, no Docker, no model. Check: `uv run pytest tests/test_agent_state.py -v` passes.

**Checkpoint**: User Story 1 is fully functional and independently testable — a turn's state can always be created with sensible defaults.

---

## Phase 4: User Story 2 - Run the smallest possible version of the agent (Priority: P2)

**Goal**: A one-node graph can be built and run on a turn with only a message set, returning the fixed placeholder answer while leaving the message untouched.

**Independent Test**: Build the graph, run it with `AgentState(message="hello")`, and confirm the result's `answer` is `"Not built yet"` and `message` is still `"hello"` (quickstart.md, `test_agent_graph.py`).

### Implementation for User Story 2

- [X] T006 [US2] Create `backend/app/agent/nodes/reply_to_user.py`: one function, `reply_to_user(state)`, that returns the update `{"answer": "Not built yet"}` and nothing else — a thin node file with no logic beyond that one fixed return (FR-004, FR-005). A comment noting this node ignores every other field of `state`, including `message`, entirely (spec.md's Edge Cases). Comment every line that does something. Check: `uv run python -c "from app.agent.nodes.reply_to_user import reply_to_user; print(reply_to_user(None))"` prints `{'answer': 'Not built yet'}`.
- [X] T007 [US2] Create `backend/app/agent/graph.py`: one function, `build_graph()`, that creates `StateGraph(AgentState)` (importing `AgentState` from `app.agent.state`), adds the one node `"reply_to_user"` using the function from T006, connects `START` to it and it to `END` (`from langgraph.graph import StateGraph, START, END`), compiles it with no checkpointer argument (FR-007, per `docs/decisions/0005-no-langgraph-checkpointer.md`), and returns the compiled graph. Comment every line that does something, with an example value. Check: `uv run python -c "from app.agent.graph import build_graph; print(list(build_graph().get_graph().nodes.keys()))"` prints a list containing exactly `'__start__'`, `'reply_to_user'`, `'__end__'` (research.md §3).

### Tests for User Story 2

- [X] T008 [P] [US2] Create `backend/tests/test_agent_graph.py`: one offline test building the graph with `build_graph()`, running it with `AgentState(message="hello")`, and asserting the result is a `dict` (research.md §3) where `result["answer"] == "Not built yet"` and `result["message"] == "hello"`; a second offline test asserting the compiled graph's node list, with `'__start__'` and `'__end__'` excluded, has exactly one entry, `'reply_to_user'` (FR-004, SC-004); a third offline test running the same graph on a bare `AgentState()` (every field left at its default, no message at all) and asserting it still succeeds with no error and `result["answer"] == "Not built yet"` (spec.md's Edge Cases: the node ignores message content entirely, even when there is none). No database connection, no Docker, no model. Check: `uv run pytest tests/test_agent_graph.py -v` passes.

**Checkpoint**: User Stories 1 and 2 both work independently — a turn's state has sensible defaults, and the one-node graph runs end to end on it.

---

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T009 Confirm the layer rule from FR-008: no file under `backend/app/agent/` imports from `app.api` or `app.db`. Check: searching `backend/app/agent/` for `from app.api`, `import app.api`, `from app.db` or `import app.db` finds no matches.
- [X] T010 Run the full offline suite: from `backend/`, `uv run pytest`. Check: every test passes, including `test_agent_state.py` and `test_agent_graph.py` alongside all tests from earlier features.
- [X] T011 Update `docs/status.md` (new entry for 1d1: `AgentState`, the one-node graph, no checkpointer, first step of slice 1d) and mark the 1d1 row `done` in `docs/roadmap.md`. Check: `git diff docs/status.md docs/roadmap.md` shows both changes.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately.
- **Foundational (Phase 2)**: Depends on Setup (T001, so `app.agent`'s files, once added, can import `langgraph`). Blocks every user story.
- **User Story 1 (Phase 3)**: Depends on Foundational (T002).
- **User Story 2 (Phase 4)**: Depends on Foundational (T002, T003) and on User Story 1's T004 (`graph.py` imports `AgentState` from `state.py`).
- **Polish (Phase 5)**: Depends on both user stories being complete.

### Parallel Opportunities

- T002 and T003 can run in parallel (different, independent empty files).
- T005 (US1's test) can be written in parallel with Phase 4, once T004 exists, since it does not depend on anything from User Story 2.
- T006 and T007 are sequential, not parallel: `graph.py` (T007) imports the node function T006 creates.
- T008 (US2's test) depends on both T006 and T007 existing.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (User Story 1) — a turn's state can always be created with sensible defaults. **STOP and VALIDATE** with T005's test.
3. This alone gives every later feature one agreed, ready-to-use shape for a conversation turn.

### Incremental Delivery

1. Setup + Foundational → LangGraph installed, `app.agent` package exists.
2. User Story 1 → `AgentState` exists with correct defaults (MVP for this feature's state half).
3. User Story 2 → the one-node graph runs end to end, proving the state → graph → node → state wiring works.
4. Polish → layer rule confirmed, full suite green, docs updated.
