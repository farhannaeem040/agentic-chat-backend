# Workflow: feature 2c, Rate limit (docs/nodes/02-gateway.md, GW-3). RateLimiter.check() takes a
# verified caller's user id and either lets the request through (recording it) or refuses it
# (recording nothing), based on how many requests that same caller has made in the trailing
# 60-second window. The clock is replaceable so tests can simulate time passing without any real
# waiting. One module-level instance, limiter, is built once at import time from the project's
# configured RATE_LIMIT_PER_MINUTE setting.
# Returns: check(user_id) returns None when the request is allowed; an int (whole seconds, at
#          least 1) when it is refused — how long the caller must wait.
# Sample input: limiter.check("cus_8812")
# Sample output: None (allowed), or 42 (refused, wait 42 seconds)
import math  # math = used once, to round a wait time up to the next whole second
import threading  # threading = Lock, since requests may be handled on more than one thread
import time  # time = monotonic, the default clock; never runs backward or jumps on a clock change
from typing import Callable  # Callable = the type hint for the replaceable clock argument

from app.core.config import Settings  # Settings = reads RATE_LIMIT_PER_MINUTE, e.g. Settings().rate_limit_per_minute

WINDOW_SECONDS = 60  # WINDOW_SECONDS = the size of the rolling window every caller is measured against


class RateLimiter:
    def __init__(self, max_per_minute: int, clock: Callable[[], float] = time.monotonic):
        self.max_per_minute = max_per_minute  # max_per_minute = e.g. 20; how many requests allowed per window
        self._clock = clock  # _clock = e.g. time.monotonic; swappable in tests via monkeypatch
        self._lock = threading.Lock()  # _lock = guards _requests below against concurrent threads
        self._requests: dict[str, list[float]] = {}  # _requests = e.g. {"cus_8812": [12.3, 15.9]}

    def check(self, user_id: str) -> int | None:
        # user_id = e.g. "cus_8812"; the verified caller's own id, never read from the request body
        with self._lock:  # the whole method runs under one lock, start to finish
            now = self._clock()  # now = e.g. 1798019524.123; the current time, by this instance's own clock

            # Sweep every user already recorded, not only user_id (research.md Decision 7): this is
            # the only way an abandoned caller's own entry is ever actually cleaned up, since
            # otherwise it would only be touched again by that same caller's own next request.
            for existing_user_id in list(self._requests.keys()):  # list(...) = a snapshot of the
                # keys, taken before any deletion below; looping over self._requests.keys() directly
                # while deleting from it would raise "RuntimeError: dictionary changed size during
                # iteration"
                old_timestamps = self._requests[existing_user_id]  # old_timestamps = e.g. [12.3, 15.9]
                kept = []  # kept = built with a plain for/if loop, never a list comprehension
                for timestamp in old_timestamps:  # timestamp = e.g. 12.3
                    if timestamp > now - WINDOW_SECONDS:  # still inside the trailing 60-second window
                        kept.append(timestamp)  # kept = e.g. [15.9], once pruned
                if kept:
                    self._requests[existing_user_id] = kept  # still has at least one valid request
                else:
                    del self._requests[existing_user_id]  # no requests left in the window at all

            # Now decide this specific request, using the already-swept state above.
            this_users_timestamps = self._requests.get(user_id, [])  # e.g. [15.9], or [] if absent
            if len(this_users_timestamps) < self.max_per_minute:
                this_users_timestamps.append(now)  # records this request, e.g. [15.9, now]
                self._requests[user_id] = this_users_timestamps
                return None  # allowed

            oldest = this_users_timestamps[0]  # oldest = e.g. 15.9; the first entry, since appended in order
            wait_seconds = math.ceil(oldest + WINDOW_SECONDS - now)  # e.g. ceil(15.9 + 60 - now)
            return max(1, wait_seconds)  # never less than one whole second; this call is not recorded


limiter = RateLimiter(Settings().rate_limit_per_minute)  # limiter = the one shared instance, built once at import
