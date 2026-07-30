"""Intelligent request throttling with adaptive delays."""
from __future__ import annotations

import asyncio
import random
import time
from collections import defaultdict, deque

from config.settings import get_settings

settings = get_settings()


class RateLimiter:
    """Token-bucket-ish limiter with random jitter and adaptive backoff."""

    def __init__(
        self,
        *,
        per_minute: int | None = None,
        min_delay_ms: int | None = None,
        max_delay_ms: int | None = None,
    ) -> None:
        self.per_minute = per_minute or settings.scrape_rate_limit_per_minute
        self.min_delay_ms = min_delay_ms or settings.scrape_min_delay_ms
        self.max_delay_ms = max_delay_ms or settings.scrape_max_delay_ms
        self._timestamps: dict[str, deque[float]] = defaultdict(deque)
        self._penalty: dict[str, float] = defaultdict(float)
        self._lock = asyncio.Lock()

    async def wait(self, domain: str = "default") -> None:
        async with self._lock:
            now = time.monotonic()
            window = self._timestamps[domain]
            # Drop timestamps older than 60s
            while window and now - window[0] > 60:
                window.popleft()

            if len(window) >= self.per_minute:
                sleep_for = 60 - (now - window[0]) + random.uniform(0.1, 0.5)
                await asyncio.sleep(max(sleep_for, 0))
                now = time.monotonic()

            delay = random.uniform(self.min_delay_ms, self.max_delay_ms) / 1000.0
            delay += self._penalty[domain]
            delay = min(delay, 30.0)
            await asyncio.sleep(delay)
            self._timestamps[domain].append(time.monotonic())

    def penalize(self, domain: str, factor: float = 1.5) -> None:
        """Increase delay after 429 / blocks."""
        self._penalty[domain] = min(self._penalty[domain] * factor + 0.5, 15.0)

    def reward(self, domain: str) -> None:
        self._penalty[domain] = max(self._penalty[domain] * 0.7, 0.0)
