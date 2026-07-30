"""Import / enhanced export services for CSV, JSON, Excel."""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from openpyxl import Workbook, load_workbook
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from core.logging import get_logger
from engine.dedupe.deduplicator import LeadDeduplicator, merge_lead
from engine.models import NormalizedLead
from engine.persistence import LeadPersistenceService
from models.education_lead import EducationLead
from models.export_job import ExportJob
from repositories.lead_repository import LeadRepository
from schemas.lead import LeadFilterParams
from scrapers.validators.fields import normalize_institution_name

logger = get_logger(__name__)
settings = get_settings()

EXPORT_COLUMNS = [
    "id",
    "institution_name",
    "institution_type",
    "website",
    "address",
    "postal_code",
    "city",
    "state",
    "country",
    "primary_phone",
    "additional_phones",
    "primary_email",
    "additional_emails",
    "google_maps_url",
    "source_url",
    "status",
    "created_at",
]


class EnhancedExportService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.leads = LeadRepository(session)

    async def export(
        self,
        *,
        format: str,
        filters: dict | None,
        columns: list[str] | None,
        ids: list[int] | None,
        user_id: int,
    ) -> ExportJob:
        job = ExportJob(
            format=format,
            status="processing",
            filters={**(filters or {}), "ids": ids},
            created_by=user_id,
            row_count=0,
        )
        self.session.add(job)
        await self.session.flush()

        cols = [c for c in (columns or EXPORT_COLUMNS) if c in EXPORT_COLUMNS or c == "id"]
        rows = await self._fetch_rows(filters or {}, ids)

        export_dir = Path(settings.export_dir)
        export_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filepath = export_dir / f"export_{job.id}_{stamp}.{format if format != 'xlsx' else 'xlsx'}"

        if format == "json":
            payload = [{c: self._serialize(getattr(r, c, None)) for c in cols} for r in rows]
            filepath.write_text(json.dumps(payload, default=str, indent=2), encoding="utf-8")
        elif format == "xlsx":
            wb = Workbook(write_only=True)
            ws = wb.create_sheet("leads")
            ws.append(cols)
            for r in rows:
                ws.append([self._serialize(getattr(r, c, None)) for c in cols])
            wb.save(filepath)
        else:
            with filepath.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=cols)
                writer.writeheader()
                for r in rows:
                    writer.writerow({c: self._serialize(getattr(r, c, None)) for c in cols})

        job.status = "completed"
        job.file_path = str(filepath)
        job.row_count = len(rows)
        job.completed_at = datetime.now(timezone.utc)
        await self.session.flush()
        return job

    async def _fetch_rows(self, filters: dict, ids: list[int] | None) -> list[EducationLead]:
        if ids:
            from sqlalchemy import select

            result = await self.session.execute(
                select(EducationLead).where(EducationLead.id.in_(ids))
            )
            return list(result.scalars().all())

        allowed = {
            "search",
            "institution_type",
            "city",
            "state",
            "country",
            "status",
            "has_email",
            "has_phone",
            "has_website",
        }
        kwargs = {k: v for k, v in filters.items() if k in allowed}
        # Stream in pages (LeadFilterParams.page_size max is 200)
        page = 1
        page_size = 200
        all_rows: list[EducationLead] = []
        while len(all_rows) < settings.max_export_rows:
            params = LeadFilterParams(page=page, page_size=page_size, **kwargs)
            items, total = await self.leads.search(params)
            all_rows.extend(items)
            if not items or len(all_rows) >= total:
                break
            page += 1
        return all_rows[: settings.max_export_rows]

    @staticmethod
    def _serialize(value: Any) -> Any:
        if isinstance(value, list):
            return ";".join(str(v) for v in value)
        if isinstance(value, datetime):
            return value.isoformat()
        return value


class ImportService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.persistence = LeadPersistenceService(session)
        self.deduper = LeadDeduplicator(session)

    async def import_bytes(
        self, content: bytes, filename: str, user_id: int
    ) -> dict[str, int]:
        name = filename.lower()
        if name.endswith(".json"):
            records = json.loads(content.decode("utf-8"))
            if isinstance(records, dict):
                records = records.get("items") or records.get("data") or [records]
        elif name.endswith(".xlsx") or name.endswith(".xls"):
            records = self._parse_xlsx(content)
        else:
            records = self._parse_csv(content.decode("utf-8-sig"))

        created = merged = skipped = 0
        for raw in records:
            lead = self._to_normalized(raw)
            if not lead.institution_name:
                skipped += 1
                continue
            existing = await self.deduper.find_duplicate(lead)
            if existing:
                merge_lead(existing, lead)
                merged += 1
            else:
                self.persistence.buffer(lead)
                if len(self.persistence._buffer) >= 50:
                    c, s = await self.persistence.flush()
                    created += c
                    skipped += s
        c, s = await self.persistence.flush()
        created += c
        skipped += s
        await self.session.flush()
        return {"created": created, "merged": merged, "skipped": skipped, "total": len(records)}

    def _parse_csv(self, text: str) -> list[dict]:
        reader = csv.DictReader(io.StringIO(text))
        return [dict(row) for row in reader]

    def _parse_xlsx(self, content: bytes) -> list[dict]:
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        headers = [str(h).strip() if h else f"col_{i}" for i, h in enumerate(rows[0])]
        out = []
        for row in rows[1:]:
            out.append({headers[i]: row[i] for i in range(len(headers)) if i < len(row)})
        return out

    def _to_normalized(self, raw: dict) -> NormalizedLead:
        def g(*keys):
            for k in keys:
                for rk, rv in raw.items():
                    if rk.lower().replace(" ", "_") == k:
                        return rv
            return None

        name = normalize_institution_name(str(g("institution_name", "name") or ""))
        phones = []
        emails = []
        p = g("primary_phone", "phone")
        if p:
            phones.append(str(p))
        e = g("primary_email", "email")
        if e:
            emails.append(str(e))
        add_p = g("additional_phones")
        if add_p:
            phones.extend(str(add_p).split(";"))
        add_e = g("additional_emails")
        if add_e:
            emails.extend(str(add_e).split(";"))

        return NormalizedLead(
            institution_name=name,
            institution_type=str(g("institution_type", "type") or "other"),
            website=str(g("website") or "") or None,
            address=str(g("address") or "") or None,
            postal_code=str(g("postal_code", "pincode") or "") or None,
            city=str(g("city") or "") or None,
            state=str(g("state") or "") or None,
            country=str(g("country") or "India"),
            primary_phone=phones[0] if phones else None,
            additional_phones=phones[1:],
            primary_email=emails[0] if emails else None,
            additional_emails=emails[1:],
            google_maps_url=str(g("google_maps_url") or "") or None,
            source_url=str(g("source_url") or "") or None,
            status=str(g("status") or "new"),
            enrichment_data={"imported": True},
            confidence=0.6,
        )
