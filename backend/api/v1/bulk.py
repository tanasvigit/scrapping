"""Bulk actions and revalidation API."""
from typing import Any, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from core.dependencies import DbSession, OperatorUser
from schemas.common import MessageResponse
from services.bulk_service import BulkService, RevalidationService
from services.enterprise_service import AuditService, NotificationService
from services.discovery_service import get_queue

router = APIRouter(tags=["Bulk & Revalidation"])


class BulkIdsRequest(BaseModel):
    ids: list[int] = Field(..., min_length=1)


class BulkUpdateRequest(BulkIdsRequest):
    fields: dict[str, Any]


class BulkRevalidateRequest(BulkIdsRequest):
    mode: str = Field(default="full", pattern="^(full|email|phone|website)$")


@router.post("/results/bulk-update", response_model=MessageResponse)
async def bulk_update(data: BulkUpdateRequest, db: DbSession, user: OperatorUser):
    count = await BulkService(db).bulk_update(data.ids, data.fields)
    await AuditService(db).log(
        action="bulk_update",
        resource_type="education_lead",
        user_id=user.user_id,
        details={"count": count, "fields": data.fields},
    )
    return MessageResponse(message=f"Updated {count} records", detail={"updated": count})


@router.post("/results/bulk-revalidate", response_model=MessageResponse)
async def bulk_revalidate(data: BulkRevalidateRequest, db: DbSession, user: OperatorUser):
    result = await BulkService(db).bulk_revalidate(
        data.ids, mode=data.mode, user_id=user.user_id
    )
    await NotificationService(db).create(
        title="Bulk revalidation completed",
        message=f"Success={result['success']} Failed={result['failed']}",
        type="revalidate",
        user_id=user.user_id,
        meta=result,
    )
    return MessageResponse(message="Bulk revalidation finished", detail=result)


@router.post("/results/bulk-crawl", response_model=MessageResponse)
async def bulk_crawl(data: BulkIdsRequest, db: DbSession, user: OperatorUser):
    queue = await get_queue()
    count = await BulkService(db).enqueue_website_crawl(data.ids, queue)
    return MessageResponse(message=f"Enqueued {count} website crawls", detail={"enqueued": count})


@router.post("/results/{lead_id}/revalidate", response_model=MessageResponse)
async def revalidate_one(
    lead_id: int,
    db: DbSession,
    user: OperatorUser,
    mode: str = "full",
):
    lead = await RevalidationService(db).revalidate(
        lead_id, mode=mode, user_id=user.user_id
    )
    return MessageResponse(
        message="Lead revalidated",
        detail={"id": lead.id, "status": lead.status},
    )
