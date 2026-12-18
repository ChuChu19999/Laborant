from __future__ import annotations
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, cast
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.sessions import SessionMiddleware
from api import api_router
from core.config import settings
from core.exception_handlers import (
    business_logic_exception_handler,
    register_backend_monitoring_recorder,
    response_validation_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from core.exceptions import BusinessLogicError
from core.frontend_static import setup_frontend_static
from core.http_clients import close_all_clients, init_all_clients
from core.logger import logger
from core.middleware import LogHeadersMiddleware, SecurityHeadersMiddleware
from core.path_prefix import StripPublicPathPrefixMiddleware
from core.responses import ORJSONResponse
from core.swagger import setup_swagger_ui
from self_check import assert_all_self_checks
from services.bff_session import cleanup_expired_sessions
from services.monitoring import record_unhandled_backend_error
from utils.app_version import get_app_version


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Запустить и остановить приложение."""
    assert_all_self_checks()
    register_backend_monitoring_recorder(record_unhandled_backend_error)
    init_all_clients()
    try:
        await cleanup_expired_sessions()
    except (SQLAlchemyError, OSError, RuntimeError, ValueError, TypeError):
        # Старт API не блокируем из‑за GC (БД/сеть/декод refresh).
        logger.exception("BFF GC при старте не удалась")
    yield
    await close_all_clients()


app = FastAPI(
    title="Laborant API",
    description="API системы Laborant с аутентификацией Keycloak",
    version=get_app_version(),
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    default_response_class=ORJSONResponse,
)


def custom_openapi() -> dict[str, Any]:
    """Закэшировать OpenAPI-схему и зафиксировать версию 3.0.2 для локального Swagger UI."""
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    openapi_schema["openapi"] = "3.0.2"
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

if not settings.SESSION_SECRET.strip():
    raise RuntimeError("SESSION_SECRET обязателен для BFF cookie-сессии")

app.add_middleware(LogHeadersMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
    expose_headers=["Content-Disposition", "X-Export-Total"],
)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SESSION_SECRET,
    session_cookie=settings.SESSION_COOKIE_NAME,
    max_age=settings.SESSION_MAX_AGE_SECONDS,
    same_site="lax",
    https_only=not settings.DEBUG,
)
# Последний add_middleware выполняется первым.
# Компенсация HAProxy: /dev/fhi(/dev/fhi)/... → /api, /assets, /.
app.add_middleware(StripPublicPathPrefixMiddleware)

app.include_router(api_router)

setup_swagger_ui(app)
setup_frontend_static(app)

app.add_exception_handler(RequestValidationError, cast(Any, validation_exception_handler))
app.add_exception_handler(ResponseValidationError, cast(Any, response_validation_exception_handler))
app.add_exception_handler(BusinessLogicError, cast(Any, business_logic_exception_handler))
app.add_exception_handler(Exception, cast(Any, unhandled_exception_handler))
