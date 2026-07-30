"""Checkpoint persistence for resume-after-interruption."""
from __future__ import annotations

import orjson

from config.settings import get_settings
from engine.models import JobCheckpoint

settings = get_settings()


class CheckpointStore:
    def __init__(self, redis_client) -> None:
        self.redis = redis_client

    def _key(self, job_id: int) -> str:
        return f"{settings.checkpoint_prefix}{job_id}"

    async def save(self, checkpoint: JobCheckpoint) -> None:
        await self.redis.set(
            self._key(checkpoint.job_id),
            orjson.dumps(checkpoint.model_dump(mode="json")),
            ex=60 * 60 * 24 * 14,
        )

    async def load(self, job_id: int) -> JobCheckpoint | None:
        raw = await self.redis.get(self._key(job_id))
        if not raw:
            return None
        return JobCheckpoint.model_validate(orjson.loads(raw))

    async def clear(self, job_id: int) -> None:
        await self.redis.delete(self._key(job_id))
