"""report_templates: тип отчёта «Результаты НКС» → «Результаты НГКС»

Revision ID: b5c6d7e8f9a0
Revises: a4b5c6d7e8f9
Create Date: 2026-12-24 16:55:00.000000

"""
from __future__ import annotations
from alembic import op
from core.config import get_database_schema

revision = "b5c6d7e8f9a0"
down_revision = "a4b5c6d7e8f9"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()

_CONSTRAINT = "ck_report_templates_report_type"
_TABLE = "report_templates"
_NEW_CHECK = (
    "report_type IN ("
    "'Количество проб', "
    "'Физико-химическая характеристика', "
    "'Результаты КГС', "
    "'Результаты НГКС'"
    ")"
)
_OLD_CHECK = (
    "report_type IN ("
    "'Количество проб', "
    "'Физико-химическая характеристика', "
    "'Результаты КГС', "
    "'Результаты НКС'"
    ")"
)


def upgrade() -> None:
    op.drop_constraint(_CONSTRAINT, _TABLE, schema=SCHEMA, type_="check")
    op.execute(
        f"UPDATE {SCHEMA}.{_TABLE} "
        "SET report_type = 'Результаты НГКС' "
        "WHERE report_type = 'Результаты НКС'"
    )
    op.create_check_constraint(_CONSTRAINT, _TABLE, _NEW_CHECK, schema=SCHEMA)


def downgrade() -> None:
    op.drop_constraint(_CONSTRAINT, _TABLE, schema=SCHEMA, type_="check")
    op.execute(
        f"UPDATE {SCHEMA}.{_TABLE} "
        "SET report_type = 'Результаты НКС' "
        "WHERE report_type = 'Результаты НГКС'"
    )
    op.create_check_constraint(_CONSTRAINT, _TABLE, _OLD_CHECK, schema=SCHEMA)
