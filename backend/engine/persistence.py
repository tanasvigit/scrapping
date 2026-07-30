"""Lead persistence with batch writes, dedupe, and enrichment merge."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from engine.dedupe.deduplicator import LeadDeduplicator, merge_lead
from engine.models import EnrichmentResult, NormalizedLead
from models.education_lead import EducationLead, LeadStatus
from scrapers.validators.fields import (
    normalize_institution_name,
    select_primary_email,
    select_primary_phone,
)


class LeadPersistenceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.deduper = LeadDeduplicator(session)
        self._buffer: list[NormalizedLead] = []

    def buffer(self, lead: NormalizedLead) -> None:
        lead.institution_name = normalize_institution_name(lead.institution_name)
        primary_email, extra_emails = select_primary_email(
            ([lead.primary_email] if lead.primary_email else []) + lead.additional_emails,
            lead.website,
        )
        primary_phone, extra_phones = select_primary_phone(
            ([lead.primary_phone] if lead.primary_phone else []) + lead.additional_phones
        )
        lead.primary_email = primary_email
        lead.additional_emails = extra_emails
        lead.primary_phone = primary_phone
        lead.additional_phones = extra_phones
        self._buffer.append(lead)

    async def flush(self) -> tuple[int, int]:
        """Flush buffer. Returns (saved_new_or_merged, skipped_invalid)."""
        saved = 0
        skipped = 0
        for lead in self._buffer:
            if not lead.institution_name:
                skipped += 1
                continue
            existing = await self.deduper.find_duplicate(lead)
            if existing:
                merge_lead(existing, lead)
                existing.last_scraped_at = datetime.now(timezone.utc)
                if lead.discovery_job_id and not existing.discovery_job_id:
                    existing.discovery_job_id = lead.discovery_job_id
                saved += 1
            else:
                entity = EducationLead(
                    institution_name=lead.institution_name,
                    institution_type=lead.institution_type,
                    website=lead.website,
                    address=lead.address,
                    postal_code=lead.postal_code,
                    city=lead.city,
                    state=lead.state,
                    country=lead.country,
                    primary_phone=lead.primary_phone,
                    additional_phones=lead.additional_phones or None,
                    primary_email=lead.primary_email,
                    additional_emails=lead.additional_emails or None,
                    google_maps_url=lead.google_maps_url,
                    source_url=lead.source_url,
                    status=lead.status,
                    enrichment_data={
                        **(lead.enrichment_data or {}),
                        "latitude": lead.latitude,
                        "longitude": lead.longitude,
                        "google_rating": lead.google_rating,
                        "review_count": lead.review_count,
                        "business_category": lead.business_category,
                        "confidence": lead.confidence,
                    },
                    discovery_job_id=lead.discovery_job_id,
                    last_scraped_at=datetime.now(timezone.utc),
                )
                self.session.add(entity)
                saved += 1
        self._buffer.clear()
        await self.session.flush()
        return saved, skipped

    async def apply_enrichment(self, lead: EducationLead, enrichment: EnrichmentResult) -> EducationLead:
        emails = list(lead.additional_emails or [])
        if lead.primary_email:
            emails.append(lead.primary_email)
        emails.extend(enrichment.emails)

        phones = list(lead.additional_phones or [])
        if lead.primary_phone:
            phones.append(lead.primary_phone)
        phones.extend(enrichment.phones)

        primary_email, extra_emails = select_primary_email(emails, lead.website)
        primary_phone, extra_phones = select_primary_phone(phones)

        # Never overwrite verified primary with weaker empty
        if primary_email:
            if not lead.primary_email or lead.status != LeadStatus.VERIFIED.value:
                # Prefer official domain already handled in select_primary_email
                if lead.primary_email and lead.primary_email not in extra_emails:
                    if lead.primary_email != primary_email:
                        extra_emails = list(
                            dict.fromkeys([lead.primary_email] + extra_emails)
                        )
                lead.primary_email = lead.primary_email or primary_email
                if not lead.primary_email:
                    lead.primary_email = primary_email
                # If existing primary is gmail and new is official, upgrade
                if lead.primary_email and "gmail.com" in lead.primary_email and primary_email:
                    if "gmail.com" not in primary_email:
                        if lead.primary_email not in extra_emails:
                            extra_emails.append(lead.primary_email)
                        lead.primary_email = primary_email
            lead.additional_emails = [e for e in extra_emails if e != lead.primary_email] or None

        if primary_phone:
            if not lead.primary_phone:
                lead.primary_phone = primary_phone
            lead.additional_phones = [
                p for p in extra_phones if p != lead.primary_phone
            ] or None

        data = dict(lead.enrichment_data or {})
        data["pages_visited"] = enrichment.pages_visited
        data["enrichment_errors"] = enrichment.errors
        lead.enrichment_data = data
        lead.status = LeadStatus.ENRICHED.value
        lead.last_scraped_at = datetime.now(timezone.utc)
        await self.session.flush()
        return lead
