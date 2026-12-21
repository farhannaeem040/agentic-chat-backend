# Implementation Plan: All empty nodes

**Branch**: `010-all-empty-nodes` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/010-all-empty-nodes/spec.md`

## Summary

Add ten new, empty node files under `backend/app/agent/nodes/` (`check_input.py`, `context_builder.py`,
`planner.py`, `check_plan.py`, `executor.py`, `check_permission.py`, `run_tool.py`,
`check_tool_result.py`, `compare_to_plan.py`, `check_output.py`), each one function returning `{}`
(an empty update — LangGraph merges nothing in, so the state passes through unchanged), with a
header comment naming the later feature expected to fill it in (per `docs/roadmap.md`). Rewrite
`backend/app/agent/graph.py` around one plain, ordered list, `NODES`, of `(name, function)` pairs —
the ten new ones plus the existing `reply_to_user` last — so `build_graph()` adds every node and
chains `START → NODES[0] → ... → NODES[-1] → END` from that one list, with the order visible in one
place. Three new/extended offline test cases cover the 11-node order, the unchanged end-to-end
result, and each empty node's own no-op behavior. No branch, route, service, model call, tool,
database access or new package is added.

## Technical Context

**Language/Version**: Python 3.12 (matching the existing backend)

**Primary Dependencies**: LangGraph 1.3.5 (already added in feature 1d1; no new dependency here, per
FR-009)

**Storage**: N/A — no table, no row-level code; every node still only reads and returns plain
`AgentState`/dict values in memory, same as 1d1

**Testing**: pytest, fully offline — no Docker, no database, no model provider; LangGraph's own
graph execution stays entirely in-process

**Target Platform**: Linux server in production, developed and tested on Windows via `uv run`

**Project Type**: Backend-only web service (FastAPI); this feature adds no API route and no service

**Performance Goals**: N/A — still a single in-memory run per call, not a request-serving path yet

**Constraints**: Every node but the last MUST return an empty update (FR-003); the eleven names and
their order MUST match `docs/overview.md`'s picture exactly (FR-001); no branch, condition or loop
(FR-002, FR-008)

**Scale/Scope**: Ten new one-line node files, one rewritten `graph.py`, no new package, no new
top-level folder — `app/agent/nodes/` already exists from 1d1

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **1. Spec First** — PASS. This plan follows `specs/010-all-empty-nodes/spec.md`, itself derived
  from `docs/nodes/01-project-base.md` (BASE-4).
- **2. The Model Proposes, Code Decides** — N/A. No model/LLM call exists yet; every node this
  feature touches is either empty or the existing fixed placeholder.
- **3. Denied Stops, Writes Run Once** — N/A. No permission, approval or write-path code is touched
  — `check_permission` is an empty pass-through node for now, not real logic (feature 8 fills it in).
- **4. Tool Results Are Data** — N/A. `run_tool`/`check_tool_result` are empty pass-through nodes for
  now; no tool-calling code exists yet (feature 9 fills them in).
- **5. State Lives In Our Tables** — Unaffected: `build_graph()` still compiles with no checkpointer,
  unchanged from 1d1, per `docs/decisions/0005-no-langgraph-checkpointer.md`.
- **6. Free, Repeatable Tests** — PASS. All test cases run fully offline, no database, no model
  provider, no network call.
- **7. Private By Default** — N/A. No new field, log line or secret-bearing value is touched.
- **8. Simple And Readable** — PASS. Every new node file is one function, one line of real logic
  (`return {}`), per `CLAUDE.md`'s "graph node files stay thin" rule; `graph.py`'s one ordered list
  keeps the whole chain visible without eleven repeated `add_edge` calls.
- **9. Small Steps** — PASS. One feature, the second step of slice 1d, with its own tests;
  `docs/status.md` will be updated at the end (in tasks.md, not this plan).

**Result**: PASS, no violations. Complexity Tracking table left empty.

## Project Structure

### Documentation (this feature)

```text
specs/010-all-empty-nodes/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── quickstart.md         # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit-tasks — not created by this command)
```

No `data-model.md`: this feature introduces no new entity — every node still reads and returns the
existing `AgentState` from feature 1d1, unchanged. No `contracts/`: this feature adds no API route.
Both skipped for the same reason 1c4 and 1d1 both gave.

### Source Code (repository root)

```text
backend/
└── app/
    └── agent/
        ├── graph.py                        # changed: NODES list of (name, function) pairs; build_graph() loops over it
        └── nodes/
            ├── reply_to_user.py            # unchanged — already correct from 1d1
            ├── check_input.py              # new: empty node, header comment names feature 3
            ├── context_builder.py          # new: empty node, header comment names feature 4
            ├── planner.py                  # new: empty node, header comment names feature 6
            ├── check_plan.py               # new: empty node, header comment names feature 6
            ├── executor.py                 # new: empty node, header comment names feature 7
            ├── check_permission.py         # new: empty node, header comment names feature 8
            ├── run_tool.py                 # new: empty node, header comment names feature 9
            ├── check_tool_result.py        # new: empty node, header comment names feature 9
            ├── compare_to_plan.py          # new: empty node, header comment names feature 10
            └── check_output.py             # new: empty node, header comment names feature 14

backend/tests/
└── test_agent_graph.py                     # changed: 11-node order test, updated end-to-end test, new per-node no-op test
```

**Structure Decision**: Everything new lives inside the existing `backend/app/agent/nodes/` package
from 1d1 — no new top-level folder, no new package. `graph.py`'s `NODES` list is the single place the
chain's order is declared, per the task description's own instruction, instead of eleven separate
`add_edge` calls scattered through the function body.

## Phase 0 — Research

See [research.md](research.md). Two decisions: an "empty update" is implemented as a node function
returning a plain `{}`, which LangGraph merges as "change nothing" (§1); and the compiled graph's
order is verified two ways — `get_graph().nodes.keys()` for the full ordered name list (including
`__start__`/`__end__`), and `get_graph().edges` for the exact chain of `Edge(source, target, ...)`
hops — both confirmed by actually building a small multi-node graph and inspecting the result (§2).

## Phase 1 — Design

- No `data-model.md` and no `contracts/`: see Project Structure above for why both are skipped.
- [quickstart.md](quickstart.md): the automated-test command, matching SC-001 through SC-004.

## Constitution Check (post-design)

Re-evaluated against the completed `research.md`: no new violations. The design keeps every new node
file thin (Principle 8), adds no checkpointer, route, model call or tool-calling code (Principles 2–5
stay N/A, same as 1d1), and the 11-node order is enforced and checked by code (`NODES`'s own
declared order, verified by `get_graph()`), never left as a manual convention. **Result**: PASS, no
violations, Complexity Tracking remains empty.

## Complexity Tracking

> No entries — Constitution Check has no violations to justify.
