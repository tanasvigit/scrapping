"""Application configuration via environment variables."""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Education Lead Discovery Platform"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = True
    api_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Database
    database_url: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/education_leads"
    )
    database_url_sync: str = (
        "postgresql://postgres:postgres@localhost:5432/education_leads"
    )
    db_pool_size: int = 20
    db_max_overflow: int = 40
    db_echo: bool = False

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 300
    discovery_queue_key: str = "queue:discovery"
    enrichment_queue_key: str = "queue:enrichment"
    job_control_prefix: str = "job:control:"
    checkpoint_prefix: str = "job:checkpoint:"

    # JWT
    jwt_secret_key: str = "change-me-in-production-use-a-long-random-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    # Scraping engine
    default_concurrency: int = 10
    default_max_results: int = 100
    scrape_timeout_seconds: int = 30
    scrape_rate_limit_per_minute: int = 30
    scrape_min_delay_ms: int = 800
    scrape_max_delay_ms: int = 2500
    scrape_retry_limit: int = 3
    scrape_retry_backoff_base: float = 2.0
    scrape_batch_size: int = 25
    scrape_respect_robots: bool = True
    scrape_user_agent: str = (
        "EducationLeadDiscoveryBot/1.0 (+https://localhost; research; polite)"
    )
    playwright_headless: bool = True
    google_maps_max_scrolls: int = 12
    enrichment_enabled: bool = True
    worker_poll_interval_seconds: float = 2.0
    worker_id: str = "worker-1"
    auto_crawl_india: bool = True

    # Export
    export_dir: str = "exports"
    max_export_rows: int = 100000

    # Logging
    log_level: str = "INFO"
    log_dir: str = "logs"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
