"""Dashboard, settings, logs, and export schemas."""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class DashboardStats(BaseModel):
    total_institutions: int = 0
    total_emails: int = 0
    total_phone_numbers: int = 0
    total_states_covered: int = 0
    active_scraping_jobs: int = 0
    completed_jobs: int = 0
    failed_jobs: int = 0
    todays_discoveries: int = 0
    weekly_discoveries: int = 0
    monthly_discoveries: int = 0
    system_health: str = "healthy"
    redis_status: str = "unknown"
    database_status: str = "unknown"


class ActivityItem(BaseModel):
    id: int
    type: str
    message: str
    timestamp: datetime
    meta: Optional[dict[str, Any]] = None


class RecentJobItem(BaseModel):
    id: int
    name: str
    status: str
    progress: int
    total_found: int
    created_at: datetime


class DashboardResponse(BaseModel):
    stats: DashboardStats
    latest_activity: list[ActivityItem]
    recent_jobs: list[RecentJobItem]


class SettingItem(BaseModel):
    category: str
    key: str
    value: Any
    description: Optional[str] = None


class SettingsResponse(BaseModel):
    database: dict[str, Any] = Field(default_factory=dict)
    worker: dict[str, Any] = Field(default_factory=dict)
    scraping: dict[str, Any] = Field(default_factory=dict)
    export: dict[str, Any] = Field(default_factory=dict)
    import_: dict[str, Any] = Field(default_factory=dict, alias="import")
    logging: dict[str, Any] = Field(default_factory=dict)
    redis: dict[str, Any] = Field(default_factory=dict)
    api_keys: dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(populate_by_name=True)


class SettingsUpdate(BaseModel):
    database: Optional[dict[str, Any]] = None
    worker: Optional[dict[str, Any]] = None
    scraping: Optional[dict[str, Any]] = None
    export: Optional[dict[str, Any]] = None
    import_: Optional[dict[str, Any]] = Field(default=None, alias="import")
    logging: Optional[dict[str, Any]] = None
    redis: Optional[dict[str, Any]] = None
    api_keys: Optional[dict[str, Any]] = None

    model_config = ConfigDict(populate_by_name=True)


class LogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    level: str
    category: str
    message: str
    details: Optional[dict[str, Any]] = None
    user_id: Optional[int] = None
    job_id: Optional[int] = None
    source: Optional[str] = None
    created_at: datetime


class LogListResponse(BaseModel):
    items: list[LogResponse]
    total: int
    page: int
    page_size: int


class ExportRequest(BaseModel):
    format: str = Field(default="csv", pattern="^(csv|json|xlsx)$")
    filters: Optional[dict[str, Any]] = None
    columns: Optional[list[str]] = None


class ExportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    format: str
    status: str
    filters: Optional[dict[str, Any]] = None
    file_path: Optional[str] = None
    row_count: int
    created_by: Optional[int] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class MessageResponse(BaseModel):
    message: str
    detail: Optional[Any] = None
