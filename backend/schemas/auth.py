from __future__ import annotations
from pydantic import BaseModel, ConfigDict, Field
from schemas.common import NonEmptyStr


class TokenGenerationRequest(BaseModel):
    """Запрос на выпуск самописного JWT для локальной разработки."""

    model_config = ConfigDict(extra="forbid")

    preferred_username: NonEmptyStr = Field(..., description="AD-логин / preferred_username")
    full_name: NonEmptyStr = Field(..., description="ФИО")
    email: str | None = Field(None, max_length=255, description="Email")
    hash_snils: NonEmptyStr = Field(..., description="Хэш СНИЛС (hashSnils)")
    roles: list[NonEmptyStr] = Field(
        default_factory=lambda: ["admin"],
        description="Роли приложения (appRoleName)",
    )
    personnel_number: str | None = Field(None, max_length=64)
    department_number: int | None = None
    expires_in_seconds: int = Field(28800, ge=60, le=86400 * 7, description="Срок жизни токена")


class TokenGenerationResponse(BaseModel):
    """Ответ с самописным access_token."""

    access_token: str


class DevLoginResponse(BaseModel):
    """Ответ DEV BFF-логина."""

    ok: bool = True
