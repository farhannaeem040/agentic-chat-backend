# Workflow: build_graph() assembles the agent's graph: one node, reply_to_user, wired from START
# straight to END. Compiled with no checkpointer — this feature's own state does not need to survive
# a restart on its own; our PostgreSQL tables, added in a later feature, take on that job instead
# (docs/decisions/0005-no-langgraph-checkpointer.md).
# Returns: a compiled LangGraph graph, ready to call .invoke(AgentState(...)) on.
# Sample input: build_graph() (no arguments).
# Sample output: a compiled graph whose .invoke(AgentState(message="hello")) returns
#                {'user_id': '', 'message': 'hello', ..., 'answer': 'Not built yet'} (a plain dict —
#                see research.md §3 for why, even though the schema is the AgentState dataclass).
from langgraph.graph import END, START, StateGraph  # StateGraph/START/END = LangGraph's graph-building pieces

from app.agent.nodes.reply_to_user import reply_to_user  # reply_to_user = this feature's one node function
from app.agent.state import AgentState  # AgentState = the schema this graph's state follows


def build_graph():
    graph = StateGraph(AgentState)  # graph = a new, empty graph builder, typed to AgentState's shape
    graph.add_node("reply_to_user", reply_to_user)  # registers the one node under the name "reply_to_user"
    graph.add_edge(START, "reply_to_user")  # START = every run begins at "reply_to_user"
    graph.add_edge("reply_to_user", END)  # END = every run finishes right after "reply_to_user"
    return graph.compile()  # compile() with no checkpointer argument = no save point of its own
