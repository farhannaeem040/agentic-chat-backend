# Phase 1 Data Model: Chat route

This feature adds no database table (FR-012: no database access) and no new field on the existing
`AgentState` dataclass (from feature 1d1 — unchanged). It adds two small, in-memory request/response
shapes, both Pydantic models living in `backend/app/api/chat.py`.

## ChatRequest

What a caller sends to `POST /api/v1/chat`.

| Field | Type | Required | Constraints | Example |
|---|---|---|---|---|
| `message` | `str` | yes | `min_length=1`, `max_length=4000` (FR-002, FR-003) | `"I was charged twice for invoice INV-1043, please refund the extra payment."` |

- **No other field is accepted.** `model_config = ConfigDict(extra="forbid")` rejects a request body
  containing any key besides `message` — in particular a caller-supplied `user_id` — with a 422
  response (FR-004). This is the field-level implementation of spec.md's Key Entity "Chat request":
  "a single required message, and nothing else."
- An empty string (`""`) fails `min_length=1` and is rejected with 422 (FR-002), matching spec.md's
  Edge Cases: a message field that is present but empty is rejected the same way as one that is
  missing entirely (FastAPI/Pydantic already reject a missing required field the same way).
- A message made only of spaces (for example `"   "`) has a non-zero length and is accepted, per
  spec.md's Assumptions — this feature does not trim or otherwise inspect the message's content.
- A message of exactly 4000 characters is accepted; 4001 or more is rejected (FR-003, spec.md Edge
  Cases).

## ChatResponse

What the route sends back on success.

| Field | Type | Required | Constraints | Example |
|---|---|---|---|---|
| `reply` | `str` | yes | none beyond being a string | `"Not built yet"` |

- Every successful call returns the same fixed value, `"Not built yet"` (FR-005) — this is the
  existing placeholder answer `AgentState`'s `reply_to_user` node has set since feature 1d1, passed
  straight through by `run_chat()` (see research.md §2–3). This feature does not change what value
  the answer holds, only how a caller reaches it.
- This is spec.md's Key Entity "Chat reply": "a single reply field, currently always the fixed
  placeholder text from earlier features."

## Existing entities this feature reuses, unchanged

- **`AgentState`** (`backend/app/agent/state.py`, from feature 1d1): `run_chat()` constructs one
  instance per call, `AgentState(user_id="anonymous", message=message)`, leaving every other field
  (`context`, `plan`, `step_index`, `results`, `replan_count`, `status`, `answer`) at its existing
  default. No field is added, removed, or renamed by this feature.
- **The compiled graph** (`backend/app/agent/graph.py`'s `build_graph()`, from feature 1d2): called
  once, at `chat_service.py` module import time, and invoked once per chat request thereafter. Its
  own eleven nodes and their order are unchanged by this feature.

## Validation error shape

A 422 response from either `min_length`, `max_length`, or `extra="forbid"` failing uses FastAPI's own
default validation-error response body — the same shape the project already produces for any other
route's invalid input (spec.md's Assumptions: "this spec does not need to invent a new rejection
format"). This feature does not define a custom error schema.
