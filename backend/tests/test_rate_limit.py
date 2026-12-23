# Workflow: proves feature 2c's RateLimiter class on its own, offline, with no HTTP request
# involved. Every test here builds its own private RateLimiter instance with a small limit and a
# fake, controllable clock (FakeClock below) — never the shared module-level `limiter` — so these
# tests need no reset fixture to matter and never depend on real time passing.
# Returns: nothing; pytest reports pass/fail.
# Sample input: RateLimiter(max_per_minute=3, clock=FakeClock()).check("cus_8812")
# Sample output: None (allowed), or an int like 60 (refused; seconds to wait)
from app.gateway.rate_limit import RateLimiter  # RateLimiter = the one class under test


class FakeClock:
    # A plain, explicit stand-in for time.monotonic — no lambda, per CLAUDE.md's style rule.
    def __init__(self, now: float = 0.0):
        self.now = now  # now = the current fake time, e.g. 0.0; tests advance it directly

    def __call__(self) -> float:
        return self.now  # called by RateLimiter exactly like time.monotonic(), e.g. clock()


def test_requests_within_limit_are_allowed() -> None:
    clock = FakeClock()  # clock = stays at 0.0 for this whole test
    limiter = RateLimiter(max_per_minute=3, clock=clock)  # limiter = a fresh, private instance

    assert limiter.check("cus_8812") is None  # 1st request, allowed
    assert limiter.check("cus_8812") is None  # 2nd request, allowed
    assert limiter.check("cus_8812") is None  # 3rd request, allowed


def test_request_over_limit_is_refused_with_wait_time() -> None:
    clock = FakeClock()  # clock never advances, stays at 0.0
    limiter = RateLimiter(max_per_minute=3, clock=clock)

    limiter.check("cus_8812")  # 1st, allowed
    limiter.check("cus_8812")  # 2nd, allowed
    limiter.check("cus_8812")  # 3rd, allowed
    result = limiter.check("cus_8812")  # 4th, over the limit of 3
    assert result == 60  # math.ceil(0 + 60 - 0) == 60; the whole window, since "now" never moved


def test_refusal_does_not_record_a_request() -> None:
    # This test's own timestamps (0, 10, 20) are deliberately different from one another, not all
    # the same instant — see the comment below for why that matters.
    clock = FakeClock()
    limiter = RateLimiter(max_per_minute=2, clock=clock)

    clock.now = 0.0
    assert limiter.check("cus_8812") is None  # 1st genuine request, recorded at t=0

    clock.now = 10.0
    assert limiter.check("cus_8812") is None  # 2nd genuine request, recorded at t=10

    clock.now = 20.0
    refusal = limiter.check("cus_8812")  # 3rd request, over the limit of 2 -> refused
    assert refusal is not None  # confirms this was in fact a refusal, not a 3rd allowed request

    # If this refusal had wrongly been recorded (at t=20), the caller would have three timestamps:
    # 0, 10, 20. By t=61, only the t=0 entry ages out of the 60-second window, leaving [10, 20] —
    # still two, still at the limit, so the caller would wrongly be refused again. But if the
    # refusal was correctly never recorded, the caller only ever had [0, 10]; by t=61 only [10]
    # remains — one, below the limit of two — so the caller is allowed. This is what actually
    # distinguishes "recorded" from "not recorded": at t=61, duplicate timestamps at t=0 are
    # indistinguishable, but a genuinely different, later timestamp (t=20) is not.
    clock.now = 61.0
    assert limiter.check("cus_8812") is None  # allowed again -> the refusal at t=20 was never recorded


def test_different_user_is_not_affected() -> None:
    clock = FakeClock()
    limiter = RateLimiter(max_per_minute=1, clock=clock)

    assert limiter.check("cus_8812") is None  # cus_8812's one allowed request
    assert limiter.check("cus_8812") is not None  # cus_8812's 2nd request, refused

    assert limiter.check("cus_9999") is None  # a different user id, completely unaffected


def test_user_is_allowed_again_after_window_passes() -> None:
    clock = FakeClock()
    limiter = RateLimiter(max_per_minute=1, clock=clock)

    assert limiter.check("cus_8812") is None  # 1st request, at t=0, allowed
    assert limiter.check("cus_8812") is not None  # 2nd request, still at t=0, refused

    # The oldest request is at t=0; at t=60 exactly, "0 > 60 - 60" is "0 > 0", which is false, so
    # it is pruned — the full window has passed.
    clock.now = 60.0
    assert limiter.check("cus_8812") is None  # allowed again


def test_stale_user_entry_is_removed_from_memory() -> None:
    clock = FakeClock()
    limiter = RateLimiter(max_per_minute=1, clock=clock)

    assert limiter.check("cus_8812") is None  # cus_8812's one request, recorded at t=0

    clock.now = 100.0  # well past the window; cus_8812 sends no further request of their own
    limiter.check("cus_9999")  # a different user's own call — this is what triggers the sweep

    assert "cus_8812" not in limiter._requests  # cleaned up by cus_9999's call, not cus_8812's own
