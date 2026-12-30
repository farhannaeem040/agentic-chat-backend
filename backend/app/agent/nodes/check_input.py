# Workflow: an empty pass-through node for now — returns no update, so AgentState moves through
# untouched. Feature 3 ("Check input", docs/roadmap.md row 3) replaces this with real behavior:
# blocking prompt injection before anything else runs. It is deferred, and no input is masked
# (docs/nodes/03-check-input.md).
# Returns: {} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (ignored entirely for now).
# Sample output: {}
def check_input(state):
    return {}  # {} = an empty update; LangGraph merges nothing in, so state passes through unchanged
