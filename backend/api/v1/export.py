"""Export routes."""
from fastapi import APIRouter

from core.dependencies import DbSession, OperatorUser
from schemas.common import ExportRequest, ExportResponse
from services.settings_service import ExportService

router = APIRouter(prefix="/export", tags=["Export"])


@router.post("", response_model=ExportResponse, status_code=201)
async def create_export(
    data: ExportRequest, db: DbSession, current_user: OperatorUser
) -> ExportResponse:
    job = await ExportService(db).create_export(data, current_user.user_id)
    return ExportResponse.model_validate(job)
