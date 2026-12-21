---

description: "Task list for feature 1d2, All empty nodes"
---

# Tasks: All empty nodes

**Input**: Design documents from `specs/010-all-empty-nodes/` (plan.md, spec.md, research.md, quickstart.md — no `data-model.md` or `contracts/`, this feature adds no entity and no API route)

**Tests**: Automated and offline, all three requested directly in spec.md's Independent Tests: the 11-node order (FR-001/FR-002, research.md §2), the unchanged end-to-end result (FR-004/FR-005), and each empty node's own no-op behavior (FR-003).

**Organization**: Grouped by user story (US1 = the full main path exists in the right order, US2 = the existing 1d1 behavior still works unchanged, US3 = each new node is confirmed harmless on its own), per spec.md's priorities P1/P2/P3. All paths are relative to `backend/`, since `uv` commands run from there.

## Phase 1: Setup

No new dependency or project initialization is needed — `langgraph` is already installed from
feature 1d1, and FR-009 explicitly forbids adding a new package here. Setup is folded into
Foundational below.

---

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: All eleven tasks below must be done before any user story task — every story's
tests exercise either the node files or the rebuilt graph these tasks create.

- [X] T001 [P] Create `backend/app/agent/nodes/check_input.py`: one function, `check_input(state)`, returning `{}` (an empty update, per research.md §1). A header comment naming feature 3 ("Check input", `docs/roadmap.md` row 3) as the later feature expected to give this node real behavior (FR-006, FR-007). Comment every line that does something. Check: `uv run python -c "from app.agent.nodes.check_input import check_input; print(check_input(None))"` prints `{}`; and the file's header comment names "feature 3" (verified by, e.g., `grep "feature 3" backend/app/agent/nodes/check_input.py`), per FR-007/SC-004.
- [X] T002 [P] Create `backend/app/agent/nodes/context_builder.py`: one function, `context_builder(state)`, returning `{}`. A header comment naming feature 4 ("Context builder", `docs/roadmap.md` row 4). Comment every line that does something. Check: same pattern as T001, importing `context_builder`; header comment names "feature 4".
- [X] T003 [P] Create `backend/app/agent/nodes/planner.py`: one function, `planner(state)`, returning `{}`. A header comment naming feature 6 ("Planner", `docs/roadmap.md` row 6). Comment every line that does something. Check: same pattern as T001, importing `planner`; header comment names "feature 6".
- [X] T004 [P] Create `backend/app/agent/nodes/check_plan.py`: one function, `check_plan(state)`, returning `{}`. A header comment naming feature 6 ("Planner", `docs/roadmap.md` row 6 — it also covers "Check plan"). Comment every line that does something. Check: same pattern as T001, importing `check_plan`; header comment names "feature 6".
- [X] T005 [P] Create `backend/app/agent/nodes/executor.py`: one function, `executor(state)`, returning `{}`. A header comment naming feature 7 ("Executor", `docs/roadmap.md` row 7). Comment every line that does something. Check: same pattern as T001, importing `executor`; header comment names "feature 7".
- [X] T006 [P] Create `backend/app/agent/nodes/check_permission.py`: one function, `check_permission(state)`, returning `{}`. A header comment naming feature 8 ("Permission and Denied", `docs/roadmap.md` row 8). Comment every line that does something. Check: same pattern as T001, importing `check_permission`; header comment names "feature 8".
- [X] T007 [P] Create `backend/app/agent/nodes/run_tool.py`: one function, `run_tool(state)`, returning `{}`. A header comment naming feature 9 ("Tools", `docs/roadmap.md` row 9). Comment every line that does something. Check: same pattern as T001, importing `run_tool`; header comment names "feature 9".
- [X] T008 [P] Create `backend/app/agent/nodes/check_tool_result.py`: one function, `check_tool_result(state)`, returning `{}`. A header comment naming feature 9 ("Tools", `docs/roadmap.md` row 9 — it also covers "Check tool result"). Comment every line that does something. Check: same pattern as T001, importing `check_tool_result`; header comment names "feature 9".
- [X] T009 [P] Create `backend/app/agent/nodes/compare_to_plan.py`: one function, `compare_to_plan(state)`, returning `{}`. A header comment naming feature 10 ("Compare to plan", `docs/roadmap.md` row 10). Comment every line that does something. Check: same pattern as T001, importing `compare_to_plan`; header comment names "feature 10".
- [X] T010 [P] Create `backend/app/agent/nodes/check_output.py`: one function, `check_output(state)`, returning `{}`. A header comment naming feature 14 ("Output and reply", `docs/roadmap.md` row 14). Comment every line that does something. Check: same pattern as T001, importing `check_output`; header comment names "feature 14".
- [X] T011 Rewrite `backend/app/agent/graph.py` around one plain, ordered list, `NODES`, of `(name, function)` pairs — the ten functions from T001–T010 plus the existing `reply_to_user` last, in exactly this order: `check_input`, `context_builder`, `planner`, `check_plan`, `executor`, `check_permission`, `run_tool`, `check_tool_result`, `compare_to_plan`, `check_output`, `reply_to_user` (FR-001). `build_graph()` loops over `NODES` to call `graph.add_node(name, fn)` for each, adds `START → NODES[0][0]`, chains `add_edge` between every consecutive pair, and adds `NODES[-1][0] → END` (FR-002 — no branch, condition or loop), then returns `graph.compile()` with no checkpointer argument (unchanged from 1d1). Comment every line that does something, with an example value. Check: `uv run python -c "from app.agent.graph import build_graph; print(list(build_graph().get_graph().nodes.keys()))"` prints exactly `['__start__', 'check_input', 'context_builder', 'planner', 'check_plan', 'executor', 'check_permission', 'run_tool', 'check_tool_result', 'compare_to_plan', 'check_output', 'reply_to_user', '__end__']` (research.md §2).

**Checkpoint**: Every node file exists, and the graph is rebuilt around all eleven, in order. No user story's test can be written against anything less.

---

## Phase 3: User Story 1 - See the whole main path take shape, in the right order (Priority: P1) 🎯 MVP

**Goal**: The compiled graph's node list is exactly the eleven documented names, in exactly the documented order.

**Independent Test**: List the full process's steps and confirm there are exactly eleven, in exactly the documented order (quickstart.md's first manual check, SC-001).

### Tests for User Story 1

- [X] T012 [US1] Add to `backend/tests/test_agent_graph.py`: one offline test asserting `build_graph().get_graph().nodes.keys()`, as a list, equals exactly `['__start__', 'check_input', 'context_builder', 'planner', 'check_plan', 'executor', 'check_permission', 'run_tool', 'check_tool_result', 'compare_to_plan', 'check_output', 'reply_to_user', '__end__']` — thirteen entries, matching FR-001/FR-002 and research.md §2. No database connection, no Docker, no model. Check: `uv run pytest tests/test_agent_graph.py -v` passes, including this new test.

**Checkpoint**: User Story 1 is fully functional and independently testable — the whole main path exists, in the right order, confirmed automatically.

---

## Phase 4: User Story 2 - Confirm nothing that already worked has broken (Priority: P2)

**Goal**: Running the full process on a request with only a message set still returns the same fixed placeholder answer and unchanged message as it did before this feature, with every other field still at its 1d1 default.

**Independent Test**: Run the full process on `AgentState(message="hello")` and confirm the result matches feature 1d1's own test expectations exactly, now passing through ten more empty steps first (FR-004/FR-005, SC-002).

### Tests for User Story 2

- [X] T013 [US2] Update `backend/tests/test_agent_graph.py`'s existing `test_run_sets_fixed_answer_and_keeps_message` and `test_run_with_no_message_still_succeeds` (from feature 1d1) to also assert that every other field of the result dict — `user_id`, `context`, `plan`, `step_index`, `results`, `replan_count`, `status` — still matches its `AgentState` default from data-model.md (1d1's own), proving the ten new pass-through steps changed nothing beyond what 1d1's own node already changed. No database connection, no Docker, no model. Check: `uv run pytest tests/test_agent_graph.py -v` passes, both updated tests included.

**Checkpoint**: User Stories 1 and 2 both work independently — the main path exists in order, and running it end to end still behaves exactly as feature 1d1 established.

---

## Phase 5: User Story 3 - Prove each new step truly does nothing on its own (Priority: P3)

**Goal**: Each of the ten newly added node functions, called alone, hands back an empty update.

**Independent Test**: Call each of the ten new node functions directly with `AgentState(message="hello")` and confirm each returns `{}` (FR-003, SC-003).

### Tests for User Story 3

- [X] T014 [P] [US3] Create `backend/tests/test_agent_nodes_empty.py`: one offline test per new node function (`check_input`, `context_builder`, `planner`, `check_plan`, `executor`, `check_permission`, `run_tool`, `check_tool_result`, `compare_to_plan`, `check_output` — ten in total, imported from their own modules under `app/agent/nodes/`), each calling the function with `AgentState(message="hello")` and asserting the return value is exactly `{}`. No database connection, no Docker, no model. Check: `uv run pytest tests/test_agent_nodes_empty.py -v` passes, with ten tests collected.

**Checkpoint**: All three user stories are independently functional.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T015 Run the full offline suite: from `backend/`, `uv run pytest`. Check: every test passes, including `test_agent_nodes_empty.py` and the updated `test_agent_graph.py`, alongside all tests from earlier features.
- [X] T016 Update `docs/status.md` (new entry for 1d2: the eleven-node main path, each new node empty and documented with its future feature) and mark the 1d2 row `done` in `docs/roadmap.md`. Check: `git diff docs/status.md docs/roadmap.md` shows both changes.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Folded into Foundational — nothing to do on its own.
- **Foundational (Phase 2)**: No dependencies — start immediately. T001–T010 can run in parallel (ten independent new files); T011 depends on all ten existing, since `graph.py` imports every one of them. Blocks every user story.
- **User Story 1 (Phase 3)**: Depends on Foundational (T011, the rebuilt graph).
- **User Story 2 (Phase 4)**: Depends on Foundational (T011); independent of User Story 1's T012, though both edit the same file (`test_agent_graph.py`) — run T012 before T013 to avoid one overwriting the other's edit.
- **User Story 3 (Phase 5)**: Depends only on Foundational's T001–T010 (not T011 — it calls the node functions directly, not through the graph); independent of US1/US2 — could run in parallel with Phase 3/4.
- **Polish (Phase 6)**: Depends on all three user stories being complete.

### Parallel Opportunities

- T001 through T010 can all run in parallel (ten independent, single-function files).
- T014 (US3's test) can be written in parallel with all of Phase 3/4, since it only depends on Phase 2's T001–T010, not T011.
- T012 and T013 both edit `backend/tests/test_agent_graph.py`: not parallel-safe with each other — do them sequentially, in either order, but not at the same time.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2 (Foundational) — all eleven nodes exist, the graph is rebuilt in order.
2. Complete Phase 3 (User Story 1) — the full main path is confirmed, in order. **STOP and VALIDATE** with T012's test.
3. This alone delivers the feature's primary value: the whole skeleton the project's picture describes now exists as real, ordered code.

### Incremental Delivery

1. Foundational → all eleven node files exist, `graph.py` chains them in order.
2. User Story 1 → the 11-node order is confirmed automatically (MVP).
3. User Story 2 → the existing 1d1 behavior is reconfirmed unchanged, now running through the longer chain.
4. User Story 3 → each new node is confirmed harmless on its own, independent of the other two.
5. Polish → full suite green, docs updated.

---

## Phase 7: Convergence

- [X] T017 Rewrite the edge-chaining loop in `build_graph()` (`backend/app/agent/graph.py`) per Constitution Principle 8 (contradicts): replace `for (name, _), (next_name, _) in zip(NODES, NODES[1:]):` with a plain indexed loop a C# developer would read at a glance — for example `for i in range(len(NODES) - 1): graph.add_edge(NODES[i][0], NODES[i + 1][0])` — with a comment on the line explaining what `i`/`NODES[i]`/`NODES[i + 1]` are, e.g. `i = 0, 1, 2, ...`; `NODES[i]` = the current `(name, function)` pair; `NODES[i + 1]` = the next one. Line count is not a constraint. Check: `uv run pytest tests/test_agent_graph.py tests/test_agent_nodes_empty.py -v` still passes, and the rewritten loop contains no `zip(`, no tuple-unpacking in its `for` clause, and no `_` placeholder.
