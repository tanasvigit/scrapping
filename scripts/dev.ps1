# Development helpers (PowerShell)
# Usage from repo root:
#   .\scripts\dev.ps1 up
#   .\scripts\dev.ps1 down
#   .\scripts\dev.ps1 logs
#   .\scripts\dev.ps1 seed
#   .\scripts\dev.ps1 frontend

param(
  [Parameter(Position = 0)]
  [ValidateSet("up", "down", "restart", "logs", "ps", "seed", "frontend", "test", "help")]
  [string]$Command = "help"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Show-Help {
  @"
Education Lead Discovery — development scripts

  .\scripts\dev.ps1 up         Start Postgres, Redis, API, worker, scheduler
  .\scripts\dev.ps1 down       Stop all compose services
  .\scripts\dev.ps1 restart    Restart API + worker + scheduler
  .\scripts\dev.ps1 logs       Tail API / worker / scheduler logs
  .\scripts\dev.ps1 ps         Show compose status
  .\scripts\dev.ps1 seed       Re-run database seed
  .\scripts\dev.ps1 frontend   Install deps (if needed) and start Vite
  .\scripts\dev.ps1 test       Run backend pytest inside API container

Frontend: http://localhost:5173
API/Swagger: http://localhost:8000/docs
"@
}

switch ($Command) {
  "up" {
    docker compose up -d --build
    Write-Host "Stack is up. Run: .\scripts\dev.ps1 frontend"
  }
  "down" { docker compose down }
  "restart" {
    docker compose restart api worker scheduler
  }
  "logs" { docker compose logs -f api worker scheduler }
  "ps" { docker compose ps }
  "seed" { docker compose exec api python seed.py }
  "frontend" {
    Set-Location (Join-Path $Root "frontend")
    if (-not (Test-Path "node_modules")) {
      npm install
    }
    npm run dev
  }
  "test" { docker compose exec api pytest -q }
  default { Show-Help }
}
