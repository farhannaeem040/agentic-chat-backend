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
    # Every other field is still at its 1d1 default — the ten new, empty nodes changed nothing (FR-005).
    assert result["user_id"] == ""
    assert result["context"] == {}
    assert result["plan"] == []
    assert result["step_index"] == 0
    assert result["results"] == []
    assert result["replan_count"] == 0
    assert result["status"] == "new"


def test_graph_has_the_eleven_main_path_nodes_in_order():
    graph = build_graph()  # graph = a freshly compiled graph
    node_names = list(graph.get_graph().nodes.keys())  # node_names = e.g. ["__start__", "check_input", ..., "__end__"]
    assert node_names == [  # exactly these thirteen entries, in exactly this order (FR-001/FR-002, research.md §2)
        "__start__",
        "check_input",
        "context_builder",
        "planner",
        "check_plan",
        "executor",
        "check_permission",
        "run_tool",
        "check_tool_result",
        "compare_to_plan",
        "check_output",
        "reply_to_user",
        "__end__",
    ]


def test_run_with_no_message_still_succeeds():
    graph = build_graph()  # graph = a freshly compiled graph
    result = graph.invoke(AgentState())  # result = running on every field left at its default, no message at all
    assert result["answer"] == "Not built yet"  # the node ignores message content entirely, even when there is none
    assert result["message"] == ""  # still at its default — nothing along the chain set a message
