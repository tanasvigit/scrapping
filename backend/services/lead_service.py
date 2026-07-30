"""Lead / results service."""
import math

from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import NotFoundError
from models.education_lead import EducationLead
from repositories.lead_repository import LeadRepository
from schemas.lead import LeadCreate, LeadFilterParams, LeadListResponse, LeadResponse, LeadUpdate


class LeadService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = LeadRepository(session)

    async def list_leads(self, params: LeadFilterParams) -> LeadListResponse:
        items, total = await self.repo.search(params)
        total_pages = math.ceil(total / params.page_size) if params.page_size else 0
        return LeadListResponse(
            items=[LeadResponse.model_validate(i) for i in items],
            total=total,
            page=params.page,
            page_size=params.page_size,
            total_pages=total_pages,
        )

    async def get_lead(self, lead_id: int) -> EducationLead:
        lead = await self.repo.get_by_id(lead_id)
        if lead is None:
            raise NotFoundError("Lead not found")
        return lead

    async def create_lead(self, data: LeadCreate) -> EducationLead:
        return await self.repo.create(**data.model_dump())

    async def update_lead(self, lead_id: int, data: LeadUpdate) -> EducationLead:
        lead = await self.get_lead(lead_id)
        return await self.repo.update(lead, **data.model_dump(exclude_unset=True))

    async def delete_lead(self, lead_id: int) -> None:
        lead = await self.get_lead(lead_id)
        await self.repo.delete(lead)

    async def bulk_delete(self, lead_ids: list[int]) -> int:
        deleted = 0
        for lead_id in lead_ids:
            lead = await self.repo.get_by_id(lead_id)
            if lead:
                await self.repo.delete(lead)
                deleted += 1
        return deleted
