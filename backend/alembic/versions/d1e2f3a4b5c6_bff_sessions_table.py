"""bff_sessions: серверное хранилище BFF-сессий

Revision ID: d1e2f3a4b5c6
Revises: c0d1e2f3a4b5
Create Date: 2026-12-02 10:55:00.000000

"""
from __future__ import annotations
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql
from core.config import get_database_schema

revision = "d1e2f3a4b5c6"
down_revision = "c0d1e2f3a4b5"
branch_labels = None
depends_on = None

SCHEMA = get_database_schema()


def upgrade() -> None:
    op.create_table(
        "bff_sessions",
        sa.Column("id", sa.String(length=36), primary_key=True, comment="UUID сессии (= значение в cookie)"),
        sa.Column("username", sa.String(length=255), nullable=True),
        sa.Column("user_claims", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "access_expires_at",
            sa.Integer(),
            nullable=True,
            comment="Unix-время, до которого access считается живым",
        ),
        sa.Column(
            "refresh_token_enc",
            sa.Text(),
            nullable=True,
            comment="Fernet-ciphertext refresh_token Keycloak",
        ),
        sa.Column("oidc_state", sa.String(length=128), nullable=True),
        sa.Column("return_to", sa.String(length=2000), nullable=True),
        sa.Column(
            "session_expires_at",
            sa.Integer(),
            nullable=False,
            comment="Unix-время абсолютного конца BFF-сессии (как max_age cookie)",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_bff_sessions_username",
        "bff_sessions",
        ["username"],
        unique=False,
        schema=SCHEMA,
    )
    op.create_index(
        "ix_bff_sessions_session_expires_at",
        "bff_sessions",
        ["session_expires_at"],
        unique=False,
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_index("ix_bff_sessions_session_expires_at", table_name="bff_sessions", schema=SCHEMA)
    op.drop_index("ix_bff_sessions_username", table_name="bff_sessions", schema=SCHEMA)
    op.drop_table("bff_sessions", schema=SCHEMA)
