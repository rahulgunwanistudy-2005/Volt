"""Isolated founder sessions and durable jobs."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001"
down_revision = None


def upgrade():
    op.create_table(
        "workspaces",
        sa.Column("token", sa.String(64), primary_key=True),
        sa.Column("state", JSONB, nullable=False),
        sa.Column("expires", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_workspaces_expires", "workspaces", ["expires"])
    op.create_table(
        "jobs",
        sa.Column("key", sa.String(120), primary_key=True),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_jobs_schedule", "jobs", ["status", "available_at"])


def downgrade():
    op.drop_table("jobs")
    op.drop_table("workspaces")
