"""Education leads (institutions) model."""
import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Index, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base, TimestampMixin


class InstitutionType(str, enum.Enum):
    SCHOOL = "school"
    COLLEGE = "college"
    UNIVERSITY = "university"
    OTHER = "other"


class LeadStatus(str, enum.Enum):
    NEW = "new"
    ENRICHED = "enriched"
    VERIFIED = "verified"
    INVALID = "invalid"
    DUPLICATE = "duplicate"


class EducationLead(Base, TimestampMixin):
    __tablename__ = "education_leads"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    institution_name: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    institution_type: Mapped[str] = mapped_column(
        String(50), default=InstitutionType.OTHER.value, nullable=False, index=True
    )
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, index=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    postal_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, index=True)
    state: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, index=True)
    country: Mapped[str] = mapped_column(
        String(100), default="India", nullable=False, index=True
    )
    primary_phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    additional_phones: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    primary_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    additional_emails: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    google_maps_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True, index=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), default=LeadStatus.NEW.value, nullable=False, index=True
    )
    enrichment_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    discovery_job_id: Mapped[Optional[int]] = mapped_column(nullable=True, index=True)
    last_scraped_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        Index("ix_education_leads_state_city", "state", "city"),
        Index("ix_education_leads_type_state", "institution_type", "state"),
        Index("ix_education_leads_created_at", "created_at"),
    )
