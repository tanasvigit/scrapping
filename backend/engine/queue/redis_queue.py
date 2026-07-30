"""Redis-backed job queue with control signals."""
from __future__ import annotations

import orjson

from config.settings import get_settings
from core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class RedisQueue:
    def __init__(self, redis_client) -> None:
        self.redis = redis_client

    @classmethod
    async def create(cls) -> "RedisQueue":
        import redis.asyncio as redis

        client = redis.from_url(settings.redis_url, decode_responses=False)
        await client.ping()
        return cls(client)

    async def enqueue_discovery(self, job_id: int, priority: int = 0) -> None:
        payload = orjson.dumps({"job_id": job_id, "type": "discovery"})
        # Lower score = higher priority for ZSET consumers using ZPOPMIN pattern
        await self.redis.zadd(settings.discovery_queue_key, {payload: priority})
        logger.info("Enqueued discovery job %s", job_id)

    async def dequeue_discovery(self, timeout: int = 2) -> int | None:
        # BZPOPMIN blocks until an item is available
        result = await self.redis.bzpopmin(settings.discovery_queue_key, timeout=timeout)
        if not result:
            return None
        _, raw, _ = result
        data = orjson.loads(raw)
        return int(data["job_id"])

    async def enqueue_enrichment(self, lead_id: int, job_id: int | None = None) -> None:
        payload = orjson.dumps({"lead_id": lead_id, "job_id": job_id, "type": "enrichment"})
        await self.redis.rpush(settings.enrichment_queue_key, payload)

    async def dequeue_enrichment(self, timeout: int = 2) -> dict | None:
        result = await self.redis.blpop(settings.enrichment_queue_key, timeout=timeout)
        if not result:
            return None
        _, raw = result
        return orjson.loads(raw)

    async def set_control(self, job_id: int, command: str) -> None:
        key = f"{settings.job_control_prefix}{job_id}"
        await self.redis.set(key, command.encode(), ex=86400)

    async def get_control(self, job_id: int) -> str | None:
        key = f"{settings.job_control_prefix}{job_id}"
        raw = await self.redis.get(key)
        return raw.decode() if raw else None

    async def clear_control(self, job_id: int) -> None:
        await self.redis.delete(f"{settings.job_control_prefix}{job_id}")

    async def close(self) -> None:
        await self.redis.close()
