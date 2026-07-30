"""Notifications, monitoring, scheduler, audit APIs."""
from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from core.dependencies import AdminUser, CurrentUser, DbSession, ManagerUser
from schemas.common import MessageResponse
from services.enterprise_service import (
    AuditService,
    MonitoringService,
    NotificationService,
    SchedulerService,
)

router = APIRouter(tags=["Enterprise Ops"])


class ScheduleCreate(BaseModel):
    name: str
    job_type: str = Field(..., pattern="^(discovery|revalidate|backup)$")
    cron: str = Field(..., min_length=1, max_length=100, examples=["0 2 * * *"])
    timezone: str = "Asia/Kolkata"
    payload: Optional[dict[str, Any]] = None


class ScheduleUpdate(BaseModel):
    name: Optional[str] = None
    cron: Optional[str] = None
    is_enabled: Optional[bool] = None
    payload: Optional[dict[str, Any]] = None


@router.get("/notifications")
async def list_notifications(
    db: DbSession,
    user: CurrentUser,
    unread_only: bool = False,
    limit: int = Query(50, le=200),
):
    items = await NotificationService(db).list_for_user(
        user.user_id, unread_only=unread_only, limit=limit
    )
    return {
        "items": [
            {
                "id": n.id,
                "type": n.type,
                "title": n.title,
                "message": n.message,
                "severity": n.severity,
                "is_read": n.is_read,
                "meta": n.meta,
                "created_at": n.created_at,
            }
            for n in items
        ]
    }


@router.post("/notifications/{notification_id}/read", response_model=MessageResponse)
async def mark_notification_read(
    notification_id: int, db: DbSession, user: CurrentUser
):
    await NotificationService(db).mark_read(notification_id, user.user_id)
    return MessageResponse(message="Marked as read")


@router.get("/monitoring")
async def monitoring_snapshot(db: DbSession, _: ManagerUser):
    """System monitoring: CPU, RAM, disk, Redis, DB, queue."""
    return await MonitoringService(db).snapshot()


@router.get("/schedules")
async def list_schedules(db: DbSession, _: ManagerUser):
    jobs = await SchedulerService(db).list_jobs()
    return {
        "items": [
            {
                "id": j.id,
                "name": j.name,
                "job_type": j.job_type,
                "cron": j.cron,
                "timezone": j.timezone,
                "payload": j.payload,
                "is_enabled": j.is_enabled,
                "last_run_at": j.last_run_at,
                "next_run_at": j.next_run_at,
                "last_status": j.last_status,
                "created_at": j.created_at,
            }
            for j in jobs
        ]
    }


@router.post("/schedules", status_code=201)
async def create_schedule(data: ScheduleCreate, db: DbSession, user: ManagerUser):
    job = await SchedulerService(db).create(
        name=data.name,
        job_type=data.job_type,
        cron=data.cron,
        payload=data.payload,
        user_id=user.user_id,
        timezone_name=data.timezone,
    )
    await AuditService(db).log(
        action="schedule_create",
        resource_type="scheduled_job",
        user_id=user.user_id,
        resource_id=str(job.id),
    )
    return {"id": job.id, "name": job.name, "cron": job.cron, "job_type": job.job_type}


@router.put("/schedules/{schedule_id}")
async def update_schedule(
    schedule_id: int, data: ScheduleUpdate, db: DbSession, _: ManagerUser
):
    job = await SchedulerService(db).update(
        schedule_id, **data.model_dump(exclude_unset=True)
    )
    return {"id": job.id, "is_enabled": job.is_enabled, "cron": job.cron}


@router.delete("/schedules/{schedule_id}", response_model=MessageResponse)
async def delete_schedule(schedule_id: int, db: DbSession, _: ManagerUser):
    await SchedulerService(db).delete(schedule_id)
    return MessageResponse(message="Schedule deleted")


@router.get("/audit")
async def list_audit(
    db: DbSession,
    _: AdminUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, le=200),
):
    from models.enterprise import AuditLog
    from sqlalchemy import select, func

    total = int(
        (await db.execute(select(func.count()).select_from(AuditLog))).scalar_one()
    )
    rows = (
        await db.execute(
            select(AuditLog)
            .order_by(AuditLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": r.id,
                "user_id": r.user_id,
                "action": r.action,
                "resource_type": r.resource_type,
                "resource_id": r.resource_id,
                "details": r.details,
                "created_at": r.created_at,
            }
            for r in rows
        ],
    }
