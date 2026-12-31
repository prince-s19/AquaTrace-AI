"""Simple in-memory sliding-window rate limiter (stores transient SHA256 hashes only, zero PII)."""

from __future__ import annotations

from collections import deque
import hashlib
import math
import threading
import time


class SlidingWindowRateLimiter:
    """Thread-safe per-client rate limiter over a 60-second rolling window."""

    def __init__(self, max_requests_per_min: int, window_seconds: float = 60.0) -> None:
        self.max_requests = max(1, int(max_requests_per_min))
        self.window_seconds = float(window_seconds)
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _hash_client(self, client_key: str) -> str:
        return hashlib.sha256(client_key.encode("utf-8")).hexdigest()[:16]

    def allow(self, client_key: str, *, now: float | None = None) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        ts = time.monotonic() if now is None else float(now)
        bucket_key = self._hash_client(client_key)
        cutoff = ts - self.window_seconds

        with self._lock:
            dq = self._buckets.setdefault(bucket_key, deque())
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= self.max_requests:
                retry_after = max(1, int(math.ceil(self.window_seconds - (ts - dq[0]))))
                return False, retry_after
            dq.append(ts)
            return True, 0
