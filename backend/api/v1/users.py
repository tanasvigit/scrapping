"""User management routes."""
from fastapi import APIRouter, Query

from core.dependencies import AdminUser, DbSession
from models.user import UserRole
from schemas.common import MessageResponse
from schemas.user import UserCreate, UserListResponse, UserResponse, UserUpdate
from services.user_service import UserService

router = APIRouter(prefix="/users", tags=["User Management"])


@router.get("", response_model=UserListResponse)
async def list_users(
    db: DbSession,
    _: AdminUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
) -> UserListResponse:
    items, total = await UserService(db).list_users(page=page, page_size=page_size)
    return UserListResponse(
        items=[UserResponse.model_validate(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=UserResponse, status_code=201)
async def create_user(data: UserCreate, db: DbSession, _: AdminUser) -> UserResponse:
    user = await UserService(db).create_user(data)
    return UserResponse.model_validate(user)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: DbSession, _: AdminUser) -> UserResponse:
    user = await UserService(db).get_user(user_id)
    return UserResponse.model_validate(user)


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int, data: UserUpdate, db: DbSession, _: AdminUser
) -> UserResponse:
    user = await UserService(db).update_user(user_id, data)
    return UserResponse.model_validate(user)


@router.delete("/{user_id}", response_model=MessageResponse)
async def delete_user(user_id: int, db: DbSession, _: AdminUser) -> MessageResponse:
    await UserService(db).delete_user(user_id)
    return MessageResponse(message="User deleted")
