"""Discovery job repository."""
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.discovery_job import DiscoveryJob, JobStatus
from repositories.base import BaseRepository


class DiscoveryRepository(BaseRepository[DiscoveryJob]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(DiscoveryJob, session)

    async def list_jobs(
        self,
        *,
        page: int = 1,
        page_size: int = 25,
        status: Optional[str] = None,
    ) -> tuple[list[DiscoveryJob], int]:
        filters = []
        if status:
            filters.append(DiscoveryJob.status == status)

        count_stmt = select(func.count()).select_from(DiscoveryJob)
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = int((await self.session.execute(count_stmt)).scalar_one())

        stmt = select(DiscoveryJob)
        if filters:
            stmt = stmt.where(*filters)
        stmt = (
            stmt.order_by(DiscoveryJob.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def count_by_status(self, status: str) -> int:
        return await self.count(DiscoveryJob.status == status)

    async def count_active(self) -> int:
        stmt = select(func.count()).select_from(DiscoveryJob).where(
            DiscoveryJob.status.in_([JobStatus.PENDING.value, JobStatus.RUNNING.value])
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def recent(self, limit: int = 5) -> list[DiscoveryJob]:
        return await self.list(
            offset=0, limit=limit, order_by=DiscoveryJob.created_at.desc()
        )
