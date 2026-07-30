"""Discovery job service — creates jobs and enqueues them for workers."""
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import NotFoundError, ValidationError
from core.logging import get_logger
from engine.queue.redis_queue import RedisQueue
from models.discovery_job import DiscoveryJob, JobStatus
from repositories.discovery_repository import DiscoveryRepository
from repositories.setting_repository import LogRepository
from schemas.discovery import DiscoveryCreate

logger = get_logger(__name__)

_queue: RedisQueue | None = None


async def get_queue() -> RedisQueue:
    global _queue
    if _queue is None:
        _queue = await RedisQueue.create()
    return _queue


class DiscoveryService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = DiscoveryRepository(session)
        self.logs = LogRepository(session)

    async def list_discoveries(
        self, page: int = 1, page_size: int = 25, status: str | None = None
    ) -> tuple[list[DiscoveryJob], int]:
        return await self.repo.list_jobs(page=page, page_size=page_size, status=status)

    async def get_discovery(self, job_id: int) -> DiscoveryJob:
        job = await self.repo.get_by_id(job_id)
        if job is None:
            raise NotFoundError("Discovery job not found")
        return job

    async def create_discovery(
        self, data: DiscoveryCreate, user_id: int
    ) -> DiscoveryJob:
        name = data.name or f"{data.keywords} - {data.state or data.country}"
        config = dict(data.config or {})
        config.setdefault("category", "education")
        config.setdefault("auto_crawl", not bool(data.city or data.state))

        job = await self.repo.create(
            name=name,
            institution_type=data.institution_type,
            country=data.country,
            state=data.state,
            district=data.district,
            city=data.city,
            keywords=data.keywords,
            max_results=data.max_results,
            concurrency=data.concurrency,
            status=JobStatus.PENDING.value,
            config=config,
            created_by=user_id,
        )
        await self.logs.create(
            level="info",
            category="scraping",
            message=f"Discovery job created: {job.name}",
            user_id=user_id,
            job_id=job.id,
            source="DiscoveryService",
            details={"keywords": data.keywords, "max_results": data.max_results},
        )
        # Commit before enqueue so workers can load the row
        await self.repo.session.commit()

        try:
            queue = await get_queue()
            await queue.enqueue_discovery(job.id)
            await self.logs.create(
                level="info",
                category="scraping",
                message=f"Job {job.id} enqueued for workers",
                job_id=job.id,
                source="DiscoveryService",
            )
        except Exception as exc:
            logger.error("Failed to enqueue job %s: %s", job.id, exc)
            await self.logs.create(
                level="error",
                category="scraping",
                message=f"Failed to enqueue job {job.id}: {exc}",
                job_id=job.id,
                source="DiscoveryService",
            )

        logger.info("Created + enqueued discovery job id=%s", job.id)
        return job

    async def apply_action(self, job_id: int, action: str, user_id: int) -> DiscoveryJob:
        job = await self.get_discovery(job_id)
        now = datetime.now(timezone.utc)
        queue = await get_queue()

        if action == "pause":
            if job.status != JobStatus.RUNNING.value:
                raise ValidationError("Only running jobs can be paused")
            await queue.set_control(job_id, "pause")
            job = await self.repo.update(job, status=JobStatus.PAUSED.value)
        elif action == "resume":
            if job.status not in (JobStatus.PAUSED.value, JobStatus.PENDING.value, JobStatus.STOPPED.value):
                raise ValidationError("Only paused, pending, or stopped jobs can be resumed")
            await queue.clear_control(job_id)
            await queue.set_control(job_id, "resume")
            job = await self.repo.update(
                job,
                status=JobStatus.PENDING.value,
                started_at=job.started_at or now,
                completed_at=None,
                error_message=None,
            )
            await self.repo.session.commit()
            await queue.enqueue_discovery(job.id)
        elif action == "stop":
            if job.status in (JobStatus.COMPLETED.value, JobStatus.STOPPED.value):
                raise ValidationError("Job is already finished")
            await queue.set_control(job_id, "stop")
            job = await self.repo.update(
                job,
                status=JobStatus.STOPPED.value,
                completed_at=now,
            )
        else:
            raise ValidationError(f"Unknown action: {action}")

        await self.logs.create(
            level="info",
            category="scraping",
            message=f"Discovery job {action}: {job.name}",
            user_id=user_id,
            job_id=job.id,
            source="DiscoveryService",
        )
        return job

    async def delete_discovery(self, job_id: int) -> None:
        job = await self.get_discovery(job_id)
        if job.status == JobStatus.RUNNING.value:
            raise ValidationError("Cannot delete a running job; stop it first")
        try:
            queue = await get_queue()
            await queue.set_control(job_id, "stop")
        except Exception:
            pass
        await self.repo.delete(job)
