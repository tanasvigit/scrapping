"""Dashboard aggregation service."""
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from database.redis import cache_get, cache_set, get_redis
from models.discovery_job import JobStatus
from repositories.discovery_repository import DiscoveryRepository
from repositories.lead_repository import LeadRepository
from repositories.setting_repository import LogRepository
from schemas.common import (
    ActivityItem,
    DashboardResponse,
    DashboardStats,
    RecentJobItem,
)


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.leads = LeadRepository(session)
        self.jobs = DiscoveryRepository(session)
        self.logs = LogRepository(session)

    async def get_dashboard(self) -> DashboardResponse:
        cached = await cache_get("dashboard:stats")
        if cached:
            return DashboardResponse.model_validate(cached)

        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=today_start.weekday())
        month_start = today_start.replace(day=1)

        redis_client = await get_redis()
        redis_status = "connected" if redis_client else "unavailable"

        stats = DashboardStats(
            total_institutions=await self.leads.count(),
            total_emails=await self.leads.count_with_email(),
            total_phone_numbers=await self.leads.count_with_phone(),
            total_states_covered=await self.leads.count_distinct_states(),
            active_scraping_jobs=await self.jobs.count_active(),
            completed_jobs=await self.jobs.count_by_status(JobStatus.COMPLETED.value),
            failed_jobs=await self.jobs.count_by_status(JobStatus.FAILED.value),
            todays_discoveries=await self.leads.count_since(today_start),
            weekly_discoveries=await self.leads.count_since(week_start),
            monthly_discoveries=await self.leads.count_since(month_start),
            system_health="healthy" if redis_status != "unavailable" else "degraded",
            redis_status=redis_status,
            database_status="connected",
        )

        recent_logs, _ = await self.logs.list_logs(page=1, page_size=10)
        activity = [
            ActivityItem(
                id=log.id,
                type=log.category,
                message=log.message,
                timestamp=log.created_at,
                meta=log.details,
            )
            for log in recent_logs
        ]

        recent_jobs = [
            RecentJobItem(
                id=job.id,
                name=job.name,
                status=job.status,
                progress=job.progress,
                total_found=job.total_found,
                created_at=job.created_at,
            )
            for job in await self.jobs.recent(5)
        ]

        response = DashboardResponse(
            stats=stats, latest_activity=activity, recent_jobs=recent_jobs
        )
        await cache_set("dashboard:stats", response.model_dump(mode="json"), ttl=60)
        return response
