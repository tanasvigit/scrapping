"""Search query generation for discovery crawls."""
from engine.adapters import BusinessAdapter, get_adapter
from engine.location.india import LocationEngine
from engine.models import GeoLocation, SearchQuery


class SearchQueryGenerator:
    def __init__(
        self,
        adapter: BusinessAdapter | None = None,
        location_engine: LocationEngine | None = None,
    ) -> None:
        self.adapter = adapter or get_adapter("education")
        self.locations = location_engine or LocationEngine()

    def generate(
        self,
        *,
        institution_type: str = "all",
        state: str | None = None,
        district: str | None = None,
        city: str | None = None,
        keywords: str | None = None,
        auto_crawl: bool = True,
        max_queries: int | None = None,
    ) -> list[SearchQuery]:
        locs = self.locations.resolve_locations(
            state=state,
            district=district,
            city=city,
            auto_crawl=auto_crawl,
        )
        # Prefer keyword-driven searches when user provides explicit keywords
        keyword_override = keywords.strip() if keywords and keywords.strip() else None
        # When keywords are generic type words, still expand with templates
        if keyword_override and keyword_override.lower() in {
            "schools",
            "colleges",
            "universities",
            "school",
            "college",
            "university",
        }:
            keyword_override = None

        queries = self.adapter.generate_queries(
            locs,
            type_filter=institution_type,
            keyword_override=keyword_override,
        )

        # Deduplicate identical query strings while preserving order
        seen: set[str] = set()
        unique: list[SearchQuery] = []
        for q in queries:
            key = q.query.lower()
            if key in seen:
                continue
            seen.add(key)
            unique.append(q)

        if max_queries is not None:
            unique = unique[:max_queries]
        return unique

    def query_key(self, query: SearchQuery) -> str:
        return f"{query.query}|{query.location.label}".lower()
