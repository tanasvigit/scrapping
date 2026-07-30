"""Education Lead Discovery Platform — FastAPI application entrypoint."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.v1 import api_router
from config.settings import get_settings
from core.logging import get_logger, setup_logging
from database.redis import close_redis
from database.schema_utils import ensure_discovery_job_columns
from database.session import async_engine, init_db
from middleware.exception_handler import register_exception_handlers
from middleware.request_logging import RequestLoggingMiddleware

settings = get_settings()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    try:
        await init_db()
        await ensure_discovery_job_columns(async_engine)
        logger.info("Database tables ready")
    except Exception as exc:
        logger.error("Database init failed (is PostgreSQL running?): %s", exc)
    yield
    await close_redis()
    logger.info("Shutdown complete")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Enterprise lead generation platform for discovering and managing "
        "educational institution data across India."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)
register_exception_handlers(app)

app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "engine": "discovery-v1",
    }
