# Phase 1 Data Model: Protect the chat route

No database table is added or changed (spec: Storage N/A). No new type is introduced either —
this feature's one "entity" is a *use* of a shape feature 2a already defined.

## `TokenResult` (unchanged, from `app.gateway.token`, feature 2a)

| Field | Type | Notes |
|---|---|---|
| `user_id` | `str` | Read by `get_current_caller`, then passed to `run_chat` as its `user_id` argument. Example: `"cus_8812"`. |
| `role` | `str` | Read by `get_current_caller` (verification requires it to exist), but this feature never passes it anywhere further (spec FR-006). Example: `"customer"`. |

This feature adds no field to `TokenResult` and no new dataclass — `get_current_caller` returns
feature 2a's existing type unchanged.

## Unauthorized refusal (new, conceptual — not a Python type)

The one fixed shape every case in spec FR-002 produces. Not a dataclass or exception class of its
own; it is simply the arguments to one `HTTPException` call in `get_current_caller`:

| Part | Value | Notes |
|---|---|---|
| Status code | `401` | Always, for every case in FR-002. |
| Body | `{"detail": "Unauthorized"}` | FastAPI's default `HTTPException` JSON shape, with `detail="Unauthorized"` — never varies by which check failed. |
| Header | `WWW-Authenticate: Bearer` | Always present, telling a caller what scheme is expected. |

## Relationship

```text
Authorization header  ──►  get_current_caller()  ──►  TokenResult (user_id, role)
  (e.g. "Bearer <jwt>")           │                         │
                                  │                         └──► run_chat(message, user_id=caller.user_id)
                                  │                              (role is never passed further)
                                  └────────────►  raises HTTPException(401, "Unauthorized",
                                                   headers={"WWW-Authenticate": "Bearer"})
                                                   — for a missing header, wrong scheme, empty
                                                   token, or anything read_token() itself rejects
```

`get_current_caller` is the only new code path. `read_token` (feature 2a) is called unchanged,
with its own `TokenRejected` caught and translated into the one `HTTPException` shape above — the
caller of `get_current_caller` (FastAPI's dependency resolution) never sees a `TokenRejected`
directly.

No state transition, no persisted entity, and no change to `threads`/`messages`/`runs` (feature 1)
or any other table.
