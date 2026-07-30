"""API and service smoke tests (run inside API container or with deps up)."""
import pytest
from httpx import ASGITransport, AsyncClient

from main import app


@pytest.mark.asyncio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert "engine" in body


@pytest.mark.asyncio
async def test_openapi_available():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/openapi.json")
        assert res.status_code == 200
        paths = res.json()["paths"]
        assert "/api/v1/analytics/overview" in paths
        assert "/api/v1/import" in paths
        assert "/api/v1/monitoring" in paths
        assert "/api/v1/schedules" in paths


def test_education_adapter_classify():
    from engine.adapters import EducationAdapter
    from engine.models import DiscoveredPlace

    adapter = EducationAdapter()
    place = DiscoveredPlace(name="IIT Bombay", business_category="University")
    assert adapter.classify(place) == "university"
    school = DiscoveredPlace(name="Delhi Public School", business_category="School")
    assert adapter.classify(school) == "school"


def test_phone_normalize():
    from scrapers.extractors.phone_extractor import normalize_phone

    assert normalize_phone("9876543210") == "+919876543210"
    assert normalize_phone("invalid") is None


def test_email_primary_selection():
    from scrapers.validators.fields import select_primary_email

    primary, extra = select_primary_email(
        ["info@school.edu.in", "someone@gmail.com"],
        "https://www.school.edu.in",
    )
    assert primary == "info@school.edu.in"
    assert "someone@gmail.com" in extra


def test_query_generator_scoped():
    from engine.search.query_generator import SearchQueryGenerator

    queries = SearchQueryGenerator().generate(
        institution_type="school",
        state="Delhi",
        city="New Delhi",
        keywords="CBSE Schools",
        auto_crawl=False,
        max_queries=5,
    )
    assert queries
    assert any("New Delhi" in q.query for q in queries)
