"""Auth API routes."""
from fastapi import APIRouter

from core.dependencies import CurrentUser, DbSession
from schemas.auth import LoginRequest, RefreshRequest, TokenPayload, TokenResponse
from schemas.common import MessageResponse
from services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: DbSession) -> TokenResponse:
    return await AuthService(db).login(data)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, db: DbSession) -> TokenResponse:
    return await AuthService(db).refresh(data.refresh_token)


@router.get("/me", response_model=TokenPayload)
async def me(current_user: CurrentUser) -> TokenPayload:
    return current_user


@router.post("/logout", response_model=MessageResponse)
async def logout(current_user: CurrentUser) -> MessageResponse:
    # JWT is stateless; client discards tokens. Hook for future blacklist.
    return MessageResponse(message="Logged out successfully", detail={"user_id": current_user.user_id})
