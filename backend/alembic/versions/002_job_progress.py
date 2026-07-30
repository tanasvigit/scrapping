"""Add discovery job progress / checkpoint columns."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "002_job_progress"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("discovery_jobs", sa.Column("total_saved", sa.Integer(), server_default="0", nullable=False))
    op.add_column("discovery_jobs", sa.Column("remaining", sa.Integer(), server_default="0", nullable=False))
    op.add_column("discovery_jobs", sa.Column("estimated_seconds", sa.Integer(), nullable=True))
    op.add_column("discovery_jobs", sa.Column("current_state", sa.String(length=150), nullable=True))
    op.add_column("discovery_jobs", sa.Column("current_district", sa.String(length=150), nullable=True))
    op.add_column("discovery_jobs", sa.Column("current_city", sa.String(length=150), nullable=True))
    op.add_column("discovery_jobs", sa.Column("current_query", sa.String(length=500), nullable=True))
    op.add_column("discovery_jobs", sa.Column("current_institution", sa.String(length=500), nullable=True))
    op.add_column("discovery_jobs", sa.Column("checkpoint", postgresql.JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("discovery_jobs", "checkpoint")
    op.drop_column("discovery_jobs", "current_institution")
    op.drop_column("discovery_jobs", "current_query")
    op.drop_column("discovery_jobs", "current_city")
    op.drop_column("discovery_jobs", "current_district")
    op.drop_column("discovery_jobs", "current_state")
    op.drop_column("discovery_jobs", "estimated_seconds")
    op.drop_column("discovery_jobs", "remaining")
    op.drop_column("discovery_jobs", "total_saved")
