"""User repository."""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User
from repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email.lower())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_users(
        self, *, page: int = 1, page_size: int = 25
    ) -> tuple[list[User], int]:
        total = await self.count()
        items = await self.list(
            offset=(page - 1) * page_size,
            limit=page_size,
            order_by=User.created_at.desc(),
        )
        return items, total
