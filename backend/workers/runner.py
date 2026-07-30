"""Background discovery worker process.

Usage:
  python -m workers.runner
"""
from __future__ import annotations

import asyncio
import signal

from config.settings import get_settings
from core.logging import get_logger, setup_logging
from database.session import AsyncSessionLocal
from engine.discovery_engine import DiscoveryEngine
from engine.queue.redis_queue import RedisQueue
from models.discovery_job import DiscoveryJob, JobStatus
from sqlalchemy import select

logger = get_logger(__name__)
settings = get_settings()


class WorkerManager:
    """Runs N concurrent discovery workers against the Redis queue."""

    def __init__(self, concurrency: int | None = None) -> None:
        self.concurrency = concurrency or settings.default_concurrency
        self.queue: RedisQueue | None = None
        self._stop = asyncio.Event()
        self._engines: list[DiscoveryEngine] = []

    async def start(self) -> None:
        setup_logging()
        self.queue = await RedisQueue.create()
        logger.info(
            "Worker manager starting worker_id=%s concurrency=%s",
            settings.worker_id,
            self.concurrency,
        )
        # Resume interrupted running jobs
        await self._requeue_interrupted()

        tasks = [
            asyncio.create_task(self._worker_loop(i), name=f"discovery-worker-{i}")
            for i in range(self.concurrency)
        ]
        await self._stop.wait()
        for engine in self._engines:
            engine.request_shutdown()
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await self.queue.close()
        logger.info("Worker manager stopped")

    def stop(self) -> None:
        self._stop.set()

    async def _requeue_interrupted(self) -> None:
        assert self.queue is not None
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(DiscoveryJob).where(DiscoveryJob.status == JobStatus.RUNNING.value)
            )
            jobs = list(result.scalars().all())
            for job in jobs:
                # Interrupted mid-flight — resume via checkpoint
                job.status = JobStatus.PENDING.value
                await self.queue.enqueue_discovery(job.id)
            await session.commit()
            if jobs:
                logger.info("Re-queued %s interrupted jobs", len(jobs))

    async def _worker_loop(self, worker_index: int) -> None:
        assert self.queue is not None
        engine = DiscoveryEngine(AsyncSessionLocal, self.queue)
        self._engines.append(engine)
        logger.info("Worker %s ready", worker_index)
        while not self._stop.is_set():
            try:
                job_id = await self.queue.dequeue_discovery(
                    timeout=int(settings.worker_poll_interval_seconds) or 2
                )
                if job_id is None:
                    continue
                control = await self.queue.get_control(job_id)
                if control == "stop":
                    logger.info("Skipping stopped job %s", job_id)
                    continue
                logger.info("Worker %s picked job %s", worker_index, job_id)
                await engine.run_job(job_id)
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Worker %s crashed on job", worker_index)
                await asyncio.sleep(2)


async def main() -> None:
    manager = WorkerManager()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, manager.stop)
        except NotImplementedError:
            # Windows
            pass

    await manager.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
