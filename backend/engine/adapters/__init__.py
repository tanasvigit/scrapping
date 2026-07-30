"""Business category adapters — education is the first implementation."""
from abc import ABC, abstractmethod
from typing import Iterable

from engine.models import DiscoveredPlace, GeoLocation, NormalizedLead, SearchQuery


class BusinessAdapter(ABC):
    """Pluggable adapter so restaurants/hotels/etc. can reuse the same engine."""

    category: str
    display_name: str

    @abstractmethod
    def business_types(self) -> list[str]:
        """Canonical type keys, e.g. school, college."""

    @abstractmethod
    def search_templates(self) -> list[str]:
        """Query templates with {type} and {location} placeholders."""

    @abstractmethod
    def classify(self, place: DiscoveredPlace) -> str:
        """Map a discovered place to a business type key."""

    @abstractmethod
    def normalize(self, place: DiscoveredPlace, job_id: int | None = None) -> NormalizedLead:
        """Convert raw place into a normalized lead."""

    def generate_queries(
        self,
        locations: Iterable[GeoLocation],
        *,
        type_filter: str | None = None,
        keyword_override: str | None = None,
    ) -> list[SearchQuery]:
        types = self.business_types()
        if type_filter and type_filter != "all":
            types = [t for t in types if t == type_filter] or types

        queries: list[SearchQuery] = []
        for loc in locations:
            location_label = loc.city or loc.town or loc.district or loc.state or loc.country
            if keyword_override:
                queries.append(
                    SearchQuery(
                        query=f"{keyword_override} in {location_label}",
                        category=self.category,
                        business_type=type_filter or "all",
                        location=loc,
                    )
                )
                continue
            for biz_type in types:
                for template in self.search_templates():
                    type_label = biz_type.replace("_", " ").title()
                    q = template.format(type=type_label, location=location_label)
                    queries.append(
                        SearchQuery(
                            query=q,
                            category=self.category,
                            business_type=biz_type,
                            location=loc,
                        )
                    )
        return queries


class EducationAdapter(BusinessAdapter):
    category = "education"
    display_name = "Education Institutions"

    def business_types(self) -> list[str]:
        return ["school", "college", "university"]

    def search_templates(self) -> list[str]:
        return [
            "{type}s in {location}",
            "Government {type}s in {location}",
            "Private {type}s in {location}",
            "CBSE Schools in {location}",
            "Engineering Colleges in {location}",
            "Medical Colleges in {location}",
            "International Schools in {location}",
            "Universities in {location}",
        ]

    def classify(self, place: DiscoveredPlace) -> str:
        blob = " ".join(
            filter(
                None,
                [
                    place.name,
                    place.business_category,
                    place.raw.get("category") if place.raw else None,
                ],
            )
        ).lower()
        if any(k in blob for k in ("university", "iit", "nit", "iiit", "deemed")):
            return "university"
        if any(k in blob for k in ("college", "institute of technology", "polytechnic")):
            return "college"
        if any(k in blob for k in ("school", "vidyalaya", "academy", "high school")):
            return "school"
        return "other"

    def normalize(self, place: DiscoveredPlace, job_id: int | None = None) -> NormalizedLead:
        phones = list(dict.fromkeys(place.phones))
        return NormalizedLead(
            institution_name=place.name.strip(),
            institution_type=self.classify(place),
            website=place.website,
            address=place.address,
            postal_code=place.postal_code,
            city=place.city,
            state=place.state,
            country=place.country or "India",
            primary_phone=phones[0] if phones else None,
            additional_phones=phones[1:],
            google_maps_url=place.google_maps_url,
            source_url=place.source_url or place.google_maps_url,
            business_category=place.business_category,
            latitude=place.latitude,
            longitude=place.longitude,
            google_rating=place.google_rating,
            review_count=place.review_count,
            status="new",
            enrichment_data={"source": place.source, "raw": place.raw},
            confidence=0.7 if place.google_maps_url else 0.4,
            discovery_job_id=job_id,
        )


ADAPTER_REGISTRY: dict[str, BusinessAdapter] = {
    "education": EducationAdapter(),
}


def get_adapter(category: str = "education") -> BusinessAdapter:
    if category not in ADAPTER_REGISTRY:
        raise KeyError(f"Unknown business adapter: {category}")
    return ADAPTER_REGISTRY[category]
