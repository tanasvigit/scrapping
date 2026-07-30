"""Authentication service."""
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from core.exceptions import UnauthorizedError
from core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from repositories.user_repository import UserRepository
from schemas.auth import LoginRequest, TokenResponse

settings = get_settings()


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.users = UserRepository(session)

    async def login(self, data: LoginRequest) -> TokenResponse:
        user = await self.users.get_by_email(data.email.lower())
        if user is None or not verify_password(data.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise UnauthorizedError("Account is deactivated")

        claims = {"role": user.role.value, "email": user.email}
        access = create_access_token(str(user.id), claims=claims)
        refresh = create_refresh_token(str(user.id))
        return TokenResponse(
            access_token=access,
            refresh_token=refresh,
            expires_in=settings.access_token_expire_minutes * 60,
        )

    async def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token)
        except ValueError as exc:
            raise UnauthorizedError(str(exc)) from exc

        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid refresh token")

        user = await self.users.get_by_id(int(payload["sub"]))
        if user is None or not user.is_active:
            raise UnauthorizedError("User not found or inactive")

        claims = {"role": user.role.value, "email": user.email}
        access = create_access_token(str(user.id), claims=claims)
        new_refresh = create_refresh_token(str(user.id))
        return TokenResponse(
            access_token=access,
            refresh_token=new_refresh,
            expires_in=settings.access_token_expire_minutes * 60,
        )
