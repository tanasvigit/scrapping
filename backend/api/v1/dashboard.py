"""Dashboard routes."""
from fastapi import APIRouter

from core.dependencies import CurrentUser, DbSession
from schemas.common import DashboardResponse
from services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardResponse)
async def dashboard_stats(db: DbSession, _: CurrentUser) -> DashboardResponse:
    return await DashboardService(db).get_dashboard()
