"""Deduplication and merge helpers for institution leads."""
from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Optional
from urllib.parse import urlparse

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from engine.models import NormalizedLead
from models.education_lead import EducationLead


def _norm_url(url: str | None) -> str | None:
    if not url:
        return None
    raw = url.strip().lower()
    if not raw.startswith("http"):
        raw = "https://" + raw
    parsed = urlparse(raw)
    host = (parsed.netloc or "").removeprefix("www.")
    path = (parsed.path or "").rstrip("/")
    return f"{host}{path}" if host else None


def _norm_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def name_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, _norm_name(a), _norm_name(b)).ratio()


class LeadDeduplicator:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def find_duplicate(self, lead: NormalizedLead) -> Optional[EducationLead]:
        filters = []
        if lead.google_maps_url:
            filters.append(EducationLead.google_maps_url == lead.google_maps_url)
        website = _norm_url(lead.website)
        if website:
            # Match by host containment via exact website field when possible
            filters.append(EducationLead.website.ilike(f"%{website.split('/')[0]}%"))
        if lead.primary_email:
            filters.append(EducationLead.primary_email == lead.primary_email)
        if lead.primary_phone:
            filters.append(EducationLead.primary_phone == lead.primary_phone)

        candidates: list[EducationLead] = []
        if filters:
            stmt = select(EducationLead).where(or_(*filters)).limit(20)
            result = await self.session.execute(stmt)
            candidates = list(result.scalars().all())

        for existing in candidates:
            if lead.google_maps_url and existing.google_maps_url == lead.google_maps_url:
                return existing
            if website and _norm_url(existing.website) == website:
                return existing
            if lead.primary_email and existing.primary_email == lead.primary_email:
                if name_similarity(existing.institution_name, lead.institution_name) >= 0.6:
                    return existing
            if lead.primary_phone and existing.primary_phone == lead.primary_phone:
                if name_similarity(existing.institution_name, lead.institution_name) >= 0.7:
                    return existing
            if (
                existing.city
                and lead.city
                and existing.city.lower() == lead.city.lower()
                and name_similarity(existing.institution_name, lead.institution_name) >= 0.92
            ):
                return existing
        return None


CONFIDENCE_RANK = {
    "verified": 4,
    "enriched": 3,
    "new": 2,
    "duplicate": 1,
    "invalid": 0,
}


def merge_lead(existing: EducationLead, incoming: NormalizedLead) -> EducationLead:
    """Merge without overwriting higher-confidence verified fields with weaker data."""
    existing_rank = CONFIDENCE_RANK.get(existing.status, 1)
    incoming_rank = CONFIDENCE_RANK.get(incoming.status, 1)

    def prefer(old, new, *, force_if_empty: bool = True):
        if old and existing_rank > incoming_rank:
            return old
        if new and (not old or force_if_empty):
            return new if not old else old
        if new and incoming_rank >= existing_rank:
            return new
        return old

    # Never wipe verified contact fields with empties
    if not existing.website and incoming.website:
        existing.website = incoming.website
    if not existing.address and incoming.address:
        existing.address = incoming.address
    if not existing.postal_code and incoming.postal_code:
        existing.postal_code = incoming.postal_code
    if not existing.city and incoming.city:
        existing.city = incoming.city
    if not existing.state and incoming.state:
        existing.state = incoming.state
    if not existing.google_maps_url and incoming.google_maps_url:
        existing.google_maps_url = incoming.google_maps_url

    # Merge emails
    emails = set(existing.additional_emails or [])
    if existing.primary_email:
        emails.add(existing.primary_email)
    if incoming.primary_email:
        emails.add(incoming.primary_email)
    emails.update(incoming.additional_emails or [])
    emails.discard(None)
    if existing.primary_email:
        emails.discard(existing.primary_email)
        existing.additional_emails = sorted(emails) or None
    elif incoming.primary_email:
        existing.primary_email = incoming.primary_email
        emails.discard(incoming.primary_email)
        existing.additional_emails = sorted(emails) or None

    phones = set(existing.additional_phones or [])
    if existing.primary_phone:
        phones.add(existing.primary_phone)
    if incoming.primary_phone:
        phones.add(incoming.primary_phone)
    phones.update(incoming.additional_phones or [])
    phones.discard(None)
    if existing.primary_phone:
        phones.discard(existing.primary_phone)
        existing.additional_phones = sorted(phones) or None
    elif incoming.primary_phone:
        existing.primary_phone = incoming.primary_phone
        phones.discard(incoming.primary_phone)
        existing.additional_phones = sorted(phones) or None

    # Enrichment data merge
    base = dict(existing.enrichment_data or {})
    base.update(incoming.enrichment_data or {})
    for key in ("latitude", "longitude", "google_rating", "review_count", "business_category"):
        val = getattr(incoming, key, None)
        if val is not None:
            base[key] = val
    existing.enrichment_data = base

    if existing.status == "new" and incoming.status in ("enriched", "verified"):
        existing.status = incoming.status
    elif existing.status == "enriched" and incoming.status == "verified":
        existing.status = "verified"

    return existing
