"""Settings routes."""
from fastapi import APIRouter

from core.dependencies import AdminUser, CurrentUser, DbSession
from schemas.common import SettingsResponse, SettingsUpdate
from services.settings_service import SettingsService

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("", response_model=SettingsResponse)
async def get_settings(db: DbSession, _: CurrentUser) -> SettingsResponse:
    return await SettingsService(db).get_settings()


@router.put("", response_model=SettingsResponse)
async def update_settings(
    data: SettingsUpdate, db: DbSession, _: AdminUser
) -> SettingsResponse:
    return await SettingsService(db).update_settings(data)
