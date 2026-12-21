# Workflow: an empty pass-through node for now — returns no update, so AgentState moves through
# untouched. Feature 8 ("Permission and Denied", docs/roadmap.md row 8) replaces this with real
# behavior: denying a step the user has no right to do, with an audit entry.
# Returns: {} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (ignored entirely for now).
# Sample output: {}
def check_permission(state):
    return {}  # {} = an empty update; LangGraph merges nothing in, so state passes through unchanged
