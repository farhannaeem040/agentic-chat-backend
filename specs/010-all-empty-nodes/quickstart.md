# Quickstart: All empty nodes

## Prerequisites

- `uv sync` already run in `backend/` (no new dependency is added by this feature).
- No Docker, no database, no model provider — everything in this feature runs fully offline.
- Run every command below from `backend/`.

## Automated checks (offline)

```sh
uv run pytest
```

Expected: every existing test still passes, plus the updated/new cases in `test_agent_graph.py`:
- the compiled graph's node list is exactly the documented eleven names, in order, between
  `__start__` and `__end__` (research.md §2, SC-001).
- running `build_graph().invoke(AgentState(message="hello"))` still returns `answer == "Not built yet"`
  and `message == "hello"`, with every other field still at its 1d1 default (SC-002).
- each of the ten new, empty nodes, called alone with a state that has a message set, returns `{}`
  (SC-003).

## Manual check (optional — a Python shell, still no Docker)

From `backend/`:

```sh
uv run python -c "from app.agent.graph import build_graph; g = build_graph(); print(list(g.get_graph().nodes.keys()))"
```

Expected output: a list of 13 entries — `'__start__'`, the eleven node names in the documented
order, then `'__end__'`.

```sh
uv run python -c "from app.agent.nodes.check_input import check_input; print(check_input(None))"
```

Expected output: `{}` (and the same for each of the other nine new node files, each imported from
its own module under `app/agent/nodes/`).

## Done when

- `uv run pytest` passes fully, offline.
- Both manual checks above print the expected output.
