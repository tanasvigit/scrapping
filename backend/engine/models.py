"""Shared typed models for the discovery engine (category-agnostic)."""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class GeoLocation(BaseModel):
    country: str = "India"
    state: Optional[str] = None
    district: Optional[str] = None
    city: Optional[str] = None
    town: Optional[str] = None
    village: Optional[str] = None

    @property
    def label(self) -> str:
        parts = [
            self.village,
            self.town,
            self.city,
            self.district,
            self.state,
            self.country,
        ]
        return ", ".join(p for p in parts if p)


class SearchQuery(BaseModel):
    query: str
    category: str
    business_type: str
    location: GeoLocation
    priority: int = 100


class DiscoveredPlace(BaseModel):
    """Raw place discovered from Google Maps (or similar)."""

    name: str
    google_maps_url: Optional[str] = None
    website: Optional[str] = None
    phones: list[str] = Field(default_factory=list)
    address: Optional[str] = None
    postal_code: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: str = "India"
    business_category: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    google_rating: Optional[float] = None
    review_count: Optional[int] = None
    source: str = "google_maps"
    source_url: Optional[str] = None
    raw: dict[str, Any] = Field(default_factory=dict)


class EnrichmentResult(BaseModel):
    emails: list[str] = Field(default_factory=list)
    phones: list[str] = Field(default_factory=list)
    addresses: list[str] = Field(default_factory=list)
    pages_visited: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class NormalizedLead(BaseModel):
    """Category-agnostic normalized lead ready for persistence."""

    institution_name: str
    institution_type: str = "other"
    website: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: str = "India"
    primary_phone: Optional[str] = None
    additional_phones: list[str] = Field(default_factory=list)
    primary_email: Optional[str] = None
    additional_emails: list[str] = Field(default_factory=list)
    google_maps_url: Optional[str] = None
    source_url: Optional[str] = None
    business_category: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    google_rating: Optional[float] = None
    review_count: Optional[int] = None
    status: str = "new"
    enrichment_data: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.5
    discovery_job_id: Optional[int] = None


class JobCheckpoint(BaseModel):
    job_id: int
    query_index: int = 0
    total_queries: int = 0
    current_state: Optional[str] = None
    current_district: Optional[str] = None
    current_city: Optional[str] = None
    current_page: int = 0
    current_query: Optional[str] = None
    current_institution: Optional[str] = None
    discovered: int = 0
    saved: int = 0
    enriched: int = 0
    failed: int = 0
    remaining: int = 0
    estimated_seconds: Optional[int] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_query_keys: list[str] = Field(default_factory=list)


class JobControlCommand(str):
    PAUSE = "pause"
    RESUME = "resume"
    STOP = "stop"
