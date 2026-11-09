"""protocol_templates.footer_font_size (default 11)

Revision ID: c0d1e2f3a4b5
Revises: b9c0d1e2f3a4
Create Date: 2026-11-09 10:10:00.000000

"""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
from core.config import get_database_schema

revision = "c0d1e2f3a4b5"
down_revision = "b9c0d1e2f3a4"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()


def upgrade() -> None:
    op.add_column(
        "protocol_templates",
        sa.Column(
            "footer_font_size",
            sa.Integer(),
            nullable=False,
            server_default="11",
            comment="Размер шрифта нижнего колонтитула (pt)",
        ),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_column("protocol_templates", "footer_font_size", schema=SCHEMA)
