"""Education lead repository optimized for large datasets."""
from typing import Optional

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.education_lead import EducationLead
from repositories.base import BaseRepository
from schemas.lead import LeadFilterParams


class LeadRepository(BaseRepository[EducationLead]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(EducationLead, session)

    def _build_filters(self, params: LeadFilterParams) -> list:
        filters = []
        if params.search:
            term = f"%{params.search.strip()}%"
            filters.append(
                or_(
                    EducationLead.institution_name.ilike(term),
                    EducationLead.primary_email.ilike(term),
                    EducationLead.primary_phone.ilike(term),
                    EducationLead.city.ilike(term),
                    EducationLead.website.ilike(term),
                )
            )
        if params.institution_type:
            filters.append(EducationLead.institution_type == params.institution_type)
        if params.city:
            filters.append(EducationLead.city.ilike(params.city))
        if params.state:
            filters.append(EducationLead.state.ilike(params.state))
        if params.country:
            filters.append(EducationLead.country.ilike(params.country))
        if params.status:
            filters.append(EducationLead.status == params.status)
        if params.has_email is True:
            filters.append(EducationLead.primary_email.isnot(None))
        elif params.has_email is False:
            filters.append(EducationLead.primary_email.is_(None))
        if params.has_phone is True:
            filters.append(EducationLead.primary_phone.isnot(None))
        elif params.has_phone is False:
            filters.append(EducationLead.primary_phone.is_(None))
        if params.has_website is True:
            filters.append(EducationLead.website.isnot(None))
        elif params.has_website is False:
            filters.append(EducationLead.website.is_(None))
        return filters

    async def search(self, params: LeadFilterParams) -> tuple[list[EducationLead], int]:
        filters = self._build_filters(params)
        count_stmt = select(func.count()).select_from(EducationLead)
        if filters:
            count_stmt = count_stmt.where(and_(*filters))
        total = int((await self.session.execute(count_stmt)).scalar_one())

        sort_column = getattr(EducationLead, params.sort_by, EducationLead.created_at)
        order = sort_column.desc() if params.sort_order == "desc" else sort_column.asc()

        stmt = select(EducationLead)
        if filters:
            stmt = stmt.where(and_(*filters))
        stmt = (
            stmt.order_by(order)
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total

    async def count_with_email(self) -> int:
        stmt = select(func.count()).select_from(EducationLead).where(
            EducationLead.primary_email.isnot(None)
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def count_with_phone(self) -> int:
        stmt = select(func.count()).select_from(EducationLead).where(
            EducationLead.primary_phone.isnot(None)
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def count_distinct_states(self) -> int:
        stmt = select(func.count(func.distinct(EducationLead.state))).where(
            EducationLead.state.isnot(None)
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def count_since(self, since) -> int:
        stmt = select(func.count()).select_from(EducationLead).where(
            EducationLead.created_at >= since
        )
        return int((await self.session.execute(stmt)).scalar_one())

    async def get_by_google_maps_url(self, url: str) -> Optional[EducationLead]:
        stmt = select(EducationLead).where(EducationLead.google_maps_url == url)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
