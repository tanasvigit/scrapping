"""Import / Export / Backup APIs."""
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, File, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from core.dependencies import CurrentUser, DbSession, OperatorUser, ManagerUser
from core.exceptions import NotFoundError
from schemas.common import MessageResponse
from services.enterprise_service import AuditService, BackupService, NotificationService
from services.import_export_service import EnhancedExportService, ImportService
from models.export_job import ExportJob
from sqlalchemy import select

router = APIRouter(tags=["Import Export Backup"])


class ExportRequest(BaseModel):
    format: str = Field(default="csv", pattern="^(csv|json|xlsx)$")
    filters: Optional[dict[str, Any]] = None
    columns: Optional[list[str]] = None
    ids: Optional[list[int]] = None


@router.post("/export", status_code=201)
async def create_export(data: ExportRequest, db: DbSession, user: OperatorUser):
    """Export leads to CSV, JSON, or Excel (supports 100k+ via paged fetch)."""
    job = await EnhancedExportService(db).export(
        format=data.format,
        filters=data.filters,
        columns=data.columns,
        ids=data.ids,
        user_id=user.user_id,
    )
    await NotificationService(db).create(
        title="Export completed",
        message=f"Exported {job.row_count} rows as {job.format}",
        type="export",
        severity="success",
        user_id=user.user_id,
        meta={"export_id": job.id, "file_path": job.file_path},
    )
    await AuditService(db).log(
        action="export",
        resource_type="export_job",
        user_id=user.user_id,
        resource_id=str(job.id),
        details={"rows": job.row_count, "format": job.format},
    )
    return {
        "id": job.id,
        "format": job.format,
        "status": job.status,
        "file_path": job.file_path,
        "row_count": job.row_count,
        "created_at": job.created_at,
        "completed_at": job.completed_at,
        "download_url": f"/api/v1/export/{job.id}/download",
    }


@router.get("/export")
async def list_exports(db: DbSession, _: CurrentUser, limit: int = Query(20, le=100)):
    rows = (
        await db.execute(
            select(ExportJob).order_by(ExportJob.created_at.desc()).limit(limit)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": j.id,
                "format": j.format,
                "status": j.status,
                "row_count": j.row_count,
                "file_path": j.file_path,
                "created_at": j.created_at,
                "download_url": f"/api/v1/export/{j.id}/download",
            }
            for j in rows
        ]
    }


@router.get("/export/{export_id}/download")
async def download_export(export_id: int, db: DbSession, _: CurrentUser):
    job = await db.get(ExportJob, export_id)
    if not job or not job.file_path or not Path(job.file_path).exists():
        raise NotFoundError("Export file not found")
    media = {
        "csv": "text/csv",
        "json": "application/json",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }.get(job.format, "application/octet-stream")
    return FileResponse(
        job.file_path,
        media_type=media,
        filename=Path(job.file_path).name,
    )


@router.post("/import")
async def import_leads(
    db: DbSession,
    user: OperatorUser,
    file: UploadFile = File(...),
):
    """Import CSV / Excel / JSON. Deduplicates and merges automatically."""
    content = await file.read()
    result = await ImportService(db).import_bytes(
        content, file.filename or "import.csv", user.user_id
    )
    await NotificationService(db).create(
        title="Import completed",
        message=(
            f"Created {result['created']}, merged {result['merged']}, "
            f"skipped {result['skipped']}"
        ),
        type="import",
        severity="success",
        user_id=user.user_id,
        meta=result,
    )
    await AuditService(db).log(
        action="import",
        resource_type="education_lead",
        user_id=user.user_id,
        details=result,
    )
    return result


@router.post("/backups", status_code=201)
async def create_backup(db: DbSession, user: ManagerUser):
    record = await BackupService(db).create_backup(user.user_id)
    await NotificationService(db).create(
        title="Backup completed",
        message=f"Backup #{record.id} ({record.backup_type}) — {record.status}",
        type="backup",
        user_id=user.user_id,
        meta={"backup_id": record.id, "path": record.file_path},
    )
    return {
        "id": record.id,
        "backup_type": record.backup_type,
        "status": record.status,
        "file_path": record.file_path,
        "size_bytes": record.size_bytes,
        "completed_at": record.completed_at,
        "error_message": record.error_message,
    }


@router.get("/backups")
async def list_backups(db: DbSession, _: ManagerUser):
    rows = await BackupService(db).list_backups()
    return {
        "items": [
            {
                "id": r.id,
                "backup_type": r.backup_type,
                "status": r.status,
                "file_path": r.file_path,
                "size_bytes": r.size_bytes,
                "created_at": r.created_at,
                "completed_at": r.completed_at,
            }
            for r in rows
        ]
    }
