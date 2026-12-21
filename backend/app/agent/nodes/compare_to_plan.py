# Workflow: an empty pass-through node for now — returns no update, so AgentState moves through
# untouched. Feature 10 ("Compare to plan", docs/roadmap.md row 10) replaces this with real
# behavior: logging the planned call and the real call, sending a mismatch to the failure path.
# Returns: {} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (ignored entirely for now).
# Sample output: {}
def compare_to_plan(state):
    return {}  # {} = an empty update; LangGraph merges nothing in, so state passes through unchanged
