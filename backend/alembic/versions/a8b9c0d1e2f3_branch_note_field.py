"""branch note field; roles visible_fields without note

Revision ID: a8b9c0d1e2f3
Revises: f6a7b8c9d0e1
Create Date: 2026-09-22 08:50:00.000000

"""
from __future__ import annotations
import json
import sqlalchemy as sa
from alembic import op
from core.config import get_database_schema

revision = "a8b9c0d1e2f3"
down_revision = "f6a7b8c9d0e1"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()

NOTE_FIELD = "note"


def _strip_note_from_scopes(scopes: list) -> tuple[list, bool]:
    """Убрать note из visible_fields мест отбора у всех ролей."""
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
            new_scopes.append(scope)
            continue

        location_fields = sampling_locations.get("visible_fields")
        if not isinstance(location_fields, list) or NOTE_FIELD not in location_fields:
            new_scopes.append(scope)
            continue

        new_location_fields = [field for field in location_fields if field != NOTE_FIELD]
        sampling_locations = {**sampling_locations, "visible_fields": new_location_fields}
        perms = {**perms, "sampling_locations": sampling_locations}
        new_scopes.append({**scope, "permissions": perms})
        changed = True

    return new_scopes, changed


def upgrade() -> None:
    op.add_column(
        "branches",
        sa.Column(
            "note",
            sa.String(length=255),
            nullable=True,
            comment="Примечание",
        ),
        schema=SCHEMA,
    )

    conn = op.get_bind()
    rows = conn.execute(sa.text(f"SELECT id, scopes FROM {SCHEMA}.roles")).mappings().all()
    for row in rows:
        scopes = row["scopes"]
        if not isinstance(scopes, list):
            continue
        new_scopes, changed = _strip_note_from_scopes(scopes)
        if changed:
            conn.execute(
                sa.text(f"UPDATE {SCHEMA}.roles SET scopes = CAST(:scopes AS json) WHERE id = :id"),
                {"id": row["id"], "scopes": json.dumps(new_scopes, ensure_ascii=False)},
            )


def downgrade() -> None:
    conn = op.get_bind()
    rows = conn.execute(sa.text(f"SELECT id, scopes FROM {SCHEMA}.roles")).mappings().all()
    for row in rows:
        scopes = row["scopes"]
        if not isinstance(scopes, list):
            continue
        new_scopes, changed = _strip_note_from_scopes(scopes)
        if changed:
            conn.execute(
                sa.text(f"UPDATE {SCHEMA}.roles SET scopes = CAST(:scopes AS json) WHERE id = :id"),
                {"id": row["id"], "scopes": json.dumps(new_scopes, ensure_ascii=False)},
            )

    op.drop_column("branches", "note", schema=SCHEMA)
