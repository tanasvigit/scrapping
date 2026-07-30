#!/usr/bin/env bash
# Development helpers (bash/macOS/Linux/Git Bash)
# Usage from repo root:
#   ./scripts/dev.sh up
#   ./scripts/dev.sh frontend

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

cmd="${1:-help}"

case "$cmd" in
  up)
    docker compose up -d --build
    echo "Stack is up. Run: ./scripts/dev.sh frontend"
    ;;
  down)
    docker compose down
    ;;
  restart)
    docker compose restart api worker scheduler
    ;;
  logs)
    docker compose logs -f api worker scheduler
    ;;
  ps)
    docker compose ps
    ;;
  seed)
    docker compose exec api python seed.py
    ;;
  frontend)
    cd "$ROOT/frontend"
    if [ ! -d node_modules ]; then
      npm install
    fi
    npm run dev
    ;;
  test)
    docker compose exec api pytest -q
    ;;
  *)
    cat <<'EOF'
Education Lead Discovery — development scripts

  ./scripts/dev.sh up         Start Postgres, Redis, API, worker, scheduler
  ./scripts/dev.sh down       Stop all compose services
  ./scripts/dev.sh restart    Restart API + worker + scheduler
  ./scripts/dev.sh logs       Tail API / worker / scheduler logs
  ./scripts/dev.sh ps         Show compose status
  ./scripts/dev.sh seed       Re-run database seed
  ./scripts/dev.sh frontend   Install deps (if needed) and start Vite
  ./scripts/dev.sh test       Run backend pytest inside API container

Frontend: http://localhost:5173
API/Swagger: http://localhost:8000/docs
EOF
    ;;
esac
