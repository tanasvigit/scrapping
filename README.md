# Education Lead Discovery Platform

Enterprise SaaS for discovering, validating, and exporting 100,000+ educational institutions across India.

## Repository layout

```
scrapping/
├── backend/                 # FastAPI API, engine, scrapers, workers
├── frontend/                # React + Vite SPA
├── docs/                    # Guides
├── deploy/                  # Production compose, nginx, env example
│   ├── docker-compose.prod.yml
│   ├── nginx/
│   └── .env.example
├── scripts/                 # Dev helpers (PowerShell + bash)
├── docker-compose.yml       # Local development stack
├── .gitignore
└── README.md
```

## Documentation

- [Installation](docs/INSTALLATION.md)
- [Configuration](docs/CONFIGURATION.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Developer Guide](docs/DEVELOPER.md)
- [Database Schema](docs/DATABASE.md)
- API Swagger: http://localhost:8000/docs

## Development

```bash
# Start infrastructure + API + workers
docker compose up -d --build

# Or via helper scripts
.\scripts\dev.ps1 up          # Windows
./scripts/dev.sh up           # macOS / Linux / Git Bash

# Frontend (separate terminal)
cd frontend
npm install
npm run dev

# Or
.\scripts\dev.ps1 frontend
```

| Service | URL |
|---------|-----|
| App | http://localhost:5173 |
| API | http://localhost:8000/api/v1 |
| Swagger | http://localhost:8000/docs |

Login: `admin@educationleads.in` / `Admin@12345`

## Production

```bash
cp deploy/.env.example .env   # set JWT_SECRET_KEY + DB password
docker compose -f deploy/docker-compose.prod.yml --env-file .env up -d --build
```

## Docker Hub (run on another system)

```powershell
# 1) Login once
docker login

# 2) Build and push your app images
.\scripts\push-images.ps1 <dockerhub-username> <tag>
# example: .\scripts\push-images.ps1 tarun123 v1
```

On the target machine:

```bash
cp deploy/.env.example .env
# set JWT_SECRET_KEY, POSTGRES_PASSWORD, DOCKERHUB_USERNAME, IMAGE_TAG
docker compose -f deploy/docker-compose.hub.yml --env-file .env up -d
```

## Modules

Dashboard · Lead Discovery · Scraping Jobs · Results · Export/Import · Analytics · Monitoring · Settings · Logs · Notifications
