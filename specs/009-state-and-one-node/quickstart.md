# Quickstart: State and one node

## Prerequisites

- `uv sync` already run in `backend/` (this feature's own `uv add langgraph` has already updated
  `pyproject.toml` and `uv.lock`, so a plain `uv sync` picks it up for anyone else on the project).
- No Docker, no database, no model provider — everything in this feature runs fully offline.
- Run every command below from `backend/`.

## Automated checks (offline)

```sh
uv run pytest
```

Expected: every existing test still passes, plus the two new to this feature:
- `test_agent_state.py` — `AgentState()` has exactly the nine fields from data-model.md, each with
  its documented default; two separate `AgentState()` instances never share the same `plan` list
  (research.md §2).
- `test_agent_graph.py` — running the compiled graph on `AgentState(message="hello")` returns a
  result whose `answer` is `"Not built yet"` and whose `message` is still `"hello"`; the compiled
  graph has exactly one node besides `__start__`/`__end__` (research.md §3).

## Manual check (optional — a Python shell, still no Docker)

From `backend/`:

```sh
uv run python -c "from app.agent.graph import build_graph; from app.agent.state import AgentState; g = build_graph(); print(g.invoke(AgentState(message='hello')))"
```

Expected output: a dict containing `'answer': 'Not built yet'` and `'message': 'hello'` (per
research.md §3 — `invoke()` returns a plain dict, not an `AgentState` instance, even though the graph
was built with `AgentState` as its schema).

## Done when

- `uv run pytest` passes fully, offline, including both new test files.
- The manual check above prints the expected dict.
