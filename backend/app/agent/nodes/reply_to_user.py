# Workflow: the graph's last node. Called once per run with the current AgentState; returns a plain
# dict of the fields to update (LangGraph merges this into the state — see graph.py).
# Returns: {"answer": "Not built yet"} — always, regardless of what state holds.
# Sample input: AgentState(message="hello") (state's other fields are ignored entirely).
# Sample output: {"answer": "Not built yet"}
def reply_to_user(state):
    # This node does not look at state at all yet — there is no real logic to run. Feature 14 replaces
    # this fixed answer with the real reply, once the nodes before it do real work.
    return {"answer": "Not built yet"}  # the update LangGraph applies to the state's "answer" field
