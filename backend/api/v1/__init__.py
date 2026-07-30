"""API v1 router aggregation."""
from fastapi import APIRouter

from api.v1 import (
    analytics,
    auth,
    bulk,
    dashboard,
    discoveries,
    import_export,
    logs,
    ops,
    results,
    settings,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(discoveries.router)
api_router.include_router(results.router)
api_router.include_router(bulk.router)
api_router.include_router(dashboard.router)
api_router.include_router(analytics.router)
api_router.include_router(import_export.router)
api_router.include_router(settings.router)
api_router.include_router(logs.router)
api_router.include_router(ops.router)
