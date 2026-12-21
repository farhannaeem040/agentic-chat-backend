# Data Model: State and one node

`AgentState` is not a persisted entity: no table, no migration, nothing under `app/db/`. It exists
only in memory for the duration of one graph run, unlike `Thread`/`Message`/`Run` from feature 1c3 —
later features (starting with 1d3's chat route) will likely build an `AgentState` from a request and,
eventually, from stored rows, but that mapping is out of scope here.

## AgentState

A plain Python `@dataclass`, defined in `backend/app/agent/state.py`. All nine fields come directly
from spec.md's FR-001; every field has a plain default per FR-002, so `AgentState()` with no
arguments always succeeds.

| Field | Type | Default | Notes |
|---|---|---|---|
| `user_id` | `str` | `""` | FR-001/FR-002. Set only from the verified login token once a caller exists (feature 1d3+); never from message text — recorded here as a rule to follow, not yet enforced by code since nothing sets it yet. |
| `message` | `str` | `""` | FR-001/FR-002. What the user said this turn. |
| `context` | `dict` | `field(default_factory=dict)` | FR-001/FR-002. Information gathered for this turn; empty until a later feature fills it. Uses `default_factory` per research.md §2 so no two states share one dict. |
| `plan` | `list[dict]` | `field(default_factory=list)` | FR-001/FR-002. The steps chosen for this turn; empty until feature 6 (Planner). Uses `default_factory` per research.md §2. |
| `step_index` | `int` | `0` | FR-001/FR-002. Which step of `plan` is current. |
| `results` | `list[dict]` | `field(default_factory=list)` | FR-001/FR-002. Results collected so far; empty until feature 7 (Executor). Uses `default_factory` per research.md §2. |
| `replan_count` | `int` | `0` | FR-001/FR-002. How many times this turn has been replanned. |
| `status` | `str` | `"new"` | FR-001/FR-003. The turn's current status; starts as `"new"` specifically, not just any empty-equivalent value. |
| `answer` | `str` | `""` | FR-001/FR-002/FR-005. The final answer; set to `"Not built yet"` once `reply_to_user` runs (this feature's only node). |

No relationships: `AgentState` stands alone, with no foreign keys and no links to any other entity in
this feature. No state transitions beyond `status` starting at `"new"` — what other values `status`
may take, and when it changes, is left to later features (FR-009 explicitly excludes adding that
logic here).
