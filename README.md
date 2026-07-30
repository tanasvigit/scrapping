# Education Lead Discovery Platform

Enterprise-grade platform for discovering, enriching, validating, and managing educational institution leads across India — built on a **category-agnostic discovery engine** so future verticals (hospitals, hotels, restaurants, etc.) can reuse the same infrastructure.

## Stack

| Layer | Technology |
|-------|------------|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, TanStack Router/Query/Table, Framer Motion |
| Backend | FastAPI, Python 3.12+, Pydantic, JWT |
| Discovery | Playwright (Google Maps), aiohttp + BeautifulSoup (website enrichment) |
| Database | PostgreSQL 16 + SQLAlchemy 2 (async) + Alembic |
| Queue / Cache | Redis |
| Docs | Swagger / OpenAPI at `/docs` |

## Architecture

```
DiscoveryEngine
    ├── BusinessAdapter (Education today; Hotel/Hospital tomorrow)
    ├── LocationEngine (India → State → District → City)
    ├── SearchQueryGenerator
    ├── GoogleMapsScraper (primary discovery)
    ├── WebsiteEnrichmentScraper (official site enrichment)
    ├── LeadDeduplicator + merge
    ├── CheckpointStore (Redis)
    └── RedisQueue → WorkerManager (N concurrent workers)
```

**Priority:** Google Maps → Official website → Contact / About / Admissions → public directories (adapter-ready).

## Project Structure

```
scrapping/
├── backend/
│   ├── engine/           # Generic discovery orchestrator
│   │   ├── adapters/     # EducationAdapter (+ registry for future)
│   │   ├── location/     # India location hierarchy
│   │   ├── search/       # Query generator
│   │   ├── queue/        # Redis job queue + control signals
│   │   ├── rate_limit/   # Adaptive throttling
│   │   ├── checkpoint/   # Resume-after-interruption
│   │   ├── dedupe/       # Multi-key dedupe + merge
│   │   └── discovery_engine.py
│   ├── scrapers/
│   │   ├── google_maps.py
│   │   ├── website_enricher.py
│   │   ├── extractors/   # Email / phone
│   │   ├── parsers/      # Contact/about/admission link discovery
│   │   └── validators/   # Normalize + primary field selection
│   ├── workers/runner.py # Concurrent worker process
│   ├── api/ services/ models/ ...
├── frontend/
└── docker-compose.yml    # postgres + redis + api + worker
```

## Quick Start

```bash
docker compose up -d --build
cd frontend && npm install && npm run dev
```

| Service | URL |
|---------|-----|
| App | http://localhost:5173 |
| API | http://localhost:8000/api/v1 |
| Swagger | http://localhost:8000/docs |

Demo login: `admin@educationleads.in` / `Admin@12345`

### Worker concurrency

Set `DEFAULT_CONCURRENCY` on the `worker` service (5 / 10 / 20 / 50 / 100). Each slot is an independent async worker loop consuming the Redis discovery queue.

## Discovery flow

1. **Create job** from Lead Discovery UI → API persists + enqueues to Redis  
2. **Worker** dequeues → generates location × keyword queries  
3. **Google Maps** (Playwright) discovers places (name, maps URL, website, phone, address, GPS, rating)  
4. **Website enrichment** crawls homepage / contact / about / admissions / sitemap (respects robots.txt)  
5. **Validate + select** primary email/phone; merge arrays  
6. **Dedupe** on maps URL / website / email / phone / name+city; merge never duplicates  
7. **Checkpoint** after each query — pause / resume / stop / crash recovery  

Polite behaviour: random + adaptive delays, retry with exponential backoff, CAPTCHA detection (skip + log, no bypass), robots.txt respect.

## Extending to a new category

1. Implement `BusinessAdapter` (types, search templates, classify, normalize)  
2. Register in `ADAPTER_REGISTRY`  
3. Pass `config.category` on job create  

No changes required to queue, workers, Maps scraper, or enrichment pipeline.

## Compliance

Scrapers collect **publicly available** data only, use polite rates, honour robots.txt when enabled, and **do not** bypass CAPTCHAs, logins, or access controls.
