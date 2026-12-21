# Workflow: checks the one-node graph runs end to end and has exactly the structure this feature
# requires, fully offline — no Docker, no database, no model.
# Returns: nothing; pytest reports pass/fail.
# Sample input: AgentState(message="hello"), and separately a bare AgentState().
# Sample output: all three tests pass when the graph behaves as research.md §3 describes.
from app.agent.graph import build_graph  # build_graph = this feature's one function building the compiled graph
from app.agent.state import AgentState  # AgentState = the state this graph runs on


def test_run_sets_fixed_answer_and_keeps_message():
    graph = build_graph()  # graph = a freshly compiled graph
    result = graph.invoke(AgentState(message="hello"))  # result = the dict LangGraph returns, e.g. {'message': 'hello', 'answer': 'Not built yet', ...}
    assert isinstance(result, dict)  # invoke() returns a plain dict, not an AgentState instance (research.md §3)
    assert result["answer"] == "Not built yet"  # the one node's fixed placeholder answer
    assert result["message"] == "hello"  # the original message is untouched by the run


def test_graph_has_exactly_one_node():
    graph = build_graph()  # graph = a freshly compiled graph
    node_names = set(graph.get_graph().nodes.keys())  # node_names = e.g. {"__start__", "reply_to_user", "__end__"}
    real_nodes = node_names - {"__start__", "__end__"}  # real_nodes = node_names with the two special markers removed
    assert real_nodes == {"reply_to_user"}  # exactly one real node, named "reply_to_user"


def test_run_with_no_message_still_succeeds():
    graph = build_graph()  # graph = a freshly compiled graph
    result = graph.invoke(AgentState())  # result = running on every field left at its default, no message at all
    assert result["answer"] == "Not built yet"  # the node ignores message content entirely, even when there is none
