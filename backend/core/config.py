from pathlib import Path
from typing import Annotated, Any
from pydantic import BeforeValidator, PostgresDsn
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

env_path = Path(__file__).parent.parent / ".env"


def _split_cors_values(value: Any) -> Any:
    """Разбирает CORS-строку из env: '*' или список по пробелам."""
    if isinstance(value, str):
        if value == "*":
            return ["*"]
        if not value.strip():
            return []
        return [item.strip() for item in value.split(" ") if item.strip()]
    return value


CorsSpaceSeparated = Annotated[list[str], NoDecode, BeforeValidator(_split_cors_values)]


class Settings(BaseSettings):
    """Настройки приложения из переменных окружения."""

    model_config = SettingsConfigDict(env_file=str(env_path), case_sensitive=True)

    DEBUG: bool

    DATABASE_URL: PostgresDsn
    POSTGRES_DB_SCHEMA: str

    CORS_ALLOWED_ORIGINS: CorsSpaceSeparated
    CORS_ALLOW_METHODS: CorsSpaceSeparated
    CORS_ALLOW_HEADERS: CorsSpaceSeparated
    CORS_ALLOW_CREDENTIALS: bool

    KEYCLOAK_PUBLIC_KEY_URL: str

    CERT_PATH: str

    JWT_SELF_SIGNED_SECRET: str
    JWT_SELF_SIGNED_ISSUER: str

    # BFF-сессия (подписанная cookie). Без секрета SessionMiddleware не поднимать.
    SESSION_SECRET: str
    SESSION_COOKIE_NAME: str = "laborant_bff_session"
    SESSION_MAX_AGE_SECONDS: int = 60 * 60 * 8

    # OIDC (Keycloak). Пустой CLIENT_ID — login в проде недоступен, DEV работает через /dev-login.
    OIDC_AUTHORITY: str = ""
    OIDC_CLIENT_ID: str = ""
    OIDC_CLIENT_SECRET: str = ""
    OIDC_REDIRECT_URI: str = ""
    # offline_access — чтобы Keycloak стабильно отдавал refresh_token.
    OIDC_SCOPES: str = "openid profile email offline_access"

    HR_API_URL: str

    # IDM: роли приложения. В DEBUG роли берутся из DevAuthGate, URL не вызывается.
    IDM_API_URL: str
    IDM_APP_ID: int = 1040

    LOG_HEADERS: bool


settings = Settings()  # type: ignore[call-arg]


def get_database_schema() -> str:
    """Вернуть имя схемы базы данных."""
    return settings.POSTGRES_DB_SCHEMA
