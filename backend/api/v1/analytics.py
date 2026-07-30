"""Analytics API."""
from fastapi import APIRouter, Query

from core.dependencies import CurrentUser, DbSession
from services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
async def analytics_overview(db: DbSession, _: CurrentUser):
    """Comprehensive analytics KPIs for the enterprise dashboard."""
    return await AnalyticsService(db).get_overview()


@router.get("/charts/by-state")
async def chart_by_state(
    db: DbSession, _: CurrentUser, limit: int = Query(20, ge=1, le=50)
):
    return {"items": await AnalyticsService(db).chart_by_state(limit)}


@router.get("/charts/by-type")
async def chart_by_type(db: DbSession, _: CurrentUser):
    return {"items": await AnalyticsService(db).chart_by_type()}


@router.get("/charts/discovery-trend")
async def discovery_trend(
    db: DbSession, _: CurrentUser, days: int = Query(30, ge=7, le=365)
):
    return {"items": await AnalyticsService(db).discovery_trend(days)}


@router.get("/charts/job-success")
async def job_success(db: DbSession, _: CurrentUser):
    return {"items": await AnalyticsService(db).job_success_chart()}


@router.get("/charts/coverage")
async def coverage(db: DbSession, _: CurrentUser):
    return await AnalyticsService(db).coverage_chart()
