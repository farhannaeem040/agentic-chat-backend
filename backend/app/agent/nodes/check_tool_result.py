# Workflow: an empty pass-through node for now — returns no update, so AgentState moves through
# untouched. Feature 10 ("Tools", docs/roadmap.md row 10, which also covers "Check tool result")
# replaces this with real behavior: removing a hidden instruction found in a tool's result.
# Returns: {} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (ignored entirely for now).
# Sample output: {}
def check_tool_result(state):
    return {}  # {} = an empty update; LangGraph merges nothing in, so state passes through unchanged
