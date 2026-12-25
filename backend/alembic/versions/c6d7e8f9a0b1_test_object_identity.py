"""Ключ объекта испытаний у проб и норм, снимок аббревиатуры протокола, уникальный тег.

Revision ID: c6d7e8f9a0b1
Revises: b5c6d7e8f9a0
Create Date: 2026-12-25 09:30:00.000000

"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from core.config import get_database_schema

revision = "c6d7e8f9a0b1"
down_revision = "b5c6d7e8f9a0"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()


def upgrade() -> None:
    bind = op.get_bind()

    duplicate_tags = bind.execute(
        sa.text(
            f"""
            SELECT lower(tag) AS tag_key, count(*) AS cnt
            FROM {SCHEMA}.test_objects
            WHERE deleted_at IS NULL
            GROUP BY lower(tag)
            HAVING count(*) > 1
            """
        )
    ).fetchall()
    if duplicate_tags:
        tags = ", ".join(str(row.tag_key) for row in duplicate_tags)
        raise RuntimeError(f"Нельзя включить уникальный тег: есть дубли среди живых объектов испытаний: {tags}")

    op.add_column(
        "samples",
        sa.Column("test_object_id", sa.Integer(), nullable=True, comment="ID объекта испытаний"),
        schema=SCHEMA,
    )
    op.add_column(
        "nd_norms",
        sa.Column("test_object_id", sa.Integer(), nullable=True, comment="ID объекта испытаний"),
        schema=SCHEMA,
    )
    op.add_column(
        "protocols",
        sa.Column(
            "protocol_abbreviation",
            sa.String(length=8),
            nullable=True,
            comment="Снимок аббревиатуры объекта испытаний для номера протокола",
        ),
        schema=SCHEMA,
    )

    bind.execute(
        sa.text(
            f"""
            UPDATE {SCHEMA}.samples AS s
            SET test_object_id = matched.id
            FROM (
                SELECT DISTINCT ON (lower(trim(t.name)))
                    t.id,
                    lower(trim(t.name)) AS name_key
                FROM {SCHEMA}.test_objects AS t
                ORDER BY lower(trim(t.name)), (t.deleted_at IS NULL) DESC, t.id DESC
            ) AS matched
            WHERE lower(trim(s.test_object)) = matched.name_key
            """
        )
    )
    bind.execute(
        sa.text(
            f"""
            UPDATE {SCHEMA}.nd_norms AS n
            SET test_object_id = matched.id
            FROM (
                SELECT DISTINCT ON (lower(trim(t.name)))
                    t.id,
                    lower(trim(t.name)) AS name_key
                FROM {SCHEMA}.test_objects AS t
                ORDER BY lower(trim(t.name)), (t.deleted_at IS NULL) DESC, t.id DESC
            ) AS matched
            WHERE lower(trim(n.test_object)) = matched.name_key
            """
        )
    )

    unmatched_samples = bind.execute(
        sa.text(f"SELECT id, test_object FROM {SCHEMA}.samples WHERE test_object_id IS NULL")
    ).fetchall()
    unmatched_norms = bind.execute(
        sa.text(f"SELECT id, test_object FROM {SCHEMA}.nd_norms WHERE test_object_id IS NULL")
    ).fetchall()
    if unmatched_samples or unmatched_norms:
        sample_ids = ", ".join(str(row.id) for row in unmatched_samples[:20])
        norm_ids = ", ".join(str(row.id) for row in unmatched_norms[:20])
        raise RuntimeError(
            "Не удалось сопоставить объект испытаний с ключом справочника. "
            f"Пробы: {sample_ids or '—'}; нормы НД: {norm_ids or '—'}"
        )

    bind.execute(
        sa.text(
            f"""
            UPDATE {SCHEMA}.protocols AS p
            SET protocol_abbreviation = src.abbreviation
            FROM (
                SELECT
                    p2.id AS protocol_id,
                    NULLIF(trim(t.protocol_abbreviation), '') AS abbreviation
                FROM {SCHEMA}.protocols AS p2
                JOIN LATERAL (
                    SELECT CAST(value AS integer) AS sample_id
                    FROM jsonb_array_elements_text(COALESCE(p2.samples::jsonb, '[]'::jsonb))
                    LIMIT 1
                ) AS first_sample ON TRUE
                JOIN {SCHEMA}.samples AS s ON s.id = first_sample.sample_id
                JOIN {SCHEMA}.test_objects AS t ON t.id = s.test_object_id
            ) AS src
            WHERE p.id = src.protocol_id
            """
        )
    )

    op.alter_column("samples", "test_object_id", existing_type=sa.Integer(), nullable=False, schema=SCHEMA)
    op.alter_column("nd_norms", "test_object_id", existing_type=sa.Integer(), nullable=False, schema=SCHEMA)
    op.alter_column(
        "samples",
        "test_object",
        existing_type=sa.String(length=255),
        comment="Снимок наименования объекта испытаний",
        schema=SCHEMA,
    )
    op.alter_column(
        "nd_norms",
        "test_object",
        existing_type=sa.String(length=255),
        comment="Снимок наименования объекта испытаний",
        schema=SCHEMA,
    )

    op.create_foreign_key(
        "fk_samples_test_object_id",
        "samples",
        "test_objects",
        ["test_object_id"],
        ["id"],
        source_schema=SCHEMA,
        referent_schema=SCHEMA,
        ondelete="RESTRICT",
    )
    op.create_foreign_key(
        "fk_nd_norms_test_object_id",
        "nd_norms",
        "test_objects",
        ["test_object_id"],
        ["id"],
        source_schema=SCHEMA,
        referent_schema=SCHEMA,
        ondelete="RESTRICT",
    )
    op.create_index("idx_sample_test_object_id", "samples", ["test_object_id"], schema=SCHEMA)
    op.create_index("idx_nd_norm_test_object_id", "nd_norms", ["test_object_id"], schema=SCHEMA)

    op.drop_index("idx_test_object_tag", table_name="test_objects", schema=SCHEMA)
    op.create_index(
        "unique_test_object_tag",
        "test_objects",
        ["tag"],
        unique=True,
        schema=SCHEMA,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "unique_test_object_tag",
        table_name="test_objects",
        schema=SCHEMA,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index("idx_test_object_tag", "test_objects", ["tag"], unique=False, schema=SCHEMA)
    op.drop_index("idx_nd_norm_test_object_id", table_name="nd_norms", schema=SCHEMA)
    op.drop_index("idx_sample_test_object_id", table_name="samples", schema=SCHEMA)
    op.drop_constraint("fk_nd_norms_test_object_id", "nd_norms", schema=SCHEMA, type_="foreignkey")
    op.drop_constraint("fk_samples_test_object_id", "samples", schema=SCHEMA, type_="foreignkey")
    op.drop_column("protocols", "protocol_abbreviation", schema=SCHEMA)
    op.drop_column("nd_norms", "test_object_id", schema=SCHEMA)
    op.drop_column("samples", "test_object_id", schema=SCHEMA)
