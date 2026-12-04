from __future__ import annotations
from fastapi import Request

# В cookie SessionMiddleware храним только id серверной сессии.
COOKIE_SESSION_ID_KEY = "sid"


def get_cookie_session_id(request: Request) -> str | None:
    """Вернуть id BFF-сессии из cookie или None."""
    raw = request.session.get(COOKIE_SESSION_ID_KEY)
    if not isinstance(raw, str) or not raw.strip():
        return None
    return raw.strip()


def set_cookie_session_id(request: Request, session_id: str) -> None:
    """Записать id BFF-сессии в cookie (остальные ключи сессии очистить)."""
    request.session.clear()
    request.session[COOKIE_SESSION_ID_KEY] = session_id


def clear_cookie_session(request: Request) -> None:
    """Очистить cookie BFF-сессии."""
    request.session.clear()
