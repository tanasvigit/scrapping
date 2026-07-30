# Deployment Guide

## Targets

Works on Ubuntu, DigitalOcean, AWS EC2/ECS, Azure VM, GCP Compute, Render, Railway, Coolify — anywhere Docker Compose runs.

## Production compose

```bash
cp deploy/.env.example .env
# set JWT_SECRET_KEY and POSTGRES_PASSWORD
docker compose -f deploy/docker-compose.prod.yml --env-file .env up -d --build
```

Services: `postgres`, `redis`, `api`, `worker`, `scheduler`, `web` (nginx + SPA).

Nginx config lives in `deploy/nginx/nginx.conf` (copied into the frontend image as `frontend/nginx.conf`).

## Health

- `GET /health` — API liveness
- Compose healthchecks on postgres, redis, api, web

## Scaling

- Increase `DEFAULT_CONCURRENCY` on `worker`
- Run multiple `worker` replicas (shared Redis queue)
- Raise Postgres `max_connections` / pool settings in Settings
- Put object storage in front of `exports/` / `backups/` for multi-node

## SSL

Terminate TLS at your load balancer / Coolify / Nginx ingress; keep container HTTP internal.

## Backups

- UI: Monitoring → Run Backup  
- API: `POST /api/v1/backups`  
- Schedule: create a `backup` cron job  

Prefer managed DB snapshots in cloud in addition to `pg_dump`.
