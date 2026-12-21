# Implementation Plan: State and one node

**Branch**: `009-state-and-one-node` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/009-state-and-one-node/spec.md`

## Summary

Add LangGraph (`uv add langgraph`) and a new `backend/app/agent/` package: `state.py` defines one
`@dataclass AgentState` with all nine fields from the spec, each with a plain default
(`default_factory` for the three collection fields, so no two states ever share one list or dict);
`nodes/reply_to_user.py` is one thin function returning `{"answer": "Not built yet"}`; `graph.py`'s
`build_graph()` wires a one-node `StateGraph(AgentState)` (`START → reply_to_user → END`) and
compiles it with no checkpointer. Two new offline test files cover the state's defaults/independence
and the graph's run/structure. Nothing under `app/agent/` imports from `app/api/` or `app/db/`. No
route, service, model call, tool, database access, second node, or branch is added.

## Technical Context

**Language/Version**: Python 3.12 (matching the existing backend)

**Primary Dependencies**: LangGraph 1.3.5 (new, added in this feature with `uv add langgraph`, which
also pulled in `langchain-core`, `langgraph-checkpoint` and related packages as its own transitive
dependencies — none of these are used directly)

**Storage**: N/A — this feature adds no table and no row-level code; `AgentState` lives only in
memory for the duration of one run

**Testing**: pytest, fully offline — no Docker, no database, no model provider; LangGraph's own
`StateGraph`/`compile()`/`invoke()` run entirely in-process with no network call

**Target Platform**: Linux server in production, developed and tested on Windows via `uv run`

**Project Type**: Backend-only web service (FastAPI); this feature adds no API route and no service —
only the agent layer's first two files

**Performance Goals**: N/A — a single in-memory function call per run, not a request-serving path yet

**Constraints**: `app/agent/` MUST NOT import from `app/api/` or `app/db/` (FR-008); the compiled
graph MUST NOT be given a checkpointer (FR-007, per `docs/decisions/0005-no-langgraph-checkpointer.md`)

**Scale/Scope**: One dataclass, one node function, one graph-builder function, two `__init__.py`
files, two new test files — no second node, no branch, no route

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **1. Spec First** — PASS. This plan follows `specs/009-state-and-one-node/spec.md`, itself derived
  from `docs/nodes/01-project-base.md` (BASE-5).
- **2. The Model Proposes, Code Decides** — N/A. No model/LLM call exists yet; the one node is a
  fixed placeholder, not a proposal from anything.
- **3. Denied Stops, Writes Run Once** — N/A. No permission, approval or write-path code is touched.
- **4. Tool Results Are Data** — N/A. No tool-calling code exists yet.
- **5. State Lives In Our Tables** — Directly honored by FR-007/research.md §3: the compiled graph
  gets no checkpointer, so there is no competing place for turn state to live once later features add
  the real tables (per `docs/decisions/0005-no-langgraph-checkpointer.md`).
- **6. Free, Repeatable Tests** — PASS. Both new test files run fully offline, no database, no model
  provider, no network call — `langgraph`'s own graph execution is in-process.
- **7. Private By Default** — PASS. `user_id` is documented (state.py's own comment, FR-001) as set
  only from the verified login token, never from message text — a rule this feature records but does
  not yet enforce in code, since no caller sets it yet.
- **8. Simple And Readable** — PASS. One dataclass, one one-line node function, one graph-builder
  function; node files stay thin per `CLAUDE.md`'s own rule; a comment on every line that does
  something, as this feature's own instructions require.
- **9. Small Steps** — PASS. One feature, the first step of slice 1d, with its own tests;
  `docs/status.md` will be updated at the end (in tasks.md, not this plan).

**Result**: PASS, no violations. Complexity Tracking table left empty.

## Project Structure

### Documentation (this feature)

```text
specs/009-state-and-one-node/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md         # Phase 1 output
└── tasks.md             # Phase 2 output (/speckit-tasks — not created by this command)
```

No `contracts/`: this feature adds no API route and no other interface a user or another system
calls — `build_graph()` is called directly by tests only, for now. Same reasoning 1c3 and 1c4 both
used to skip `contracts/`.

### Source Code (repository root)

```text
backend/
├── pyproject.toml                        # changed: uv add langgraph
├── uv.lock                               # changed: langgraph and its own dependencies locked
├── app/
│   ├── agent/                            # new package: the agent layer from CLAUDE.md's folder list
│   │   ├── __init__.py                   # new: empty, makes app/agent a package
│   │   ├── state.py                      # new: AgentState, the one dataclass with nine fields
│   │   ├── graph.py                      # new: build_graph() — StateGraph(AgentState), one node, compiled
│   │   └── nodes/
│   │       ├── __init__.py               # new: empty, makes app/agent/nodes a package
│   │       └── reply_to_user.py          # new: the one thin node function
│   ├── api/                              # unchanged — no new route in this feature
│   └── db/                               # unchanged — no new table, no row access in this feature
└── tests/
    ├── test_agent_state.py               # new: AgentState() has exactly the nine fields with their defaults; two instances don't share one list
    └── test_agent_graph.py               # new: running the graph returns answer "Not built yet" and message "hello"; the compiled graph has exactly one node besides start/end
```

**Structure Decision**: `app/agent/` is added as its own top-level package under `app/`, alongside
`app/api/`, `app/core/` and `app/db/` — exactly the layout `CLAUDE.md`'s folder list and layer rule
already describe (`agent/` the graph and its nodes), so no new convention is introduced. `nodes/` is
its own sub-package, per the task description, so each node stays in its own small file as the
project grows.

## Phase 0 — Research

See [research.md](research.md). Three decisions: `uv add langgraph` pulls in `langchain-core`,
`langgraph-checkpoint` and a few more as langgraph's own transitive dependencies, none used directly
(§1); `default_factory=dict`/`default_factory=list` are required (not a plain `{}`/`[]` default) so
no two `AgentState()` instances ever share one mutable collection (§2); and — checked by actually
installing `langgraph` 1.3.5 locally and running a compiled one-node graph — `invoke()` returns a
plain `dict`, not an `AgentState` instance, even though the graph was built with `StateGraph(AgentState)`,
so every test and any future caller reads the result with `result["answer"]`, not `result.answer` (§3).

## Phase 1 — Design

- [data-model.md](data-model.md): `AgentState`'s nine fields, each one's type and default, traced
  back to FR-001 through FR-003. Not a persisted entity — no table, no migration; it exists only in
  memory for one run, unlike `Thread`/`Message`/`Run` from 1c3.
- No `contracts/`: see Project Structure above for why.
- [quickstart.md](quickstart.md): the automated-test command, matching SC-001 through SC-004.

## Constitution Check (post-design)

Re-evaluated against the completed `research.md` and `data-model.md`: no new violations. The design
keeps the agent layer's only two files thin and import-free of `app/api`/`app/db` (Principle 8's
folder rule and FR-008), adds no checkpointer so Principle 5 stays available for later features to
satisfy with real tables, and §2's `default_factory` decision is enforced by code (the dataclass
itself), never left as a manual convention (Principle 2's "code decides" spirit, applied narrowly to
avoiding shared mutable state). **Result**: PASS, no violations, Complexity Tracking remains empty.

## Complexity Tracking

> No entries — Constitution Check has no violations to justify.
