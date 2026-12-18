from __future__ import annotations
from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from core.config import settings
from core.logger import logger

_SENSITIVE_HEADERS = frozenset({"authorization", "cookie", "set-cookie", "proxy-authorization", "x-api-key"})

# SPA + antd: inline-стили нужны; скрипты — только same-origin (кроме Swagger UI).
_CSP_DEFAULT = (
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "connect-src 'self'"
)
# FastAPI get_swagger_ui_html вставляет inline <script> для инициализации UI.
_CSP_SWAGGER_DOCS = (
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "connect-src 'self'"
)


def _headers_for_log(request: Request) -> dict[str, str]:
    """Копия заголовков без секретов (токены и cookie маскируются)."""
    return {name: ("***" if name.lower() in _SENSITIVE_HEADERS else value) for name, value in request.headers.items()}


def _csp_for_path(path: str) -> str:
    if path == "/api/docs" or path.startswith("/api/docs/"):
        return _CSP_SWAGGER_DOCS
    return _CSP_DEFAULT


class LogHeadersMiddleware:
    """
    Чистый ASGI-middleware: логирует заголовки при LOG_HEADERS.
    Не использовать BaseHTTPMiddleware — он буферизует StreamingResponse/SSE
    через memory stream и на длинных ответах даёт ERR_INCOMPLETE_CHUNKED_ENCODING.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and settings.LOG_HEADERS:
            request = Request(scope, receive)
            logger.info("Headers: {}", _headers_for_log(request))
        await self.app(scope, receive, send)


class SecurityHeadersMiddleware:
    """Добавить CSP и базовые security-заголовки без буферизации тела ответа."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path") or ""
        csp = _csp_for_path(path)

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.setdefault("Content-Security-Policy", csp)
                headers.setdefault("X-Content-Type-Options", "nosniff")
                headers.setdefault("X-Frame-Options", "DENY")
                headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
                headers.setdefault(
                    "Permissions-Policy",
                    "camera=(), microphone=(), geolocation=()",
                )
            await send(message)

        await self.app(scope, receive, send_with_headers)
