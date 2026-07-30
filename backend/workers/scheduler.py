"""APScheduler-based job runner for cron schedules.

Runs alongside workers: python -m workers.scheduler
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from config.settings import get_settings
from core.logging import get_logger, setup_logging
from database.session import AsyncSessionLocal, init_db
from models.enterprise import ScheduledJob
from schemas.discovery import DiscoveryCreate
from services.discovery_service import DiscoveryService, get_queue
from services.enterprise_service import BackupService, NotificationService
from services.bulk_service import RevalidationService
from sqlalchemy import select

logger = get_logger(__name__)
settings = get_settings()


class ScheduleRunner:
    def __init__(self) -> None:
        self.scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")

    async def start(self) -> None:
        setup_logging()
        await init_db()
        await self.reload_jobs()
        self.scheduler.add_job(
            self.reload_jobs, "interval", minutes=1, id="reload_schedules"
        )
        self.scheduler.start()
        logger.info("Scheduler started")
        while True:
            await asyncio.sleep(3600)

    async def reload_jobs(self) -> None:
        async with AsyncSessionLocal() as session:
            jobs = list(
                (
                    await session.execute(
                        select(ScheduledJob).where(ScheduledJob.is_enabled.is_(True))
                    )
                )
                .scalars()
                .all()
            )

        existing = {
            j.id
            for j in self.scheduler.get_jobs()
            if str(j.id).startswith("sched_")
        }
        desired = set()
        for job in jobs:
            job_id = f"sched_{job.id}"
            desired.add(job_id)
            trigger = CronTrigger.from_crontab(job.cron, timezone=job.timezone)
            if self.scheduler.get_job(job_id):
                self.scheduler.reschedule_job(job_id, trigger=trigger)
            else:
                self.scheduler.add_job(
                    self._run_scheduled,
                    trigger=trigger,
                    id=job_id,
                    args=[job.id],
                    replace_existing=True,
                )
        for jid in existing - desired:
            self.scheduler.remove_job(jid)

    async def _run_scheduled(self, schedule_id: int) -> None:
        logger.info("Running scheduled job %s", schedule_id)
        async with AsyncSessionLocal() as session:
            job = await session.get(ScheduledJob, schedule_id)
            if not job or not job.is_enabled:
                return
            try:
                if job.job_type == "discovery":
                    payload = job.payload or {}
                    data = DiscoveryCreate(
                        keywords=payload.get("keywords", "Schools"),
                        institution_type=payload.get("institution_type", "all"),
                        state=payload.get("state"),
                        city=payload.get("city"),
                        max_results=int(payload.get("max_results", 100)),
                        concurrency=int(payload.get("concurrency", 5)),
                        config=payload.get("config"),
                    )
                    await DiscoveryService(session).create_discovery(
                        data, user_id=job.created_by or 1
                    )
                elif job.job_type == "backup":
                    await BackupService(session).create_backup(job.created_by)
                elif job.job_type == "revalidate":
                    # Revalidate recent leads without email
                    from models.education_lead import EducationLead
                    from sqlalchemy import select as sel

                    leads = list(
                        (
                            await session.execute(
                                sel(EducationLead)
                                .where(EducationLead.primary_email.is_(None))
                                .limit(50)
                            )
                        )
                        .scalars()
                        .all()
                    )
                    svc = RevalidationService(session)
                    for lead in leads:
                        try:
                            await svc.revalidate(lead.id, mode="full")
                        except Exception:
                            logger.exception("Scheduled revalidate failed %s", lead.id)

                job.last_run_at = datetime.now(timezone.utc)
                job.last_status = "success"
                await NotificationService(session).create(
                    title=f"Scheduled job ran: {job.name}",
                    message=f"Type={job.job_type} status=success",
                    type="scheduler",
                    severity="success",
                )
                await session.commit()
            except Exception as exc:
                logger.exception("Scheduled job %s failed", schedule_id)
                job.last_status = "failed"
                await NotificationService(session).create(
                    title=f"Scheduled job failed: {job.name}",
                    message=str(exc),
                    type="scheduler",
                    severity="error",
                )
                await session.commit()


async def main() -> None:
    await ScheduleRunner().start()


if __name__ == "__main__":
    asyncio.run(main())
