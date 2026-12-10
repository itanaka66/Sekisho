"""Simple in-process per-key sliding window rate limiter."""

import asyncio
import time
from collections import defaultdict, deque

_windows: dict[str, deque[float]] = defaultdict(deque)
_lock = asyncio.Lock()


async def check(key: str, limit: int, window_seconds: float) -> bool:
    """Return True if within limit, False if the key has exceeded it."""
    now = time.monotonic()
    cutoff = now - window_seconds
    async with _lock:
        dq = _windows[key]
        while dq and dq[0] < cutoff:
            dq.popleft()
        if len(dq) >= limit:
            return False
        dq.append(now)
        return True
