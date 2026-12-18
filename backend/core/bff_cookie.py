from __future__ import annotations
from fastapi import Request

# В cookie SessionMiddleware храним только id серверной сессии (+ PKCE на время login).
COOKIE_SESSION_ID_KEY = "sid"
COOKIE_PKCE_VERIFIER_KEY = "pkce_v"


def get_cookie_session_id(request: Request) -> str | None:
    """Вернуть id BFF-сессии из cookie или None."""
    raw = request.session.get(COOKIE_SESSION_ID_KEY)
    if not isinstance(raw, str) or not raw.strip():
        return None
    return raw.strip()


def set_cookie_session_id(
    request: Request,
    session_id: str,
    *,
    pkce_verifier: str | None = None,
) -> None:
    """Записать id BFF-сессии в cookie; при login — ещё PKCE verifier."""
    request.session.clear()
    request.session[COOKIE_SESSION_ID_KEY] = session_id
    if pkce_verifier:
        request.session[COOKIE_PKCE_VERIFIER_KEY] = pkce_verifier


def pop_pkce_verifier(request: Request) -> str | None:
    """Забрать и удалить PKCE code_verifier из cookie-сессии."""
    raw = request.session.pop(COOKIE_PKCE_VERIFIER_KEY, None)
    if not isinstance(raw, str) or not raw.strip():
        return None
    return raw.strip()


def clear_cookie_session(request: Request) -> None:
    """Очистить cookie BFF-сессии."""
    request.session.clear()
