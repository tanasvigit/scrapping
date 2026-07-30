"""Redis cache client."""
from typing import Any, Optional

import orjson

from config.settings import get_settings
from core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

_redis = None


async def get_redis():
    global _redis
    if _redis is None:
        try:
            import redis.asyncio as redis

            _redis = redis.from_url(settings.redis_url, decode_responses=False)
            await _redis.ping()
            logger.info("Redis connection established")
        except Exception as exc:
            logger.warning("Redis unavailable, caching disabled: %s", exc)
            _redis = None
    return _redis


async def cache_get(key: str) -> Optional[Any]:
    client = await get_redis()
    if client is None:
        return None
    try:
        raw = await client.get(key)
        if raw is None:
            return None
        return orjson.loads(raw)
    except Exception as exc:
        logger.warning("cache_get failed for %s: %s", key, exc)
        return None


async def cache_set(key: str, value: Any, ttl: Optional[int] = None) -> None:
    client = await get_redis()
    if client is None:
        return
    try:
        await client.set(
            key,
            orjson.dumps(value),
            ex=ttl or settings.cache_ttl_seconds,
        )
    except Exception as exc:
        logger.warning("cache_set failed for %s: %s", key, exc)


async def cache_delete(key: str) -> None:
    client = await get_redis()
    if client is None:
        return
    try:
        await client.delete(key)
    except Exception as exc:
        logger.warning("cache_delete failed for %s: %s", key, exc)


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.close()
        _redis = None
