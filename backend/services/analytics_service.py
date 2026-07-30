"""Enterprise analytics aggregation service."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from database.redis import cache_get, cache_set, get_redis
from models.discovery_job import DiscoveryJob, JobStatus
from models.education_lead import EducationLead
from models.export_job import ExportJob


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_overview(self) -> dict:
        cached = await cache_get("analytics:overview")
        if cached:
            return cached

        now = datetime.now(timezone.utc)
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week = today - timedelta(days=today.weekday())
        month = today.replace(day=1)

        async def count(*filters):
            stmt = select(func.count()).select_from(EducationLead)
            if filters:
                stmt = stmt.where(*filters)
            return int((await self.session.execute(stmt)).scalar_one())

        total = await count()
        schools = await count(EducationLead.institution_type == "school")
        colleges = await count(EducationLead.institution_type == "college")
        universities = await count(EducationLead.institution_type == "university")
        with_email = await count(EducationLead.primary_email.isnot(None))
        with_phone = await count(EducationLead.primary_phone.isnot(None))
        with_website = await count(EducationLead.website.isnot(None))

        states = int(
            (
                await self.session.execute(
                    select(func.count(func.distinct(EducationLead.state))).where(
                        EducationLead.state.isnot(None)
                    )
                )
            ).scalar_one()
        )
        # district stored only in enrichment for some records — approximate via address/city distinct
        cities = int(
            (
                await self.session.execute(
                    select(func.count(func.distinct(EducationLead.city))).where(
                        EducationLead.city.isnot(None)
                    )
                )
            ).scalar_one()
        )
        districts = cities  # proxy until dedicated district column is populated at scale

        multi_email = int(
            (
                await self.session.execute(
                    select(func.count()).select_from(EducationLead).where(
                        EducationLead.additional_emails.isnot(None),
                        func.cardinality(EducationLead.additional_emails) > 0,
                    )
                )
            ).scalar_one()
        )
        multi_phone = int(
            (
                await self.session.execute(
                    select(func.count()).select_from(EducationLead).where(
                        EducationLead.additional_phones.isnot(None),
                        func.cardinality(EducationLead.additional_phones) > 0,
                    )
                )
            ).scalar_one()
        )

        job_total = int(
            (await self.session.execute(select(func.count()).select_from(DiscoveryJob))).scalar_one()
        )
        running = int(
            (
                await self.session.execute(
                    select(func.count()).select_from(DiscoveryJob).where(
                        DiscoveryJob.status == JobStatus.RUNNING.value
                    )
                )
            ).scalar_one()
        )
        completed = int(
            (
                await self.session.execute(
                    select(func.count()).select_from(DiscoveryJob).where(
                        DiscoveryJob.status == JobStatus.COMPLETED.value
                    )
                )
            ).scalar_one()
        )
        failed = int(
            (
                await self.session.execute(
                    select(func.count()).select_from(DiscoveryJob).where(
                        DiscoveryJob.status == JobStatus.FAILED.value
                    )
                )
            ).scalar_one()
        )
        success_rate = round((completed / job_total) * 100, 2) if job_total else 0.0

        today_n = await count(EducationLead.created_at >= today)
        week_n = await count(EducationLead.created_at >= week)
        month_n = await count(EducationLead.created_at >= month)

        # Average discovery speed from completed jobs
        speed_row = (
            await self.session.execute(
                select(
                    func.avg(
                        case(
                            (
                                DiscoveryJob.completed_at.isnot(None)
                                & DiscoveryJob.started_at.isnot(None),
                                DiscoveryJob.total_saved
                                / func.greatest(
                                    func.extract(
                                        "epoch",
                                        DiscoveryJob.completed_at - DiscoveryJob.started_at,
                                    )
                                    / 60.0,
                                    0.01,
                                ),
                            ),
                            else_=None,
                        )
                    )
                ).where(DiscoveryJob.status == JobStatus.COMPLETED.value)
            )
        ).scalar_one()
        avg_rpm = round(float(speed_row or 0), 2)

        redis = await get_redis()
        queue_depth = 0
        if redis:
            try:
                queue_depth = int(await redis.zcard("queue:discovery") or 0)
            except Exception:
                queue_depth = 0

        # DB size
        db_size = (
            await self.session.execute(
                text("SELECT pg_database_size(current_database())")
            )
        ).scalar_one()

        payload = {
            "total_institutions": total,
            "total_schools": schools,
            "total_colleges": colleges,
            "total_universities": universities,
            "total_emails": with_email,
            "total_phone_numbers": with_phone,
            "with_website": with_website,
            "without_website": max(total - with_website, 0),
            "with_email": with_email,
            "without_email": max(total - with_email, 0),
            "with_phone": with_phone,
            "without_phone": max(total - with_phone, 0),
            "multi_email": multi_email,
            "multi_phone": multi_phone,
            "total_states_covered": states,
            "total_districts_covered": districts,
            "total_cities_covered": cities,
            "todays_discoveries": today_n,
            "weekly_discoveries": week_n,
            "monthly_discoveries": month_n,
            "total_scraping_jobs": job_total,
            "running_jobs": running,
            "completed_jobs": completed,
            "failed_jobs": failed,
            "success_rate": success_rate,
            "average_records_per_minute": avg_rpm,
            "average_discovery_speed": avg_rpm,
            "worker_utilization": min(100.0, round((running / max(queue_depth + running, 1)) * 100, 2)),
            "queue_depth": queue_depth,
            "database_size_bytes": int(db_size or 0),
            "storage_usage_bytes": int(db_size or 0),
            "system_health": "healthy" if redis else "degraded",
            "email_coverage_pct": round((with_email / total) * 100, 2) if total else 0,
            "phone_coverage_pct": round((with_phone / total) * 100, 2) if total else 0,
            "website_coverage_pct": round((with_website / total) * 100, 2) if total else 0,
        }
        await cache_set("analytics:overview", payload, ttl=60)
        return payload

    async def chart_by_state(self, limit: int = 20) -> list[dict]:
        stmt = (
            select(EducationLead.state, func.count())
            .where(EducationLead.state.isnot(None))
            .group_by(EducationLead.state)
            .order_by(func.count().desc())
            .limit(limit)
        )
        rows = (await self.session.execute(stmt)).all()
        return [{"label": r[0], "value": int(r[1])} for r in rows]

    async def chart_by_type(self) -> list[dict]:
        stmt = (
            select(EducationLead.institution_type, func.count())
            .group_by(EducationLead.institution_type)
            .order_by(func.count().desc())
        )
        rows = (await self.session.execute(stmt)).all()
        return [{"label": r[0], "value": int(r[1])} for r in rows]

    async def discovery_trend(self, days: int = 30) -> list[dict]:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        stmt = (
            select(func.date_trunc("day", EducationLead.created_at), func.count())
            .where(EducationLead.created_at >= since)
            .group_by(func.date_trunc("day", EducationLead.created_at))
            .order_by(func.date_trunc("day", EducationLead.created_at))
        )
        rows = (await self.session.execute(stmt)).all()
        return [
            {"date": r[0].date().isoformat() if r[0] else None, "value": int(r[1])}
            for r in rows
        ]

    async def job_success_chart(self) -> list[dict]:
        stmt = select(DiscoveryJob.status, func.count()).group_by(DiscoveryJob.status)
        rows = (await self.session.execute(stmt)).all()
        return [{"label": r[0], "value": int(r[1])} for r in rows]

    async def coverage_chart(self) -> dict:
        overview = await self.get_overview()
        return {
            "email": [
                {"label": "With Email", "value": overview["with_email"]},
                {"label": "Without Email", "value": overview["without_email"]},
            ],
            "phone": [
                {"label": "With Phone", "value": overview["with_phone"]},
                {"label": "Without Phone", "value": overview["without_phone"]},
            ],
            "website": [
                {"label": "With Website", "value": overview["with_website"]},
                {"label": "Without Website", "value": overview["without_website"]},
            ],
        }
