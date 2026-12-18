from __future__ import annotations
from pathlib import Path
from typing import Any
from fastapi import Depends, FastAPI, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.responses import Response
from core.deps import get_current_user
from core.logger import logger
from core.responses import ORJSONResponse

try:
    import swagger_ui_bundle

    SWAGGER_UI_AVAILABLE = True
except ImportError:
    SWAGGER_UI_AVAILABLE = False
    swagger_ui_bundle = None

_OPENAPI_PATH = "/api/openapi.json"
_DOCS_PATH = "/api/docs"


def get_swagger_ui_html_local(*args: Any, **kwargs: Any) -> HTMLResponse:
    """Вернуть HTML Swagger UI с локальными файлами."""
    swagger_js_url = "/static/swagger-ui/swagger-ui-bundle.js"
    swagger_css_url = "/static/swagger-ui/swagger-ui.css"

    return get_swagger_ui_html(
        *args,
        **kwargs,
        swagger_js_url=swagger_js_url,
        swagger_css_url=swagger_css_url,
        swagger_favicon_url="",
    )


async def custom_swagger_ui_html(
    request: Request,
    _user: dict = Depends(get_current_user),
) -> Response:
    """Отдать Swagger UI только при валидной BFF-сессии."""
    _ = request
    _ = _user
    if not SWAGGER_UI_AVAILABLE:
        return ORJSONResponse(
            status_code=503,
            content={"detail": "Swagger UI недоступен: swagger-ui-bundle не установлен"},
        )

    return get_swagger_ui_html_local(
        openapi_url=_OPENAPI_PATH,
        title="Laborant API - Swagger UI",
    )


async def protected_openapi_json(
    request: Request,
    _user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Отдать OpenAPI JSON только при валидной BFF-сессии."""
    _ = _user
    return request.app.openapi()


def setup_swagger_ui(app: FastAPI) -> None:
    """Смонтировать статику Swagger UI и защищённые /api/docs + /api/openapi.json."""
    app.add_api_route(
        _OPENAPI_PATH,
        protected_openapi_json,
        include_in_schema=False,
        methods=["GET"],
    )

    if not SWAGGER_UI_AVAILABLE or swagger_ui_bundle is None:
        logger.warning("Swagger UI недоступен: swagger-ui-bundle не установлен")
        return

    try:
        swagger_ui_bundle_path = Path(swagger_ui_bundle.__file__).parent

        static_path = None
        possible_paths = (
            swagger_ui_bundle_path / "vendor",
            swagger_ui_bundle_path / "static",
            swagger_ui_bundle_path,
            swagger_ui_bundle_path / "swagger_ui_bundle" / "static",
        )

        for path in possible_paths:
            if not path.exists():
                continue

            js_file = path / "swagger-ui-bundle.js"
            if js_file.exists():
                static_path = path
                break

            js_file_recursive = next(path.rglob("swagger-ui-bundle.js"), None)
            if js_file_recursive is not None:
                static_path = js_file_recursive.parent
                break

        if static_path and static_path.exists():
            app.mount(
                "/static/swagger-ui",
                StaticFiles(directory=str(static_path)),
                name="swagger-ui",
            )
            logger.info("Swagger UI статика смонтирована из: {}", static_path)
            app.add_api_route(
                _DOCS_PATH,
                custom_swagger_ui_html,
                include_in_schema=False,
                methods=["GET"],
            )
        else:
            logger.warning("Путь к Swagger UI статике не найден. Проверенные пути: {}", possible_paths)
    except OSError as exc:
        logger.warning("Ошибка при монтировании Swagger UI статики: {}", exc, exc_info=True)
