"""research_methods: тип округления error_significant

Revision ID: e2f3a4b5c6d7
Revises: d1e2f3a4b5c6
Create Date: 2026-12-04 10:00:00.000000

"""
from __future__ import annotations
from alembic import op
from core.config import get_database_schema

revision = "e2f3a4b5c6d7"
down_revision = "d1e2f3a4b5c6"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()


def upgrade() -> None:
    op.drop_constraint(
        "ck_research_methods_rounding_type",
        "research_methods",
        schema=SCHEMA,
        type_="check",
    )
    op.create_check_constraint(
        "ck_research_methods_rounding_type",
        "research_methods",
        "rounding_type IN ('decimal', 'significant', 'error_significant')",
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_research_methods_rounding_type",
        "research_methods",
        schema=SCHEMA,
        type_="check",
    )
    op.create_check_constraint(
        "ck_research_methods_rounding_type",
        "research_methods",
        "rounding_type IN ('decimal', 'significant')",
        schema=SCHEMA,
    )
