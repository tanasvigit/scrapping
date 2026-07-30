"""Results / leads routes."""
from typing import Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from core.dependencies import CurrentUser, DbSession, OperatorUser
from schemas.common import MessageResponse
from schemas.lead import LeadFilterParams, LeadListResponse, LeadResponse, LeadUpdate
from services.lead_service import LeadService

router = APIRouter(prefix="/results", tags=["Results"])


class BulkDeleteRequest(BaseModel):
    ids: list[int] = Field(..., min_length=1)


@router.get("", response_model=LeadListResponse)
async def list_results(
    db: DbSession,
    _: CurrentUser,
    search: Optional[str] = None,
    institution_type: Optional[str] = None,
    city: Optional[str] = None,
    state: Optional[str] = None,
    country: Optional[str] = None,
    status: Optional[str] = None,
    has_email: Optional[bool] = None,
    has_phone: Optional[bool] = None,
    has_website: Optional[bool] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=200),
    sort_by: str = "created_at",
    sort_order: str = Query("desc", pattern="^(asc|desc)$"),
) -> LeadListResponse:
    params = LeadFilterParams(
        search=search,
        institution_type=institution_type,
        city=city,
        state=state,
        country=country,
        status=status,
        has_email=has_email,
        has_phone=has_phone,
        has_website=has_website,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return await LeadService(db).list_leads(params)


@router.get("/{result_id}", response_model=LeadResponse)
async def get_result(result_id: int, db: DbSession, _: CurrentUser) -> LeadResponse:
    lead = await LeadService(db).get_lead(result_id)
    return LeadResponse.model_validate(lead)


@router.put("/{result_id}", response_model=LeadResponse)
async def update_result(
    result_id: int, data: LeadUpdate, db: DbSession, _: OperatorUser
) -> LeadResponse:
    lead = await LeadService(db).update_lead(result_id, data)
    return LeadResponse.model_validate(lead)


@router.delete("/{result_id}", response_model=MessageResponse)
async def delete_result(
    result_id: int, db: DbSession, _: OperatorUser
) -> MessageResponse:
    await LeadService(db).delete_lead(result_id)
    return MessageResponse(message="Result deleted")


@router.post("/bulk-delete", response_model=MessageResponse)
async def bulk_delete(
    data: BulkDeleteRequest, db: DbSession, _: OperatorUser
) -> MessageResponse:
    count = await LeadService(db).bulk_delete(data.ids)
    return MessageResponse(message=f"Deleted {count} results", detail={"deleted": count})
