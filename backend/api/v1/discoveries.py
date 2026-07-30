"""Discovery job routes."""
from typing import Optional

from fastapi import APIRouter, Query

from core.dependencies import CurrentUser, DbSession, OperatorUser
from schemas.common import MessageResponse
from schemas.discovery import (
    DiscoveryActionRequest,
    DiscoveryCreate,
    DiscoveryListResponse,
    DiscoveryResponse,
)
from services.discovery_service import DiscoveryService

router = APIRouter(prefix="/discoveries", tags=["Discovery"])


@router.get("", response_model=DiscoveryListResponse)
async def list_discoveries(
    db: DbSession,
    _: CurrentUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    status: Optional[str] = None,
) -> DiscoveryListResponse:
    items, total = await DiscoveryService(db).list_discoveries(
        page=page, page_size=page_size, status=status
    )
    return DiscoveryListResponse(
        items=[DiscoveryResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=DiscoveryResponse, status_code=201)
async def create_discovery(
    data: DiscoveryCreate, db: DbSession, current_user: OperatorUser
) -> DiscoveryResponse:
    job = await DiscoveryService(db).create_discovery(data, current_user.user_id)
    return DiscoveryResponse.model_validate(job)


@router.get("/{discovery_id}", response_model=DiscoveryResponse)
async def get_discovery(
    discovery_id: int, db: DbSession, _: CurrentUser
) -> DiscoveryResponse:
    job = await DiscoveryService(db).get_discovery(discovery_id)
    return DiscoveryResponse.model_validate(job)


@router.post("/{discovery_id}/actions", response_model=DiscoveryResponse)
async def discovery_action(
    discovery_id: int,
    data: DiscoveryActionRequest,
    db: DbSession,
    current_user: OperatorUser,
) -> DiscoveryResponse:
    job = await DiscoveryService(db).apply_action(
        discovery_id, data.action, current_user.user_id
    )
    return DiscoveryResponse.model_validate(job)


@router.delete("/{discovery_id}", response_model=MessageResponse)
async def delete_discovery(
    discovery_id: int, db: DbSession, _: OperatorUser
) -> MessageResponse:
    await DiscoveryService(db).delete_discovery(discovery_id)
    return MessageResponse(message="Discovery job deleted")
