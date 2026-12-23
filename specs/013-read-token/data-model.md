# Phase 1 Data Model: Read a token

No database table is added or changed by this feature (spec: Storage N/A). The two shapes below
are plain in-process Python types, both new in `backend/app/gateway/token.py`.

## `TokenResult`

The caller's identity, learned only from a token that passed every check in spec FR-003 and
FR-005.

| Field | Type | Notes |
|---|---|---|
| `user_id` | `str` | The token's own `sub` claim. Non-empty, always a string (spec FR-002, Edge Cases). Example: `"cus_8812"`. |
| `role` | `str` | The token's own `role` claim. Non-empty, always a string (spec FR-002, Edge Cases). Example: `"customer"`. |

**Shape**: a plain `@dataclass`, matching every other small state-holding type in this project
(e.g. `AgentState` in `app/agent/state.py`). No methods, no validation logic of its own — all
validation happens in `read_token` before one is ever constructed, so a `TokenResult` instance is
always already trustworthy by construction.

**Lifecycle**: created once, by `read_token`, and handed back to the caller. Nothing in this
feature stores one anywhere; what a later feature (2b) does with it is out of this feature's scope.

## `TokenRejected`

The one outcome for every bad token (spec FR-006).

| Field | Type | Notes |
|---|---|---|
| (message) | `str` | Always the one fixed string, `"token rejected"` — never the token, never the secret, never which specific check failed (spec FR-007). |

**Shape**: a plain `class TokenRejected(Exception):` with no extra fields — the project's existing
pattern for a dedicated, catchable error (compare `TokenRejected` is the first of its kind in this
project; later features, e.g. the `Denied` path in feature 8, may follow the same shape).

**Lifecycle**: raised by `read_token`, always with `raise TokenRejected("token rejected") from
None` (research.md Decision 4), and otherwise never constructed or re-raised.

## Relationship

`read_token(token: str) -> TokenResult` is the only place either type is created:

```text
token: str  ──►  read_token()  ──►  TokenResult(user_id, role)   # every check passed
                       │
                       └────────►  raises TokenRejected("token rejected")  # anything failed
```

No other entity, table, or state transition is introduced.
