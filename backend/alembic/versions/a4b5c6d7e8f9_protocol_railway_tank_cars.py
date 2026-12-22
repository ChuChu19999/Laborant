"""protocols.railway_tank_cars

Revision ID: a4b5c6d7e8f9
Revises: f3a4b5c6d7e8
Create Date: 2026-12-22 10:50:00.000000

"""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
from core.config import get_database_schema

revision = "a4b5c6d7e8f9"
down_revision = "f3a4b5c6d7e8"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()


def upgrade() -> None:
    op.add_column(
        "protocols",
        sa.Column(
            "railway_tank_cars",
            sa.Text(),
            nullable=True,
            comment="Номера Ж/Д цистерн через запятую",
        ),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_column("protocols", "railway_tank_cars", schema=SCHEMA)
