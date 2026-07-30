"""Ensure schema evolves safely for local/dev Docker without full alembic runs."""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine


async def ensure_discovery_job_columns(engine: AsyncEngine) -> None:
    statements = [
        "ALTER TABLE discovery_jobs ADD COLUMN IF NOT EXISTS total_saved INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE discovery_jobs ADD COLUMN IF NOT EXISTS remaining INTEGER NOT NULL DEFAULT 0",
        "ALTER TABLE discovery_jobs ADD COLUMN IF NOT EXISTS estimated_seconds INTEGER",
        "ALTER TABLE discovery_jobs ADD COLUMN IF NOT EXISTS current_state VARCHAR(150)",
        "ALTER TABLE discovery_jobs ADD COLUMN IF NOT EXISTS current_district VARCHAR(150)",
        "ALTER TABLE discovery_jobs ADD COLUMN IF NOT EXISTS current_city VARCHAR(150)",
        "ALTER TABLE discovery_jobs ADD COLUMN IF NOT EXISTS current_query VARCHAR(500)",
        "ALTER TABLE discovery_jobs ADD COLUMN IF NOT EXISTS current_institution VARCHAR(500)",
        "ALTER TABLE discovery_jobs ADD COLUMN IF NOT EXISTS checkpoint JSONB",
        # Add manager role to existing enum (Postgres)
        """
        DO $$ BEGIN
            ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'manager';
        EXCEPTION WHEN duplicate_object THEN null;
        END $$;
        """,
    ]
    async with engine.begin() as conn:
        for stmt in statements:
            await conn.execute(text(stmt))
