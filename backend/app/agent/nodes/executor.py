# Workflow: an empty pass-through node for now — returns no update, so AgentState moves through
# untouched. Feature 7 ("Executor", docs/roadmap.md row 7) replaces this with real behavior: running
# the plan one step at a time, saving each step's status.
# Returns: {} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (ignored entirely for now).
# Sample output: {}
def executor(state):
    return {}  # {} = an empty update; LangGraph merges nothing in, so state passes through unchanged
