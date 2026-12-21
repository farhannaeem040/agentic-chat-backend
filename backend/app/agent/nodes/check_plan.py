# Workflow: an empty pass-through node for now — returns no update, so AgentState moves through
# untouched. Feature 6 ("Planner", docs/roadmap.md row 6, which also covers "Check plan") replaces
# this with real behavior: rejecting a plan that uses a disallowed tool.
# Returns: {} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (ignored entirely for now).
# Sample output: {}
def check_plan(state):
    return {}  # {} = an empty update; LangGraph merges nothing in, so state passes through unchanged
