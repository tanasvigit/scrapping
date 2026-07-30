"""User management service."""
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import ConflictError, NotFoundError
from core.security import hash_password
from models.user import User
from repositories.user_repository import UserRepository
from schemas.user import UserCreate, UserUpdate


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = UserRepository(session)

    async def create_user(self, data: UserCreate) -> User:
        existing = await self.repo.get_by_email(data.email.lower())
        if existing:
            raise ConflictError("Email already registered")
        return await self.repo.create(
            email=data.email.lower(),
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            role=data.role,
            is_active=True,
        )

    async def get_user(self, user_id: int) -> User:
        user = await self.repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        return user

    async def list_users(self, page: int = 1, page_size: int = 25) -> tuple[list[User], int]:
        return await self.repo.list_users(page=page, page_size=page_size)

    async def update_user(self, user_id: int, data: UserUpdate) -> User:
        user = await self.get_user(user_id)
        payload = data.model_dump(exclude_unset=True)
        if "password" in payload and payload["password"]:
            payload["hashed_password"] = hash_password(payload.pop("password"))
        else:
            payload.pop("password", None)
        if "email" in payload and payload["email"]:
            payload["email"] = payload["email"].lower()
            other = await self.repo.get_by_email(payload["email"])
            if other and other.id != user_id:
                raise ConflictError("Email already in use")
        return await self.repo.update(user, **payload)

    async def delete_user(self, user_id: int) -> None:
        user = await self.get_user(user_id)
        await self.repo.delete(user)
