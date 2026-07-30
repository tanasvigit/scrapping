# Developer Guide

## Architecture

```
Adapter (Education) → QueryGenerator + LocationEngine
        ↓
DiscoveryEngine → GoogleMapsScraper → WebsiteEnricher
        ↓
Dedupe/Merge → PostgreSQL
        ↑
Redis Queue ← API ← React SPA
        ↓
Workers + Scheduler
```

New business categories: implement `BusinessAdapter`, register in `ADAPTER_REGISTRY`. Core engine unchanged.

## Backend layout

- `api/v1` — HTTP
- `services` — use-cases
- `repositories` — SQL
- `engine` — discovery orchestration
- `scrapers` — Maps + enrichment
- `workers` — queue consumers + cron

## Frontend layout

- `pages` — route screens
- `components` — UI primitives
- `services` — API clients
- `store` — auth/theme

## Local development helpers

```bash
./scripts/dev.sh up          # docker compose up
./scripts/dev.sh frontend    # vite
./scripts/dev.sh test        # pytest in API container
```

Windows: `.\scripts\dev.ps1 <command>`

## Tests

```bash
docker compose exec api pytest -q
# or
./scripts/dev.sh test
```

## Roles

| Role | Capabilities |
|------|----------------|
| Admin | All + users + audit |
| Manager | Monitoring, schedules, backups |
| Operator | Discovery, bulk, export/import, revalidate |
| Viewer | Read-only |

## Extensibility checklist

1. Add adapter  
2. Optional validation rules  
3. Optional search templates  
4. Ship — no queue/worker/UI rewrite required  
