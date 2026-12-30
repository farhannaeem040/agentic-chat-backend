# Workflow: checks AgentState()'s shape and defaults, fully offline — no Docker, no database, no model.
# Returns: nothing; pytest reports pass/fail.
# Sample input: AgentState() (no arguments).
# Sample output: both tests pass when the dataclass matches data-model.md exactly.
import dataclasses  # dataclasses = used to list AgentState's own field names, e.g. dataclasses.fields(...)

from app.agent.state import AgentState  # AgentState = the one dataclass this feature defines

EXPECTED_FIELDS = {  # EXPECTED_FIELDS = every field name mapped to its expected default, from data-model.md
    "user_id": "",
    "user_name": "",
    "role": "",
    "language": "en",
    "message": "",
    "context": {},
    "plan": [],
    "step_index": 0,
    "results": [],
    "replan_count": 0,
    "status": "new",
    "answer": "",
}


def test_agent_state_has_exactly_twelve_fields_with_defaults():
    state = AgentState()  # state = AgentState() with no arguments, e.g. AgentState(user_id='', ...)
    field_names = {f.name for f in dataclasses.fields(state)}  # field_names = e.g. {"user_id", "message", ...}
    assert field_names == set(EXPECTED_FIELDS.keys())  # exactly the twelve names in data-model.md, no more, no fewer
    for name, expected_default in EXPECTED_FIELDS.items():
        assert getattr(state, name) == expected_default  # e.g. state.status == "new"


def test_agent_state_instances_do_not_share_mutable_defaults():
    first = AgentState()  # first = one fresh AgentState()
    second = AgentState()  # second = a separate fresh AgentState()
    first.plan.append({"step": 1})  # mutate only first's plan, e.g. [{"step": 1}]
    assert first.plan == [{"step": 1}]  # first's own plan picked up the change
    assert second.plan == []  # second's plan is untouched — default_factory gave it its own list (research.md §2)
