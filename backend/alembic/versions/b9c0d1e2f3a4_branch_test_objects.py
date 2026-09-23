"""branch_test_objects association; seed links for existing branches

Revision ID: b9c0d1e2f3a4
Revises: a8b9c0d1e2f3
Create Date: 2026-09-22 09:40:00.000000

"""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
from core.config import get_database_schema

revision = "b9c0d1e2f3a4"
down_revision = "a8b9c0d1e2f3"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()


def upgrade() -> None:
    op.create_table(
        "branch_test_objects",
        sa.Column("branch_id", sa.Integer(), nullable=False),
        sa.Column("test_object_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["branch_id"],
            [f"{SCHEMA}.branches.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["test_object_id"],
            [f"{SCHEMA}.test_objects.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("branch_id", "test_object_id"),
        schema=SCHEMA,
    )

    conn = op.get_bind()
    conn.execute(
        sa.text(
            f"""
            INSERT INTO {SCHEMA}.branch_test_objects (branch_id, test_object_id)
            SELECT b.id, t.id
            FROM {SCHEMA}.branches AS b
            CROSS JOIN {SCHEMA}.test_objects AS t
            WHERE b.deleted_at IS NULL
              AND t.deleted_at IS NULL
              AND (
                (
                  COALESCE(jsonb_array_length(CAST(t.visibility_scope AS jsonb)->'laboratory_ids'), 0) = 0
                  AND COALESCE(jsonb_array_length(CAST(t.visibility_scope AS jsonb)->'department_ids'), 0) = 0
                )
                OR (
                  b.department_id IS NOT NULL
                  AND CAST(t.visibility_scope AS jsonb) @> jsonb_build_object(
                    'department_ids', jsonb_build_array(b.department_id)
                  )
                )
                OR CAST(t.visibility_scope AS jsonb) @> jsonb_build_object(
                  'laboratory_ids', jsonb_build_array(b.laboratory_id)
                )
              )
            ON CONFLICT DO NOTHING
            """
        )
    )


def downgrade() -> None:
    op.drop_table("branch_test_objects", schema=SCHEMA)
