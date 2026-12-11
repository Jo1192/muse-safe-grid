"""muse-safe-grid: single-account, API-only task queue for Muse.

No browser automation, no session cookies, no multi-account pooling.
Only the official Muse HTTP API, authenticated with an API key read from
the environment (never written to disk, never logged).
"""

__version__ = "0.1.0"
