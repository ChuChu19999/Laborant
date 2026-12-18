"""bff_sessions: last_seen_at и user_agent для idle/UA-bind

Revision ID: f3a4b5c6d7e8
Revises: e2f3a4b5c6d7
Create Date: 2026-12-10 17:20:00.000000

"""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
from core.config import get_database_schema

revision = "f3a4b5c6d7e8"
down_revision = "e2f3a4b5c6d7"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()


def upgrade() -> None:
    op.add_column(
        "bff_sessions",
        sa.Column(
            "last_seen_at",
            sa.Integer(),
            nullable=True,
            comment="Unix-время последней активности (idle-timeout)",
        ),
        schema=SCHEMA,
    )
    op.add_column(
        "bff_sessions",
        sa.Column(
            "user_agent",
            sa.String(length=512),
            nullable=True,
            comment="User-Agent при установке сессии (лёгкая привязка)",
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_bff_sessions_last_seen_at",
        "bff_sessions",
        ["last_seen_at"],
        unique=False,
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_index("ix_bff_sessions_last_seen_at", table_name="bff_sessions", schema=SCHEMA)
    op.drop_column("bff_sessions", "user_agent", schema=SCHEMA)
    op.drop_column("bff_sessions", "last_seen_at", schema=SCHEMA)
