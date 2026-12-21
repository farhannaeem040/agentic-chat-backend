# Research: State and one node

## 1. What `uv add langgraph` pulls in

**Decision**: Add only `langgraph` itself to `pyproject.toml` (`uv add langgraph` from `backend/`);
accept whatever transitive dependencies it locks in `uv.lock` without adding any of them directly.

**Rationale**: Installing `langgraph` 1.3.5 locally pulled in 26 packages, including `langchain-core`,
`langgraph-checkpoint`, `langgraph-prebuilt`, `langgraph-sdk`, `langsmith` and several small HTTP/JSON
helper libraries (`httpx2`, `jsonpatch`, `ormsgpack`, etc.). These are `langgraph`'s own requirements
for features this feature does not use yet (checkpointing, tracing, the prebuilt agent helpers); none
of them are imported directly by this feature's code. Declaring only `langgraph` as a direct
dependency keeps `pyproject.toml` honest about what the project's own code actually uses, while
`uv.lock` still pins every transitive version for reproducible installs.

**Alternatives considered**: Pinning `langchain-core` or `langgraph-checkpoint` directly as well
(rejected — nothing in this feature imports them, and pinning a package the code never references
adds confusion about why it's there); choosing an older `langgraph` version with fewer transitive
dependencies (rejected — the project has no reason to avoid the current release, and `uv add` already
resolves to a recent, compatible version on its own).

## 2. Why the three collection fields need `default_factory`, not a plain default

**Decision**: `context: dict = field(default_factory=dict)`, `plan: list[dict] = field(default_factory=list)`,
and `results: list[dict] = field(default_factory=list)` — never `context: dict = {}` or `plan: list = []`.

**Rationale**: Python dataclasses evaluate a plain mutable default (`{}` or `[]`) exactly once, when
the class body runs, and every instance that doesn't override that field then shares that one same
dict or list object. Appending to `plan` on one `AgentState()` would silently also change `plan` on
every other `AgentState()` created without its own value — a classic Python footgun. `field(default_factory=dict)`
(or `=list`) instead calls `dict()`/`list()` fresh for every new instance, so each `AgentState()` gets
its own independent, empty collection. This is exactly what the plan's own test
(`test_agent_state.py`: "two separate `AgentState()` objects do not share the same plan list") checks
for.

**Alternatives considered**: A plain `{}`/`[]` default (rejected — the shared-mutable-default bug
above); using `tuple()`/a frozen mapping to make the default safely shareable (rejected — later
features need to append plan steps and results onto these fields, so they must stay plain, mutable
`dict`/`list` objects, just never a *shared* one).

## 3. What `compiled_graph.invoke(...)` returns, with `AgentState` as the schema

**Decision**: Treat the result of `invoke()` as a plain `dict`, read with `result["answer"]` and
`result["message"]`, not `result.answer`.

**Rationale**: Checked directly, not guessed: `langgraph` 1.3.5 was installed locally
(`uv add langgraph`), and a minimal one-node graph was built with `StateGraph(AgentState)` (the same
shape this feature's own `build_graph()` will have) and run with `compiled.invoke(AgentState(message="hello"))`.
The call returned `{'user_id': '', 'message': 'hello', 'answer': 'Not built yet'}` — a `dict`, even
though the graph's schema class is the `AgentState` dataclass. `compiled.get_graph().nodes.keys()`
returned `['__start__', 'reply_to_user', '__end__']` — three entries, exactly one of which
(`'reply_to_user'`) is a real node, confirming how `test_agent_graph.py`'s node-count check should be
written (exclude `'__start__'`/`'__end__'`, assert exactly one name remains).

**Alternatives considered**: Assuming `invoke()` returns an `AgentState` instance, by analogy with the
schema class passed to `StateGraph(...)` (rejected — directly contradicted by the installed version's
actual behavior; `langgraph` normalizes its internal state to a plain mapping regardless of the
schema type used to declare it); converting the result back to `AgentState(**result)` inside
`build_graph()` before returning it to the caller (rejected — not requested by the spec or the task
description, and would add a conversion step this feature's thin files don't need; every test and
future caller can just read the dict directly).
