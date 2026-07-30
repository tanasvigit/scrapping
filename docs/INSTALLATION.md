# Installation Guide

## Prerequisites

- Docker + Docker Compose
- Node.js 20+ (for local frontend)
- Optional: Python 3.12+ for local API work outside Docker

## Repository layout

```
backend/     API + discovery engine + workers
frontend/    React SPA
docs/        Documentation
deploy/      Production Docker / nginx / env example
scripts/     Local development helpers
```

## Development (recommended)

From the **repository root**:

```bash
docker compose up -d --build
cd frontend
npm install
npm run dev
```

Windows helper:

```powershell
.\scripts\dev.ps1 up
.\scripts\dev.ps1 frontend
```

| Service | URL |
|---------|-----|
| UI | http://localhost:5173 |
| API | http://localhost:8000/api/v1 |
| Swagger | http://localhost:8000/docs |

## Production

```bash
cp deploy/.env.example .env
# edit .env — set JWT_SECRET_KEY and POSTGRES_PASSWORD
docker compose -f deploy/docker-compose.prod.yml --env-file .env up -d --build
```

App: http://localhost

## Demo accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@educationleads.in | Admin@12345 |
| Manager | manager@educationleads.in | Manager@123 |
| Operator | operator@educationleads.in | Operator@123 |
| Viewer | viewer@educationleads.in | Viewer@123 |
