"""Logs routes."""
from typing import Optional

from fastapi import APIRouter, Query

from core.dependencies import CurrentUser, DbSession
from schemas.common import LogListResponse, LogResponse
from services.settings_service import LogService

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.get("", response_model=LogListResponse)
async def list_logs(
    db: DbSession,
    _: CurrentUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    level: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
) -> LogListResponse:
    items, total = await LogService(db).list_logs(
        page=page, page_size=page_size, level=level, category=category, search=search
    )
    return LogListResponse(
        items=[LogResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )
