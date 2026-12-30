# Workflow: run_chat() is the one function the api layer is allowed to call for a chat request. It
# builds the agent's starting state, runs the compiled graph, and returns the final answer text —
# every bit of logic the route in app/api/chat.py itself does not hold. The compiled graph
# (_compiled_graph below) is built once, when this module is first imported at app startup, not
# fresh for every call to run_chat() (FR-008). app_env is read fresh from Settings() on every call
# instead (research.md §4), so the debug-log gate below always sees the real, current environment.
# Returns: run_chat() returns the answer text as a plain string.
# Sample input: run_chat("I was charged twice for invoice INV-1043, please refund the extra payment.",
#               user_id="cus_8812", user_name="Sara Khan", role="customer", language="ar")
# Sample output: "Not built yet"
from app.agent.graph import build_graph  # build_graph = assembles the compiled graph, called once below
from app.agent.state import AgentState  # AgentState = the one shape the graph's state follows
from app.core.config import Settings  # Settings = reads APP_ENV fresh, e.g. Settings().app_env == "local"
from app.core.logging import log_message_for_debug  # log_message_for_debug = the one free-text log line

_compiled_graph = build_graph()  # built once, at import time, e.g. a graph with 11 nodes, not per call


def run_chat(message: str, user_id: str, user_name: str = "", role: str = "", language: str = "en") -> str:
    # message = e.g. "I was charged twice for invoice INV-1043, please refund the extra payment."
    # user_id = e.g. "cus_8812"; always the caller's own verified identity (feature 2b), never a
    # placeholder and never read by this function from anywhere but this argument
    # user_name = e.g. "Sara Khan"; role = e.g. "customer"; language = e.g. "ar" — all three always
    # the caller's own verified token claims (feature 4a), never read from anywhere else
    app_env = Settings().app_env  # app_env = e.g. "local", "test" or "prod"; read fresh every call
    log_message_for_debug(message, app_env)  # writes the full message at DEBUG level, outside prod only

    state = AgentState(
        user_id=user_id, user_name=user_name, role=role, language=language, message=message
    )  # state = e.g. AgentState(user_id="cus_8812", user_name="Sara Khan", role="customer", language="ar", message="hello")

    result = _compiled_graph.invoke(state)  # result = e.g. {"message": "hello", ..., "answer": "Not built yet"}
    return result["answer"]  # answer = e.g. "Not built yet"; the text this function returns to its caller
