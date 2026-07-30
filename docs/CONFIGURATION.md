# Configuration Guide

Environment variables (API / worker / scheduler):

| Variable | Default | Purpose |
|----------|---------|---------|
| `DATABASE_URL` | asyncpg URL | Primary DB |
| `DATABASE_URL_SYNC` | psycopg2 URL | Alembic / pg_dump |
| `REDIS_URL` | `redis://localhost:6379/0` | Queue + cache + checkpoints |
| `JWT_SECRET_KEY` | (required in prod) | Token signing |
| `DEFAULT_CONCURRENCY` | `5`–`10` | Worker loop count |
| `SCRAPE_RATE_LIMIT_PER_MINUTE` | `20`–`30` | Polite Maps/site rate |
| `SCRAPE_RESPECT_ROBOTS` | `true` | Honour robots.txt |
| `ENRICHMENT_ENABLED` | `true` | Website enrichment |
| `AUTO_CRAWL_INDIA` | `true` | Expand geo when unscoped |
| `PLAYWRIGHT_HEADLESS` | `true` | Headless Chromium |
| `MAX_EXPORT_ROWS` | `100000` | Export ceiling |

In-app **Settings** (persisted in `app_settings`):

- Database pool / timeout
- Worker retries
- Scraping delays & concurrency defaults
- Export / import defaults
- Logging level
- Redis cache TTL
- API keys placeholders

Never commit production secrets; use `.env` or your cloud secret store.
