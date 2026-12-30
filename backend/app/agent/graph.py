# Workflow: build_graph() assembles the agent's graph from one plain, ordered list, NODES, of
# (name, function) pairs — the project's full main path, from the first check to the final reply —
# so the order is visible in one place rather than spread across many add_edge calls. Every node but
# the last is still empty (feature 1d2); the last, reply_to_user, keeps the fixed placeholder answer
# from feature 1d1. Compiled with no checkpointer — our PostgreSQL tables, added in a later feature,
# take on that job instead (docs/decisions/0005-no-langgraph-checkpointer.md).
# Returns: a compiled LangGraph graph, ready to call .invoke(AgentState(...)) on.
# Sample input: build_graph() (no arguments).
# Sample output: a compiled graph whose .invoke(AgentState(message="hello")) returns
#                {'message': 'hello', ..., 'answer': 'Not built yet'} (a plain dict — research.md §3).
from langgraph.graph import END, START, StateGraph  # StateGraph/START/END = LangGraph's graph-building pieces

from app.agent.nodes.check_input import check_input  # check_input = empty for now, feature 3 fills it in
from app.agent.nodes.check_output import check_output  # check_output = empty for now, feature 15 fills it in
from app.agent.nodes.check_permission import check_permission  # check_permission = empty for now, feature 9 fills it in
from app.agent.nodes.check_plan import check_plan  # check_plan = empty for now, feature 7 fills it in
from app.agent.nodes.check_tool_result import check_tool_result  # check_tool_result = empty for now, feature 10 fills it in
from app.agent.nodes.compare_to_plan import compare_to_plan  # compare_to_plan = empty for now, feature 11 fills it in
from app.agent.nodes.context_builder import context_builder  # context_builder = empty for now, feature 5 fills it in
from app.agent.nodes.executor import executor  # executor = empty for now, feature 8 fills it in
from app.agent.nodes.planner import planner  # planner = empty for now, feature 7 fills it in
from app.agent.nodes.reply_to_user import reply_to_user  # reply_to_user = sets the fixed placeholder answer (feature 1d1)
from app.agent.nodes.run_tool import run_tool  # run_tool = empty for now, feature 10 fills it in
from app.agent.state import AgentState  # AgentState = the schema this graph's state follows

# NODES = the whole main path, in order, from the first check to the final reply — one place to see
# the entire chain, e.g. NODES[0] == ("check_input", check_input).
NODES = [
    ("check_input", check_input),
    ("context_builder", context_builder),
    ("planner", planner),
    ("check_plan", check_plan),
    ("executor", executor),
    ("check_permission", check_permission),
    ("run_tool", run_tool),
    ("check_tool_result", check_tool_result),
    ("compare_to_plan", compare_to_plan),
    ("check_output", check_output),
    ("reply_to_user", reply_to_user),
]


def build_graph():
    graph = StateGraph(AgentState)  # graph = a new, empty graph builder, typed to AgentState's shape
    for name, fn in NODES:  # name = e.g. "check_input"; fn = e.g. the check_input function
        graph.add_node(name, fn)  # registers each node under its own name, in NODES's order
    graph.add_edge(START, NODES[0][0])  # START = every run begins at NODES[0], e.g. "check_input"
    for i in range(len(NODES) - 1):  # i = 0, 1, 2, ... up to the second-to-last index in NODES
        current_name = NODES[i][0]  # current_name = the node at this position, e.g. "check_input"
        next_name = NODES[i + 1][0]  # next_name = the very next node, e.g. "context_builder"
        graph.add_edge(current_name, next_name)  # chains each node straight to the next, in NODES's order
    graph.add_edge(NODES[-1][0], END)  # END = every run finishes right after NODES[-1], e.g. "reply_to_user"
    return graph.compile()  # compile() with no checkpointer argument = no save point of its own
