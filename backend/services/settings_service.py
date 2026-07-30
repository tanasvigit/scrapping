"""Settings, logging, and export services."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from core.logging import get_logger
from models.export_job import ExportJob
from repositories.lead_repository import LeadRepository
from repositories.setting_repository import ExportRepository, LogRepository, SettingRepository
from schemas.common import ExportRequest, SettingsResponse, SettingsUpdate
from schemas.lead import LeadFilterParams

logger = get_logger(__name__)
app_settings = get_settings()

DEFAULT_SETTINGS: dict[str, dict[str, Any]] = {
    "database": {
        "pool_size": 20,
        "max_overflow": 40,
        "statement_timeout_ms": 30000,
    },
    "worker": {
        "max_workers": 5,
        "queue_name": "discovery",
        "retry_attempts": 3,
        "retry_backoff_seconds": 30,
    },
    "scraping": {
        "default_concurrency": 10,
        "default_max_results": 100,
        "timeout_seconds": 30,
        "rate_limit_per_minute": 30,
        "user_agent": "EducationLeadDiscoveryBot/1.0",
        "respect_robots_txt": True,
        "min_delay_ms": 800,
        "max_delay_ms": 2500,
    },
    "export": {
        "default_format": "csv",
        "max_rows": 100000,
        "include_enrichment": False,
    },
    "import": {
        "default_format": "csv",
        "dedupe_on_import": True,
        "merge_duplicates": True,
    },
    "logging": {
        "level": "INFO",
        "retain_days": 30,
    },
    "redis": {
        "url": "redis://localhost:6379/0",
        "cache_ttl_seconds": 300,
    },
    "api_keys": {
        "google_maps_api_key": "",
        "openai_api_key": "",
    },
}


class SettingsService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = SettingRepository(session)

    async def ensure_defaults(self) -> None:
        for category, values in DEFAULT_SETTINGS.items():
            for key, value in values.items():
                full_key = f"{category}.{key}"
                existing = await self.repo.get_by_key(full_key)
                if existing is None:
                    await self.repo.create(
                        category=category,
                        key=full_key,
                        value={"value": value},
                        description=f"{category} setting: {key}",
                    )

    async def get_settings(self) -> SettingsResponse:
        await self.ensure_defaults()
        rows = await self.repo.all_settings()
        payload: dict[str, dict[str, Any]] = {
            "database": {},
            "worker": {},
            "scraping": {},
            "export": {},
            "import": {},
            "logging": {},
            "redis": {},
            "api_keys": {},
        }
        for row in rows:
            short_key = row.key.split(".", 1)[-1]
            raw = row.value.get("value") if isinstance(row.value, dict) else row.value
            if row.category in payload:
                payload[row.category][short_key] = raw
        return SettingsResponse.model_validate(payload)

    async def update_settings(self, data: SettingsUpdate) -> SettingsResponse:
        mapping = data.model_dump(exclude_unset=True, by_alias=True)
        for category, section in mapping.items():
            if not section:
                continue
            for key, value in section.items():
                await self.repo.upsert(
                    category=category,
                    key=f"{category}.{key}",
                    value={"value": value},
                )
        return await self.get_settings()


class LogService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = LogRepository(session)

    async def list_logs(
        self,
        page: int = 1,
        page_size: int = 50,
        level: Optional[str] = None,
        category: Optional[str] = None,
        search: Optional[str] = None,
    ):
        return await self.repo.list_logs(
            page=page, page_size=page_size, level=level, category=category, search=search
        )

    async def write(
        self,
        level: str,
        category: str,
        message: str,
        *,
        details: Optional[dict] = None,
        user_id: Optional[int] = None,
        job_id: Optional[int] = None,
        source: Optional[str] = None,
    ):
        return await self.repo.create(
            level=level,
            category=category,
            message=message,
            details=details,
            user_id=user_id,
            job_id=job_id,
            source=source,
        )


class ExportService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = ExportRepository(session)
        self.leads = LeadRepository(session)

    async def create_export(self, data: ExportRequest, user_id: int) -> ExportJob:
        job = await self.repo.create(
            format=data.format,
            status="processing",
            filters=data.filters or {},
            created_by=user_id,
        )

        params = LeadFilterParams(
            page=1,
            page_size=min(app_settings.max_export_rows, 10000),
            **(data.filters or {}),
        )
        # Flatten known filter keys safely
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
        filter_kwargs = {k: v for k, v in (data.filters or {}).items() if k in allowed}
        params = LeadFilterParams(page=1, page_size=5000, **filter_kwargs)
        items, total = await self.leads.search(params)

        export_dir = Path(app_settings.export_dir)
        export_dir.mkdir(parents=True, exist_ok=True)
        filename = f"export_{job.id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.{data.format}"
        filepath = export_dir / filename

        columns = data.columns or [
            "id",
            "institution_name",
            "institution_type",
            "website",
            "primary_email",
            "primary_phone",
            "city",
            "state",
            "country",
            "status",
        ]

        if data.format == "json":
            rows = [
                {col: getattr(item, col, None) for col in columns}
                for item in items
            ]
            filepath.write_text(json.dumps(rows, default=str, indent=2), encoding="utf-8")
        else:
            # csv / xlsx (xlsx written as csv-compatible for foundation)
            with filepath.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=columns)
                writer.writeheader()
                for item in items:
                    writer.writerow({col: getattr(item, col, None) for col in columns})

        return await self.repo.update(
            job,
            status="completed",
            file_path=str(filepath),
            row_count=len(items),
            completed_at=datetime.now(timezone.utc),
        )
