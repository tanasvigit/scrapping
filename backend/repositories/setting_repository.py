"""Settings and logs repositories."""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.log import AppLog
from models.setting import AppSetting
from models.export_job import ExportJob
from repositories.base import BaseRepository


class SettingRepository(BaseRepository[AppSetting]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AppSetting, session)

    async def get_by_key(self, key: str) -> Optional[AppSetting]:
        stmt = select(AppSetting).where(AppSetting.key == key)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_category(self, category: str) -> list[AppSetting]:
        stmt = select(AppSetting).where(AppSetting.category == category)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def upsert(
        self, category: str, key: str, value: dict, description: Optional[str] = None
    ) -> AppSetting:
        existing = await self.get_by_key(key)
        if existing:
            return await self.update(existing, value=value, description=description)
        return await self.create(
            category=category, key=key, value=value, description=description
        )

    async def all_settings(self) -> list[AppSetting]:
        stmt = select(AppSetting).order_by(AppSetting.category, AppSetting.key)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


class LogRepository(BaseRepository[AppLog]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AppLog, session)

    async def list_logs(
        self,
        *,
        page: int = 1,
        page_size: int = 50,
        level: Optional[str] = None,
        category: Optional[str] = None,
        search: Optional[str] = None,
    ) -> tuple[list[AppLog], int]:
        filters = []
        if level:
            filters.append(AppLog.level == level)
        if category:
            filters.append(AppLog.category == category)
        if search:
            filters.append(AppLog.message.ilike(f"%{search}%"))

        total = await self.count(*filters) if filters else await self.count()
        stmt = select(AppLog)
        if filters:
            stmt = stmt.where(*filters)
        stmt = (
            stmt.order_by(AppLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total


class ExportRepository(BaseRepository[ExportJob]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ExportJob, session)
