# Workflow: an empty pass-through node for now — returns no update, so AgentState moves through
# untouched. Feature 10 ("Tools", docs/roadmap.md row 10) replaces this with real behavior: calling a
# tool such as get_payment_attempts, with a timeout.
# Returns: {} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (ignored entirely for now).
# Sample output: {}
def run_tool(state):
    return {}  # {} = an empty update; LangGraph merges nothing in, so state passes through unchanged
