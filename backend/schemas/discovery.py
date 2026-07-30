"""Discovery job schemas."""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class DiscoveryCreate(BaseModel):
    name: Optional[str] = None
    institution_type: str = Field(default="all", pattern="^(school|college|university|all)$")
    country: str = "India"
    state: Optional[str] = None
    district: Optional[str] = None
    city: Optional[str] = None
    keywords: str = Field(..., min_length=1, max_length=500)
    max_results: int = Field(default=100, ge=1, le=100000)
    concurrency: int = Field(default=10, ge=1, le=100)
    config: Optional[dict[str, Any]] = None


class DiscoveryUpdate(BaseModel):
    status: Optional[str] = None
    progress: Optional[int] = None
    total_found: Optional[int] = None
    total_enriched: Optional[int] = None
    total_failed: Optional[int] = None
    error_message: Optional[str] = None


class DiscoveryActionRequest(BaseModel):
    action: str = Field(..., pattern="^(pause|resume|stop)$")


class DiscoveryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    institution_type: str
    country: str
    state: Optional[str] = None
    district: Optional[str] = None
    city: Optional[str] = None
    keywords: str
    max_results: int
    concurrency: int
    status: str
    progress: int
    total_found: int
    total_enriched: int
    total_failed: int
    total_saved: int = 0
    remaining: int = 0
    estimated_seconds: Optional[int] = None
    current_state: Optional[str] = None
    current_district: Optional[str] = None
    current_city: Optional[str] = None
    current_query: Optional[str] = None
    current_institution: Optional[str] = None
    checkpoint: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    config: Optional[dict[str, Any]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class DiscoveryListResponse(BaseModel):
    items: list[DiscoveryResponse]
    total: int
    page: int
    page_size: int
