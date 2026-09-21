"""branch customer_activity_place; sample indicators optional; roles visible_fields

Revision ID: f6a7b8c9d0e1
Revises: e5f6a7b8c9d0
Create Date: 2026-09-18 15:40:00.000000

"""
from __future__ import annotations
import json
import sqlalchemy as sa
from alembic import op
from core.config import get_database_schema

revision = "f6a7b8c9d0e1"
down_revision = "e5f6a7b8c9d0"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()

MOVED_FIELD = "customer_activity_place"
INDICATORS_FIELD = "indicators_count"


def _migrate_scopes_upgrade(scopes: list) -> tuple[list, bool]:
    """Перенести customer_activity_place на sampling_locations и добавить indicators_count."""
    changed = False
    new_scopes: list = []
    for scope in scopes:
        if not isinstance(scope, dict):
            new_scopes.append(scope)
            continue
        perms = scope.get("permissions")
        if not isinstance(perms, dict):
            new_scopes.append(scope)
            continue

        samples = perms.get("samples")
        if not isinstance(samples, dict):
            samples = {"visible_fields": [], "update": False, "delete": False}
        sample_fields = samples.get("visible_fields")
        if not isinstance(sample_fields, list):
            sample_fields = []

        had_place = MOVED_FIELD in sample_fields
        remaining = [field for field in sample_fields if field != MOVED_FIELD]
        if INDICATORS_FIELD not in remaining:
            remaining = [*remaining, INDICATORS_FIELD]

        sampling_locations = perms.get("sampling_locations")
        if not isinstance(sampling_locations, dict):
            sampling_locations = {
                "read": False,
                "create": False,
                "update": False,
                "delete": False,
                "visible_fields": [],
            }
        location_fields = sampling_locations.get("visible_fields")
        if not isinstance(location_fields, list):
            location_fields = []
        new_location_fields = list(location_fields)
        if had_place and MOVED_FIELD not in new_location_fields:
            new_location_fields.append(MOVED_FIELD)

        scope_changed = (
            remaining != sample_fields
            or new_location_fields != location_fields
            or "visible_fields" not in sampling_locations
        )
        if scope_changed:
            samples = {**samples, "visible_fields": remaining}
            sampling_locations = {**sampling_locations, "visible_fields": new_location_fields}
            perms = {**perms, "samples": samples, "sampling_locations": sampling_locations}
            scope = {**scope, "permissions": perms}
            changed = True

        new_scopes.append(scope)
    return new_scopes, changed


def _migrate_scopes_downgrade(scopes: list) -> tuple[list, bool]:
    """Вернуть customer_activity_place на samples и убрать indicators_count."""
    changed = False
    new_scopes: list = []
    for scope in scopes:
        if not isinstance(scope, dict):
            new_scopes.append(scope)
            continue
        perms = scope.get("permissions")
        if not isinstance(perms, dict):
            new_scopes.append(scope)
            continue

        sampling_locations = perms.get("sampling_locations")
        if not isinstance(sampling_locations, dict):
            sampling_locations = {
                "read": False,
                "create": False,
                "update": False,
                "delete": False,
                "visible_fields": [],
            }
        location_fields = sampling_locations.get("visible_fields")
        if not isinstance(location_fields, list):
            location_fields = []
        had_place = MOVED_FIELD in location_fields
        new_location_fields = [field for field in location_fields if field != MOVED_FIELD]

        samples = perms.get("samples")
        if not isinstance(samples, dict):
            samples = {"visible_fields": [], "update": False, "delete": False}
        sample_fields = samples.get("visible_fields")
        if not isinstance(sample_fields, list):
            sample_fields = []
        remaining = [field for field in sample_fields if field != INDICATORS_FIELD]
        if had_place and MOVED_FIELD not in remaining:
            remaining.append(MOVED_FIELD)

        scope_changed = remaining != sample_fields or new_location_fields != location_fields
        if scope_changed:
            samples = {**samples, "visible_fields": remaining}
            sampling_locations = {**sampling_locations, "visible_fields": new_location_fields}
            perms = {**perms, "samples": samples, "sampling_locations": sampling_locations}
            scope = {**scope, "permissions": perms}
            changed = True

        new_scopes.append(scope)
    return new_scopes, changed


def upgrade() -> None:
    op.add_column(
        "branches",
        sa.Column(
            "customer_activity_place",
            sa.String(length=255),
            nullable=True,
            comment="Место осуществления деятельности заказчика",
        ),
        schema=SCHEMA,
    )

    conn = op.get_bind()
    conn.execute(
        sa.text(
            f"""
            UPDATE {SCHEMA}.branches AS b
            SET customer_activity_place = src.customer_activity_place
            FROM (
                SELECT DISTINCT ON (branch_id)
                    branch_id,
                    customer_activity_place
                FROM {SCHEMA}.samples
                WHERE deleted_at IS NULL
                  AND branch_id IS NOT NULL
                  AND customer_activity_place IS NOT NULL
                  AND btrim(customer_activity_place) <> ''
                ORDER BY branch_id, created_at DESC, id DESC
            ) AS src
            WHERE b.id = src.branch_id
            """
        )
    )

    op.alter_column(
        "samples",
        "indicators_count",
        existing_type=sa.Integer(),
        nullable=True,
        schema=SCHEMA,
        existing_comment="Количество показателей",
    )

    rows = conn.execute(sa.text(f"SELECT id, scopes FROM {SCHEMA}.roles")).mappings().all()
    for row in rows:
        scopes = row["scopes"]
        if not isinstance(scopes, list):
            continue
        new_scopes, changed = _migrate_scopes_upgrade(scopes)
        if changed:
            conn.execute(
                sa.text(f"UPDATE {SCHEMA}.roles SET scopes = CAST(:scopes AS json) WHERE id = :id"),
                {"id": row["id"], "scopes": json.dumps(new_scopes, ensure_ascii=False)},
            )

    op.drop_column("samples", "customer_activity_place", schema=SCHEMA)


def downgrade() -> None:
    op.add_column(
        "samples",
        sa.Column(
            "customer_activity_place",
            sa.String(length=255),
            nullable=True,
            comment="Место осуществления деятельности заказчика",
        ),
        schema=SCHEMA,
    )

    conn = op.get_bind()
    conn.execute(
        sa.text(
            f"""
            UPDATE {SCHEMA}.samples AS s
            SET customer_activity_place = b.customer_activity_place
            FROM {SCHEMA}.branches AS b
            WHERE s.branch_id = b.id
              AND b.customer_activity_place IS NOT NULL
              AND btrim(b.customer_activity_place) <> ''
              AND s.deleted_at IS NULL
            """
        )
    )

    rows = conn.execute(sa.text(f"SELECT id, scopes FROM {SCHEMA}.roles")).mappings().all()
    for row in rows:
        scopes = row["scopes"]
        if not isinstance(scopes, list):
            continue
        new_scopes, changed = _migrate_scopes_downgrade(scopes)
        if changed:
            conn.execute(
                sa.text(f"UPDATE {SCHEMA}.roles SET scopes = CAST(:scopes AS json) WHERE id = :id"),
                {"id": row["id"], "scopes": json.dumps(new_scopes, ensure_ascii=False)},
            )

    op.alter_column(
        "samples",
        "indicators_count",
        existing_type=sa.Integer(),
        nullable=False,
        schema=SCHEMA,
        existing_comment="Количество показателей",
        postgresql_using="COALESCE(indicators_count, 0)",
    )
    op.drop_column("branches", "customer_activity_place", schema=SCHEMA)
