"""Rate limiting that respects the official API limits.

A token bucket with a conservative hard ceiling: the rate can only be
lowered by the user, never raised above MAX_RPM. This makes the tool
incapable of flooding the API by configuration.
"""

from __future__ import annotations

import os
import threading
import time

DEFAULT_RPM = 10
MAX_RPM = 10  # hard ceiling — cannot be raised via configuration


def configured_rpm() -> int:
    """Read the user-configured rate (env). Clamped to [1, MAX_RPM]."""
    try:
        rpm = int(os.environ.get("MUSE_SAFE_GRID_RPM", str(DEFAULT_RPM)))
    except ValueError:
        rpm = DEFAULT_RPM
    return max(1, min(rpm, MAX_RPM))


class TokenBucket:
    """Thread-safe token bucket. One token = one API request."""

    def __init__(self, rpm: int | None = None, *, clock=time.monotonic):
        self.rpm = max(1, min(rpm if rpm is not None else configured_rpm(), MAX_RPM))
        self.capacity = float(self.rpm)
        self.tokens = float(self.rpm)
        self._refill_per_sec = self.rpm / 60.0
        self._clock = clock
        self._last = clock()
        self._lock = threading.Lock()

    def _refill(self, now: float) -> None:
        elapsed = now - self._last
        if elapsed > 0:
            self.tokens = min(self.capacity, self.tokens + elapsed * self._refill_per_sec)
            self._last = now

    def try_acquire(self) -> bool:
        """Take one token if available. Never blocks."""
        with self._lock:
            self._refill(self._clock())
            if self.tokens >= 1.0:
                self.tokens -= 1.0
                return True
            return False

    def wait_seconds(self) -> float:
        """Seconds until the next token is available (0 if one is available)."""
        with self._lock:
            self._refill(self._clock())
            if self.tokens >= 1.0:
                return 0.0
            return (1.0 - self.tokens) / self._refill_per_sec

    def acquire(self) -> None:
        """Block until a token is available (used by the single worker)."""
        while not self.try_acquire():
            time.sleep(min(self.wait_seconds(), 1.0))
