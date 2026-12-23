# Phase 1 Data Model: Rate limit

No database table is added or changed (spec: Storage N/A, and explicitly out of scope — the count
is deliberately process-local memory, not persisted state). The two shapes below are plain
in-process Python types, both new in `backend/app/gateway/rate_limit.py`.

## `RateLimiter`

The one class holding every verified caller's own recent request history.

| Member | Type | Notes |
|---|---|---|
| `max_per_minute` | `int` | The configured limit (spec FR-001, FR-010). Example: `20`. |
| `_clock` | `Callable[[], float]` | Defaults to `time.monotonic`; swappable in tests (research.md Decision 6). |
| `_lock` | `threading.Lock` | Guards the one shared dict below, since requests may be handled on more than one thread. |
| `_requests` | `dict[str, list[float]]` | One entry per user id currently inside the window; each value is that user's own request timestamps, oldest first. A user with none left in the window has no entry at all (spec Edge Cases). |

**Method**: `check(user_id: str) -> int | None`

- First, prunes **every** user id currently in `_requests` (not only `user_id`) down to only the
  timestamps still inside the trailing 60-second window, and removes any user id whose list is now
  empty entirely (research.md Decision 7 — a whole-dict sweep on every call, not lazy per-key
  pruning, is what actually makes "memory does not grow forever" true for a caller who has stopped
  sending requests altogether, not only for one who keeps calling).
- Then, for `user_id` specifically: if fewer than `max_per_minute` timestamps remain (after the
  sweep above): appends the current time and returns `None` (allowed — spec FR-001).
- Otherwise: returns the whole number of seconds (rounded up, minimum 1) until the oldest of
  `user_id`'s own timestamps ages out of the window, **without** appending the current time
  (refused, not counted — spec FR-002, FR-003).

**Shape**: a plain class, not a dataclass, since it holds mutable, lock-guarded state rather than a
simple bag of values (unlike `TokenResult` in feature 2a, which is read-only once built).

**Lifecycle**: one instance, `limiter`, is created once at module import time, built from
`Settings().rate_limit_per_minute` — the same "build once at import, not per call/request" pattern
`chat_service.py`'s `_compiled_graph` and feature 2a/2b's own module-level objects already follow.

## Rate-limit refusal (conceptual — not a Python type)

The one fixed shape every refusal under spec FR-002 produces — the arguments to one
`HTTPException` call in `enforce_rate_limit`, the same pattern feature 2b's `_unauthorized()`
established for the 401 case:

| Part | Value | Notes |
|---|---|---|
| Status code | `429` | Always, for every refusal. |
| Body | `{"detail": "Too many requests"}` | Never the token, the secret, or the user id (spec FR-004). |
| Header | `Retry-After: <n>` | `<n>` = the whole-second wait `RateLimiter.check()` returned, as a string. |

## Relationship

```text
caller.user_id  ──►  limiter.check(user_id)  ──►  None (allowed; request recorded)
                            │                            │
                            │                            └──► route proceeds to body validation
                            │
                            └──►  int (refused; NOT recorded)
                                   │
                                   └──► raises HTTPException(429, "Too many requests",
                                                              headers={"Retry-After": str(n)})
```

`enforce_rate_limit` is the only code that ever calls `limiter.check()`. No other entity, table, or
state transition is introduced; `TokenResult` (feature 2a) passes through `enforce_rate_limit`
unchanged, exactly as it already passed through `get_current_caller` unchanged in feature 2b.
