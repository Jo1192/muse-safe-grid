"""Tests for safe_grid.ratelimit (stdlib unittest)."""
import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from safe_grid.ratelimit import TokenBucket, configured_rpm, MAX_RPM


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class TestTokenBucket(unittest.TestCase):
    def test_burst_limited_to_rpm(self):
        clock = FakeClock()
        bucket = TokenBucket(rpm=10, clock=clock)
        self.assertEqual(sum(bucket.try_acquire() for _ in range(12)), 10)

    def test_refill_over_time(self):
        clock = FakeClock()
        bucket = TokenBucket(rpm=10, clock=clock)
        for _ in range(10):
            self.assertTrue(bucket.try_acquire())
        self.assertFalse(bucket.try_acquire())
        clock.now += 6.0  # 1 token per 6 s at 10 rpm
        self.assertTrue(bucket.try_acquire())
        self.assertFalse(bucket.try_acquire())

    def test_rpm_cannot_exceed_max(self):
        os.environ["MUSE_SAFE_GRID_RPM"] = "1000000"
        try:
            self.assertEqual(configured_rpm(), MAX_RPM)
        finally:
            del os.environ["MUSE_SAFE_GRID_RPM"]

    def test_wait_seconds(self):
        clock = FakeClock()
        bucket = TokenBucket(rpm=10, clock=clock)
        for _ in range(10):
            bucket.try_acquire()
        self.assertGreater(bucket.wait_seconds(), 0)


if __name__ == "__main__":
    unittest.main()
