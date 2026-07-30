"""FastAPI dependency injection helpers."""
from typing import Annotated, AsyncGenerator, Optional

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import ForbiddenError, UnauthorizedError
from core.security import decode_token
from database.session import get_db_session
from models.user import UserRole
from repositories.user_repository import UserRepository
from schemas.auth import TokenPayload

security_scheme = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_db_session():
        yield session


DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DbSession,
    credentials: Annotated[
        Optional[HTTPAuthorizationCredentials], Depends(security_scheme)
    ] = None,
) -> TokenPayload:
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Missing authentication token")
    try:
        payload = decode_token(credentials.credentials)
    except ValueError as exc:
        raise UnauthorizedError(str(exc)) from exc

    if payload.get("type") != "access":
        raise UnauthorizedError("Invalid token type")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("Invalid token subject")

    repo = UserRepository(db)
    user = await repo.get_by_id(int(user_id))
    if user is None or not user.is_active:
        raise UnauthorizedError("User not found or inactive")

    return TokenPayload(
        user_id=user.id,
        email=user.email,
        role=user.role,
        full_name=user.full_name,
    )


CurrentUser = Annotated[TokenPayload, Depends(get_current_user)]


def require_roles(*roles: UserRole):
    async def _checker(current_user: CurrentUser) -> TokenPayload:
        if current_user.role not in roles and current_user.role != UserRole.ADMIN:
            raise ForbiddenError("Insufficient permissions")
        return current_user

    return _checker


AdminUser = Annotated[TokenPayload, Depends(require_roles(UserRole.ADMIN))]
ManagerUser = Annotated[
    TokenPayload, Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER))
]
OperatorUser = Annotated[
    TokenPayload,
    Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER, UserRole.OPERATOR)),
]
