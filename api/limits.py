"""A small per-visitor rate limit, held in memory.

Each server instance counts separately, so this is a brake on accidental loops and
casual abuse, not a hard guarantee. Answers served from Vercel's cache never reach it.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Verdict:
    allowed: bool
    remaining: int
    reset_seconds: int


class RateLimiter:
    def __init__(
        self, limit: int, window: int = 60, clock: Callable[[], float] = time.time
    ) -> None:
        self.limit = limit
        self.window = window
        self.clock = clock
        self.current = -1
        self.counts: dict[str, int] = {}

    def check(self, visitor: str) -> Verdict:
        now = self.clock()
        window = int(now // self.window)
        if window != self.current:  # a new minute: forget everyone, so memory stays small
            self.current, self.counts = window, {}
        used = self.counts.get(visitor, 0) + 1
        self.counts[visitor] = used
        reset = max(1, int((window + 1) * self.window - now))
        return Verdict(used <= self.limit, max(0, self.limit - used), reset)
