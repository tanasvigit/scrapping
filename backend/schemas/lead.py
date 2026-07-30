"""Education lead / results schemas."""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class LeadBase(BaseModel):
    institution_name: str = Field(..., min_length=1, max_length=500)
    institution_type: str = "other"
    website: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: str = "India"
    primary_phone: Optional[str] = None
    additional_phones: Optional[list[str]] = None
    primary_email: Optional[str] = None
    additional_emails: Optional[list[str]] = None
    google_maps_url: Optional[str] = None
    source_url: Optional[str] = None
    status: str = "new"


class LeadCreate(LeadBase):
    discovery_job_id: Optional[int] = None
    enrichment_data: Optional[dict[str, Any]] = None


class LeadUpdate(BaseModel):
    institution_name: Optional[str] = Field(None, min_length=1, max_length=500)
    institution_type: Optional[str] = None
    website: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    primary_phone: Optional[str] = None
    additional_phones: Optional[list[str]] = None
    primary_email: Optional[str] = None
    additional_emails: Optional[list[str]] = None
    google_maps_url: Optional[str] = None
    source_url: Optional[str] = None
    status: Optional[str] = None
    enrichment_data: Optional[dict[str, Any]] = None


class LeadResponse(LeadBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    enrichment_data: Optional[dict[str, Any]] = None
    discovery_job_id: Optional[int] = None
    last_scraped_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class LeadListResponse(BaseModel):
    items: list[LeadResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class LeadFilterParams(BaseModel):
    search: Optional[str] = None
    institution_type: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    status: Optional[str] = None
    has_email: Optional[bool] = None
    has_phone: Optional[bool] = None
    has_website: Optional[bool] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(25, ge=1, le=200)
    sort_by: str = "created_at"
    sort_order: str = "desc"
