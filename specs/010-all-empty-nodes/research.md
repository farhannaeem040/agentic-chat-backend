# Research: All empty nodes

## 1. What "an empty update" means in code

**Decision**: Every new node function has the exact shape `def <name>(state): return {}` — one
line of real logic, a plain empty dict.

**Rationale**: LangGraph's own node contract (already used by `reply_to_user` in feature 1d1, which
returns `{"answer": "Not built yet"}`) is: a node receives the current state and returns a dict of
the fields to *change*; LangGraph merges that dict into the state and leaves every field the dict
doesn't mention untouched. Returning `{}` therefore changes nothing at all — exactly what spec.md's
FR-003 ("pass every value of the request through completely unchanged") asks for, using the same
mechanism `reply_to_user` already relies on, not a new one.

**Alternatives considered**: Having each empty node return a full copy of `state` as a dict (e.g.
`dataclasses.asdict(state)`) (rejected — unnecessary work on every call, and risks accidentally
"changing" a field by re-serializing it slightly differently; `{}` is simpler and unambiguous);
having each node take `state` and return it unmodified as an `AgentState` instance rather than a dict
(rejected — contradicts 1d1's research.md §3 finding that LangGraph normalizes everything to a dict
internally regardless of what a node returns, so returning the dataclass instance instead of `{}`
would not be the idiomatic or consistent choice here).

## 2. How to verify the 11-node chain's exact order automatically

**Decision**: Two checks, both confirmed by actually building a small multi-node graph locally and
inspecting the compiled result:
1. `compiled.get_graph().nodes.keys()` — a Python `dict`'s keys, which preserve insertion order —
   gives the full list including the two special markers, e.g.
   `['__start__', 'a', 'b', 'c', '__end__']` for a 3-node chain built in that order.
2. `compiled.get_graph().edges` — a list of `Edge(source, target, data, conditional)` entries, one
   per hop, e.g. `[Edge('__start__', 'a', ...), Edge('a', 'b', ...), Edge('b', 'c', ...), Edge('c', '__end__', ...)]`
   for that same chain.

Either is sufficient on its own to prove the order; using the node-key list (option 1) is simplest
for this feature's own test, since it reads as one direct list-equality assertion against the
documented eleven names (plus the two markers).

**Rationale**: Checked directly rather than assumed: a throwaway three-node graph was built with
`StateGraph(S)`, nodes `a`, `b`, `c` added in that order via a loop over a `NODES`-style list (the
same pattern this feature's own `graph.py` will use), and edges chained `START → a → b → c → END`.
`get_graph().nodes.keys()` returned the names in exactly the order they were added, and
`get_graph().edges` returned the exact chain of hops in order — confirming both approaches work and
that LangGraph does not silently reorder anything.

**Alternatives considered**: Running the graph and inferring order from which fields changed when
(rejected — every node in this feature changes nothing, so there's no observable side effect per
step to infer order from; the structure itself, not a run's result, is what must be checked);
inspecting `compiled.get_graph().to_json()` or a rendered diagram (rejected — `nodes.keys()` and
`edges` are already plain Python objects, simpler to assert against directly in a test than parsing
a serialized or image representation).
