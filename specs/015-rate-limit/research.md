# Phase 0 Research: Rate limit

## Decision 1: `enforce_rate_limit` depends on `get_current_caller`, confirmed by hand to preserve 401 → 429 → 422 ordering

**Decision**: `enforce_rate_limit(caller: TokenResult = Depends(get_current_caller)) -> TokenResult`
is itself a FastAPI dependency, declared on the chat route in place of `get_current_caller`
directly: `caller: TokenResult = Depends(enforce_rate_limit)`.

**Rationale**: Spec FR-007 requires the rate-limit check to run only after the token is verified
and before the body is validated; FR-008 requires a request that passes the rate check but fails
body validation to still count. This was checked by hand with a throwaway FastAPI app, two nested
dependencies (`dep1` raising 401 unconditionally, `dep2` depending on `dep1` and raising 429
unconditionally) and a body model with `extra="forbid"`: a request with no `Authorization` header
and an empty body returned **401**, not 429 or 422 — `dep1` never even let `dep2` run. A request
with a header (so `dep1` passed) and an empty body returned **429**, not 422 — `dep2` ran, and
raised, before the body was ever parsed. This confirms FastAPI resolves a chain of nested
`Depends()` in dependency order, each one fully running (and able to raise) before the route's own
body parameter is validated — exactly the ordering guarantee feature 2b's own research.md Decision
1 already established for one dependency, now shown to hold through a second, nested one too.
Because `enforce_rate_limit` calls `limiter.check(caller.user_id)` itself, a request that is
*allowed* (not refused) is recorded as counted at that point — before body validation runs — so a
later 422 still leaves the count incremented, satisfying FR-008 with no extra bookkeeping.

**Alternatives considered**:
- *A single dependency doing both the token check and the rate check*: rejected — would duplicate
  feature 2b's `get_current_caller` or require restructuring it, when nesting one dependency inside
  another gets the same ordering guarantee for free, with each function staying single-purpose.
- *Checking the limit inside the route function body*: rejected — the body would already be parsed
  and validated by the time the route function runs, so FR-007's ordering could not be met.
- *Global middleware*: rejected for the same reason as feature 2b's own Decision 1 — it would need
  its own path-based exclusion list to keep `/healthz` and `/readyz` untouched (spec FR-009), where
  a route-scoped dependency needs none.

## Decision 2: `enforce_rate_limit` lives beside `get_current_caller`, in the existing `auth.py`

**Decision**: No new API-layer file. `enforce_rate_limit` is added to `backend/app/api/auth.py`,
the same file feature 2b's `get_current_caller` already lives in.

**Rationale**: Both functions are small, single-purpose FastAPI dependencies whose entire job is to
gate a route before its body is ever validated — one on identity, one on pace. Splitting them into
two files would not make either one clearer, and would add a file CLAUDE.md's Folders line would
need to track for no behavioral reason. The user-facing feature description itself offered this
file as the default option.

**Alternatives considered**:
- *A new `backend/app/api/rate_limit.py`*: rejected — would mirror `auth.py`'s existing shape with
  one more function, at the cost of one more file to open to see every pre-body-validation gate a
  route can have.

## Decision 3: `RateLimiter` lives in `gateway/`, as a second file alongside `token.py`

**Decision**: `backend/app/gateway/rate_limit.py` holds the `RateLimiter` class and the one
module-level `limiter` instance. No new top-level layer; the layer-rule table needs no edit —
`gateway` already may import `core` only (feature 2a), and `api` already may import `gateway`
(feature 2b).

**Rationale**: `gateway/` already exists to hold framework-agnostic, pre-route logic that
identifies or paces a caller — `token.py` (who is this) and `rate_limit.py` (how often may they
call) are the same kind of thing, distinct from `api/`'s FastAPI-specific glue (headers, responses,
dependency wiring). Keeping the rate limiter itself free of any FastAPI import also means its own
unit tests (building a standalone `RateLimiter` instance) need no HTTP machinery at all.

**Alternatives considered**:
- *Inside `core/`*: rejected, for the same reason feature 2a rejected it for `read_token` — `core/`
  is described as general, cross-cutting utilities ("config, logging, masking"), not a
  project-specific per-user counter.
- *Inside `policy/`*: `policy/` does not exist yet (it arrives with feature 8); even once it does,
  rate limiting is about pace, not about what an already-known caller is permitted to do — the
  same distinction feature 2a drew between `gateway/` and `policy/` for identity vs. permission.

## Decision 4: One autouse `conftest.py` fixture resets the shared limiter's state before every test

**Decision**: `backend/tests/conftest.py` gains one `@pytest.fixture(autouse=True)` function that
runs before every test in the whole suite, clearing the one shared `limiter`'s recorded request
history (for every user, not just `cus_8812`) back to empty.

**Rationale**: The module-level `limiter` (Decision 3) is built once, at import time, and lives for
the entire `pytest` process — exactly as the feature requires in production (one shared instance
per running process). Several existing tests (`test_chat_route.py`, `test_api_auth.py`) already
send chat requests as the project's own example customer, `cus_8812`; across an entire test
session, their combined count would eventually exceed the default `RATE_LIMIT_PER_MINUTE` (20) and
start failing with 429 for a reason that has nothing to do with what any of those individual tests
actually check. Resetting the limiter's recorded requests before every test — not after — keeps
each test's own view of "how many requests has this user made" independent of execution order and
of how many other tests ran first, matching this project's existing pattern of environment-setting
fixtures in the same file.

**Alternatives considered**:
- *Resetting only in the tests that specifically test rate limiting*: rejected — every other
  existing test that happens to send a chat request as `cus_8812` would remain a latent, order-
  dependent failure waiting to happen the moment enough such tests accumulate (spec Assumptions
  explains this risk is already real today, not hypothetical, given how many tests already send
  that one example customer's requests).
- *Rebuilding the whole `limiter` object before every test*: equivalent in effect to clearing its
  state, but clearing the existing instance's own recorded requests is simpler and does not depend
  on re-reading `Settings()` on every single test.

## Decision 5: The wait time is computed with `math.ceil`, with an explicit floor of 1

**Decision**: `RateLimiter.check()` computes the remaining wait as
`max(1, math.ceil(oldest_request_time + 60 - now))` whenever a request is refused.

**Rationale**: Spec FR-002 requires the wait to be reported in whole seconds, rounded up, and never
less than one — even when a caller is refused with, say, 0.2 seconds technically remaining in the
window, they are still told to wait one second, never zero (a caller told "wait 0 seconds" would
reasonably retry immediately, defeating the limit). `math.ceil` handles the rounding; the explicit
`max(1, ...)` handles the floor for the edge case where the remaining time is already positive but
less than one whole second, or (defensively) if clock skew ever made it computed as zero or
negative.

## Decision 6: `RateLimiter`'s clock is a constructor argument, not a per-call one

**Decision**: `RateLimiter.__init__(self, max_per_minute: int, clock: Callable[[], float] =
time.monotonic)` stores `clock` as a plain instance attribute (e.g. `self._clock`), used by every
call to `check()`. Tests substitute it either by constructing a fresh `RateLimiter` with a fake
clock directly (for the class's own unit tests), or by `monkeypatch.setattr(limiter, "_clock",
fake)` on the one shared module-level instance (for route-level tests) — `monkeypatch` reverts this
automatically at the end of each test, so the shared instance is never left with a fake, frozen
clock for a later, unrelated test.

**Rationale**: A constructor argument (rather than a parameter on `check()` itself) means every
call against one `RateLimiter` instance consistently agrees on "now," which matches how the real,
production instance is used — one clock, for the life of the process. `time.monotonic` is used
over `time.time()` because it can never run backward or jump from a system clock adjustment,
which a sliding window's age-out math depends on.

**Alternatives considered**:
- *A `now` parameter on `check(user_id, now)`*: rejected — would make every real call site
  (`enforce_rate_limit`) responsible for sourcing "now" itself, not actually simpler than a
  constructor-level default, and would allow two calls in a row to disagree about "now" by
  accident, which a single stored clock function cannot.

## Decision 7: Every `check()` call sweeps the whole dict, not just the calling user's own entry

**Decision**: Before deciding the current caller's own request, `check()` prunes **every** user id
already in `_requests`, removing any whose list of still-valid timestamps becomes empty — not only
the one `user_id` being checked right now.

**Rationale**: Spec Edge Cases says a caller who stops sending requests entirely is not specially
tracked any longer, and the feature description says this exists "so memory does not grow forever."
A design that only ever prunes the *current* caller's own entry, as part of deciding whether to let
their own request through, can never actually observe a key disappear and stay gone: the moment
that caller's own list is found empty, they are — by definition — under the limit, so the very same
call immediately appends a fresh timestamp and recreates the entry. A caller who stops calling
altogether would then keep an ever-stale, never-pruned entry forever, since nothing else ever
touches their key — the opposite of the stated goal. Sweeping every key on every call (cheap at
this feature's expected scale — a handful of concurrent users, one small dictionary) means any
abandoned caller's entry is cleaned up the next time *anyone* calls `check()`, not only if they
call it themselves.

**Alternatives considered**:
- *Lazy, per-key-only pruning* (only ever touch `user_id`'s own list): rejected — as reasoned
  above, it cannot make an abandoned caller's key actually disappear, only ever re-populate it.
- *A background sweep thread or scheduled cleanup*: rejected — adds a whole new kind of moving
  part (thread lifecycle, shutdown handling) to what the feature description asks to be "one
  plain class"; a sweep that piggybacks on the lock this class already takes for every real call
  is simpler and needs nothing extra to start, stop, or test.
