# Workflow: AgentState() is created once per conversation turn and carried through the graph. Every
# field has a plain default so AgentState() with no arguments always succeeds.
# Returns: an AgentState instance; nothing is persisted yet (no table, no row) — this feature only
# defines its shape.
# Sample input: AgentState() (no arguments) or AgentState(message="hello").
# Sample output: AgentState(user_id='', user_name='', role='', language='en', message='hello',
#                context={}, plan=[], step_index=0, results=[], replan_count=0, status='new',
#                answer='').
from dataclasses import dataclass, field  # field = needed for default_factory, see context/plan/results below


@dataclass
class AgentState:
    # user_id = e.g. "cus_8812"; set only from the verified login token once a caller exists
    # (feature 1d3+) — never from the message text, per CLAUDE.md's non-negotiable rule.
    user_id: str = ""

    # user_name = e.g. "Sara Khan"; set only from the verified login token's "name" claim.
    # Nothing in the graph reads this yet (feature 4a only makes it arrive).
    user_name: str = ""

    # role = e.g. "customer"; set only from the verified login token's "role" claim.
    # Nothing in the graph reads this yet (feature 4a only makes it arrive).
    role: str = ""

    # language = e.g. "ar"; set only from the verified login token's "language" claim, or "en" if
    # the token had none. Nothing in the graph reads this yet (feature 4a only makes it arrive).
    language: str = "en"

    # message = e.g. "hello"; what the user said this turn.
    message: str = ""

    # context = e.g. {"recent_history": [...]}; info gathered for this turn.
    # default_factory=dict calls dict() fresh for every new AgentState(); a plain "= {}" default
    # would instead be one single dict object, evaluated once, and shared by every instance that
    # doesn't override it — so appending to one state's context would silently change every other
    # state's context too (research.md §2).
    context: dict = field(default_factory=dict)

    # plan = e.g. [{"step": 1, "tool": "get_payment_attempts"}]; the steps chosen for this turn.
    # default_factory=list, for the same reason as context above: each AgentState() gets its own
    # independent list, never one shared by accident.
    plan: list[dict] = field(default_factory=list)

    # step_index = e.g. 0; which step of plan is current.
    step_index: int = 0

    # results = e.g. [{"step": 1, "output": "..."}]; results collected so far.
    # default_factory=list, same reasoning as plan above.
    results: list[dict] = field(default_factory=list)

    # replan_count = e.g. 0; how many times this turn has been replanned.
    replan_count: int = 0

    # status = e.g. "new"; a freshly created turn always starts here.
    status: str = "new"

    # answer = e.g. ""; the final answer, set once the graph has run (this feature's one node sets
    # it to the fixed text "Not built yet").
    answer: str = ""
