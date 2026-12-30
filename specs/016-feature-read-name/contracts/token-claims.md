# Contract addition: accepted token claims

This documents only what feature 4a adds on top of `013-read-token`'s original contract for
`read_token()` (and, through it, `get_current_caller()`/`enforce_rate_limit()` in
`backend/app/api/auth.py`) — it does not repeat that contract's own table in full.

## Claims, after this feature

| Claim | Required? | Accepted values | What an invalid value does |
|---|---|---|---|
| `sub` | yes (unchanged, feature 2a) | any non-empty string | refused |
| `role` | yes (unchanged, feature 2a) | any non-empty string | refused |
| `exp` | yes (unchanged, feature 2a) | a timestamp not already in the past | refused |
| `name` | **yes — new in this feature** | any non-empty string | refused |
| `language` | **optional — new in this feature** | exactly `"en"` or exactly `"ar"`, when present | refused if present with any other value; absent becomes `"en"` |

## Refusal shape — unchanged

Every refusal above — new or pre-existing — raises the same `TokenRejected("token rejected")` from
`read_token()`, and surfaces through `get_current_caller()` as the same fixed
`HTTPException(401, detail="Unauthorized", headers={"WWW-Authenticate": "Bearer"})` feature 2b
already defined. Nothing in this feature adds a new status code, a new response shape, or any
detail that would let a caller tell a missing-name token apart from an expired one.

## What now reaches the caller's identity — unchanged route, wider `TokenResult`

`POST /api/v1/chat` itself gains no new parameter, no new response field, and no new status code.
`TokenResult` — the object `get_current_caller()`/`enforce_rate_limit()` hand to the route — gains
`user_name` and `language` alongside the existing `user_id` and `role`; the route reads all four
to build the turn's `AgentState`, never from the request body (already enforced by `ChatRequest`'s
existing `extra="forbid"`).

## Example

A token built for the project's own example customer, now also carrying a name and a language:

```json
{"sub": "cus_8812", "name": "Sara Khan", "role": "customer", "language": "ar", "exp": 1798019524}
```

reads as:

```python
TokenResult(user_id="cus_8812", role="customer", user_name="Sara Khan", language="ar")
```

The same token with no `language` claim at all reads with `language="en"` instead of `"ar"` —
every other field unchanged.
