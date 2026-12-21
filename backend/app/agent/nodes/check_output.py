# Workflow: an empty pass-through node for now — returns no update, so AgentState moves through
# untouched. Feature 14 ("Output and reply", docs/roadmap.md row 14) replaces this with real
# behavior: blocking a money answer that claims something that isn't true yet.
# Returns: {} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (ignored entirely for now).
# Sample output: {}
def check_output(state):
    return {}  # {} = an empty update; LangGraph merges nothing in, so state passes through unchanged
