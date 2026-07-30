"""Bulk operations, revalidation, and lead history."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import NotFoundError, ValidationError
from core.logging import get_logger
from engine.persistence import LeadPersistenceService
from engine.queue.redis_queue import RedisQueue
from models.education_lead import EducationLead, LeadStatus
from models.enterprise import LeadHistory
from scrapers.validators.fields import (
    is_valid_email,
    normalize_email,
    normalize_phone,
    select_primary_email,
    select_primary_phone,
)
from scrapers.website_enricher import WebsiteEnrichmentScraper

logger = get_logger(__name__)


class BulkService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _leads(self, ids: list[int]) -> list[EducationLead]:
        if not ids:
            raise ValidationError("No IDs provided")
        result = await self.session.execute(
            select(EducationLead).where(EducationLead.id.in_(ids))
        )
        return list(result.scalars().all())

    async def bulk_delete(self, ids: list[int]) -> int:
        leads = await self._leads(ids)
        for lead in leads:
            await self.session.delete(lead)
        await self.session.flush()
        return len(leads)

    async def bulk_update(self, ids: list[int], fields: dict[str, Any]) -> int:
        allowed = {"status", "institution_type", "state", "city", "country"}
        payload = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not payload:
            raise ValidationError("No valid fields to update")
        leads = await self._leads(ids)
        for lead in leads:
            for k, v in payload.items():
                setattr(lead, k, v)
        await self.session.flush()
        return len(leads)

    async def bulk_revalidate(
        self, ids: list[int], *, mode: str = "full", user_id: int | None = None
    ) -> dict:
        revalidator = RevalidationService(self.session)
        ok = fail = 0
        for lead_id in ids:
            try:
                await revalidator.revalidate(lead_id, mode=mode, user_id=user_id)
                ok += 1
            except Exception as exc:
                logger.warning("Revalidate failed for %s: %s", lead_id, exc)
                fail += 1
        return {"success": ok, "failed": fail}

    async def enqueue_website_crawl(self, ids: list[int], queue: RedisQueue) -> int:
        leads = await self._leads(ids)
        count = 0
        for lead in leads:
            if lead.website:
                await queue.enqueue_enrichment(lead.id, lead.discovery_job_id)
                count += 1
        return count


class RevalidationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def revalidate(
        self,
        lead_id: int,
        *,
        mode: str = "full",
        user_id: int | None = None,
    ) -> EducationLead:
        lead = await self.session.get(EducationLead, lead_id)
        if lead is None:
            raise NotFoundError("Lead not found")

        changes: list[tuple[str, str | None, str | None]] = []

        if mode in ("email", "full"):
            emails = list(lead.additional_emails or [])
            if lead.primary_email:
                emails.append(lead.primary_email)
            valid = [e for e in (normalize_email(x) for x in emails) if e and is_valid_email(e)]
            primary, extra = select_primary_email(valid, lead.website)
            if primary != lead.primary_email:
                changes.append(("primary_email", lead.primary_email, primary))
                lead.primary_email = primary
            lead.additional_emails = extra or None

        if mode in ("phone", "full"):
            phones = list(lead.additional_phones or [])
            if lead.primary_phone:
                phones.append(lead.primary_phone)
            from scrapers.extractors.phone_extractor import normalize_phone as np

            valid_phones = [p for p in (np(x) for x in phones) if p]
            primary_p, extra_p = select_primary_phone(valid_phones)
            if primary_p != lead.primary_phone:
                changes.append(("primary_phone", lead.primary_phone, primary_p))
                lead.primary_phone = primary_p
            lead.additional_phones = extra_p or None

        if mode in ("website", "full") and lead.website:
            enricher = WebsiteEnrichmentScraper()
            await enricher.start()
            try:
                result = await enricher.enrich(lead.website)
                persistence = LeadPersistenceService(self.session)
                await persistence.apply_enrichment(lead, result)
                changes.append(("enrichment", None, f"pages={len(result.pages_visited)}"))
            finally:
                await enricher.stop()

        lead.last_scraped_at = datetime.now(timezone.utc)
        if lead.status == LeadStatus.NEW.value:
            lead.status = LeadStatus.ENRICHED.value

        for field, old, new in changes:
            self.session.add(
                LeadHistory(
                    lead_id=lead.id,
                    change_type="revalidate",
                    field_name=field,
                    old_value=str(old) if old is not None else None,
                    new_value=str(new) if new is not None else None,
                    changed_by=user_id,
                )
            )
        await self.session.flush()
        return lead
