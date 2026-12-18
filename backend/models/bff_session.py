from __future__ import annotations
from datetime import datetime
from typing import Any, ClassVar
from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from core.config import get_database_schema
from core.database import Base


class BffSession(Base):
    """Серверная BFF-сессия."""

    __tablename__ = "bff_sessions"
    __table_args__: ClassVar[Any] = {"schema": get_database_schema()}

    id: Mapped[str] = mapped_column(String(36), primary_key=True, comment="UUID сессии (= значение в cookie)")
    username: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    user_claims: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    access_expires_at: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Unix-время, до которого access считается живым",
    )
    refresh_token_enc: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Fernet-ciphertext refresh_token Keycloak",
    )
    oidc_state: Mapped[str | None] = mapped_column(String(128), nullable=True)
    return_to: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    session_expires_at: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Unix-время абсолютного конца BFF-сессии (как max_age cookie)",
    )
    last_seen_at: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        index=True,
        comment="Unix-время последней активности (idle-timeout)",
    )
    user_agent: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="User-Agent при установке сессии (лёгкая привязка)",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
