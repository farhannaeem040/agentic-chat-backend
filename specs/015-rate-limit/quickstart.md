# Quickstart: Rate limit

How to prove this feature works, end to end, after it is implemented. Everything here runs
offline — no database, no Docker, no model provider, and no real waiting (every test uses a
controllable, fake clock).

## Prerequisites

- Features 2a and 2b are in place: a valid bearer token reaches the chat route.
- No new package to install for this feature (plan.md Primary Dependencies).
- `backend/.env` and `backend/.env.example` both gain `RATE_LIMIT_PER_MINUTE=20` (or your own
  value, at least 1) — this one is not a secret and may be shown.

## 1. Run the `RateLimiter` class's own tests, in isolation

```powershell
cd backend
uv run pytest tests/test_rate_limit.py -v
```

**Expected**: a standalone `RateLimiter` instance, built directly in the test file with a small
limit and a fake clock, proves: exactly `max_per_minute` requests from one user are allowed; the
next is refused with the correct whole-second wait; a refusal is never itself recorded; a second
user is unaffected; once the fake clock advances past the window, the first user is allowed again;
old, empty user entries are removed from the limiter's own internal state. All pass, with no real
waiting.

## 2. Run the chat route's own rate-limit tests

```powershell
uv run pytest tests/test_chat_route.py -v
```

**Expected**: every test from features 1d3/2a/2b still passes (the one shared `limiter`'s state is
reset before each test — research.md Decision 4); new tests prove the same behavior through a real
`POST /api/v1/chat` call: 20 requests from `cus_8812` succeed, the 21st gets `429` with the right
`Retry-After` header and the fixed body, a different user's own request still succeeds at the same
time, a request refused with `401` never counts, and a request that passes both checks but fails
body validation (`422`) still counts.

## 3. Confirm the layer rule still holds, unchanged

```powershell
uv run pytest tests/test_layer_rules.py -v
```

**Expected**: passes with no edit needed — `gateway/rate_limit.py` only imports `core` (already
permitted), and `api/auth.py` already has permission to import `gateway` (from feature 2b).

## 4. Confirm health and readiness stay untouched

```powershell
uv run pytest tests/test_health.py tests/test_ready.py -v
```

**Expected**: passes unchanged — neither route gained the rate-limit dependency.

## 5. Run the whole suite

```powershell
uv run pytest
```

**Expected**: every test in the project passes, including every test from every earlier feature.

## 6. Manual sanity check (optional)

From `backend/`, in a `uv run python` shell:

```python
import time
from app.gateway.rate_limit import RateLimiter

fake_now = [0.0]
limiter = RateLimiter(max_per_minute=2, clock=lambda: fake_now[0])

print(limiter.check("cus_8812"))  # None (1st request, allowed)
print(limiter.check("cus_8812"))  # None (2nd request, allowed)
print(limiter.check("cus_8812"))  # 60 (3rd request, refused — wait the full window)

fake_now[0] = 61.0  # simulate 61 seconds passing, no real waiting
print(limiter.check("cus_8812"))  # None (oldest request has aged out — allowed again)
```

This mirrors the project's own running example (`cus_8812`) used everywhere else in
`docs/examples/refund_dispute.md`, just with a much smaller limit so the behavior is visible in a
few lines.
