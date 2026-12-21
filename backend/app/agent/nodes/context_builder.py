# Workflow: an empty pass-through node for now — returns no update, so AgentState moves through
# untouched. Feature 4 ("Context builder", docs/roadmap.md row 4) replaces this with real behavior:
# building the system prompt, recent history and the tools the user's role may use.
# Returns: {} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (ignored entirely for now).
# Sample output: {}
def context_builder(state):
    return {}  # {} = an empty update; LangGraph merges nothing in, so state passes through unchanged
