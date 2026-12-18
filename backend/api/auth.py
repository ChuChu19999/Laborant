from __future__ import annotations
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from core.bff_cookie import (
    clear_cookie_session,
    get_cookie_session_id,
    pop_pkce_verifier,
    set_cookie_session_id,
)
from core.config import settings
from core.oidc_client import oidc_is_configured
from core.path_prefix import PUBLIC_PATH_PREFIX
from schemas.auth import DevLoginResponse, TokenGenerationRequest
from services.auth_bff import (
    build_oidc_authorize_url,
    build_user_claims_from_dev_request,
    complete_oidc_login,
    new_oidc_state,
    new_pkce_pair,
)
from services.bff_session import (
    begin_oidc_login,
    claim_pending_oidc,
    destroy_session,
    establish_authenticated_session,
    get_authenticated_return_to,
)

router = APIRouter(prefix="/auth", tags=["auth"])

_SAFE_RETURN_DEFAULT = f"{PUBLIC_PATH_PREFIX}/"
_BFF_AUTH_FAILED = "failed"


def _safe_return_to(value: str | None, *, request_host: str | None) -> str:
    """Разрешить только относительный путь или http(s) на тот же host, что у запроса."""
    if not value:
        return _SAFE_RETURN_DEFAULT
    trimmed = value.strip()
    if not trimmed:
        return _SAFE_RETURN_DEFAULT
    if trimmed.startswith("/") and not trimmed.startswith("//"):
        return trimmed
    if not (trimmed.startswith("http://") or trimmed.startswith("https://")):
        return _SAFE_RETURN_DEFAULT
    parts = urlsplit(trimmed)
    if not parts.hostname or "@" in (parts.netloc or ""):
        return _SAFE_RETURN_DEFAULT
    if not request_host or parts.hostname.lower() != request_host.lower():
        return _SAFE_RETURN_DEFAULT
    return trimmed


def _with_bff_auth_flag(return_to: str, *, flag: str = _BFF_AUTH_FAILED) -> str:
    """Добавить bff_auth=… к return_to (для SPA после сбоя callback)."""
    parts = urlsplit(return_to)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "bff_auth"]
    query.append(("bff_auth", flag))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def _redirect_to_spa(
    return_to: str | None,
    *,
    request_host: str | None,
    failed: bool = False,
) -> RedirectResponse:
    """Редирект в SPA; при failed — с маркером bff_auth для AccessDenied."""
    target = _safe_return_to(return_to, request_host=request_host)
    if failed:
        target = _with_bff_auth_flag(target)
    return RedirectResponse(url=target, status_code=status.HTTP_302_FOUND)


@router.get(
    "/login",
    summary="Начать OIDC-вход (BFF)",
    description="Редирект на Keycloak Authorization Code + PKCE. return_to — куда вернуть после callback.",
    responses={302: {"description": "Redirect на IdP"}, 503: {"description": "OIDC не настроен"}},
)
async def oidc_login(request: Request, return_to: str | None = None) -> RedirectResponse:
    if not oidc_is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OIDC не настроен: задайте OIDC_CLIENT_ID, OIDC_CLIENT_SECRET, OIDC_REDIRECT_URI",
        )
    state = new_oidc_state()
    pkce_verifier, pkce_challenge = new_pkce_pair()
    previous_sid = get_cookie_session_id(request)
    try:
        session_id = await begin_oidc_login(
            previous_session_id=previous_sid,
            state=state,
            return_to=_safe_return_to(return_to, request_host=request.url.hostname),
        )
    except Exception:
        clear_cookie_session(request)
        raise
    set_cookie_session_id(request, session_id, pkce_verifier=pkce_verifier)
    try:
        authorize_url = await build_oidc_authorize_url(state=state, code_challenge=pkce_challenge)
    except RuntimeError as exc:
        await destroy_session(session_id, revoke=False)
        clear_cookie_session(request)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return RedirectResponse(url=authorize_url, status_code=status.HTTP_302_FOUND)


@router.get(
    "/callback",
    summary="OIDC callback (BFF)",
    description=(
        "Обмен code на токены (PKCE), запись claims + refresh в серверную сессию (cookie — только id), "
        "редирект на return_to. Дальше TTL access продлевается silent refresh без повторного входа."
    ),
    responses={302: {"description": "Redirect в SPA"}, 400: {"description": "Ошибка OIDC"}},
)
async def oidc_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    host = request.url.hostname
    if error:
        return _redirect_to_spa(None, request_host=host, failed=True)
    if not code or not state:
        return _redirect_to_spa(None, request_host=host, failed=True)

    session_id = get_cookie_session_id(request)
    claimed = await claim_pending_oidc(session_id, state=state)
    if claimed.status in {"missing", "invalid_state", "timeout"}:
        # Возможно соседний callback уже успел — не оставляем пользователя на /callback.
        settled_return = await get_authenticated_return_to(session_id)
        if settled_return is not None and session_id:
            set_cookie_session_id(request, session_id)
            return _redirect_to_spa(settled_return or None, request_host=host, failed=False)
        return _redirect_to_spa(claimed.return_to, request_host=host, failed=True)

    return_to = _safe_return_to(claimed.return_to, request_host=host)

    # Параллельный /callback: сосед уже обменял code — не трогаем Keycloak повторно.
    if claimed.status == "already_authenticated":
        if session_id:
            set_cookie_session_id(request, session_id)
        return RedirectResponse(url=return_to, status_code=status.HTTP_302_FOUND)

    code_verifier = pop_pkce_verifier(request)
    if not code_verifier:
        await destroy_session(session_id, revoke=False)
        clear_cookie_session(request)
        return _redirect_to_spa(return_to, request_host=host, failed=True)

    try:
        payload = await complete_oidc_login(code, code_verifier=code_verifier)
    except (RuntimeError, ValueError):
        # invalid_grant при двойном callback: сосед мог уже записать claims — не сносим сессию.
        settled_return = await get_authenticated_return_to(session_id)
        if settled_return is not None and session_id:
            set_cookie_session_id(request, session_id)
            return _redirect_to_spa(settled_return or return_to, request_host=host, failed=False)
        await destroy_session(session_id, revoke=False)
        clear_cookie_session(request)
        return _redirect_to_spa(return_to, request_host=host, failed=True)

    refresh_token = payload.get("refresh_token")
    new_sid = await establish_authenticated_session(
        session_id,
        user=payload["user"],
        expires_in=payload.get("expires_in"),
        refresh_token=refresh_token if isinstance(refresh_token, str) else None,
        user_agent=request.headers.get("user-agent"),
    )
    set_cookie_session_id(request, new_sid)
    return RedirectResponse(url=return_to, status_code=status.HTTP_302_FOUND)


@router.post(
    "/logout",
    summary="Выйти из BFF-сессии",
    description="Удаляет серверную сессию и отзывает refresh_token в Keycloak.",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def logout(request: Request) -> None:
    session_id = get_cookie_session_id(request)
    clear_cookie_session(request)
    await destroy_session(session_id, revoke=True)


@router.post(
    "/dev-login",
    response_model=DevLoginResponse,
    summary="DEV: создать BFF-сессию без OIDC",
    description="Только при DEBUG=true. Пишет ту же cookie (id), что и OIDC callback.",
    responses={
        200: {"description": "Сессия создана"},
        404: {"description": "Not Found (не DEBUG)"},
    },
)
async def dev_login(request: Request, body: TokenGenerationRequest) -> DevLoginResponse:
    if not settings.DEBUG:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    previous_sid = get_cookie_session_id(request)
    if previous_sid:
        await destroy_session(previous_sid, revoke=True)
        clear_cookie_session(request)
    new_sid = await establish_authenticated_session(
        None,
        user=build_user_claims_from_dev_request(body),
        expires_in=body.expires_in_seconds,
        user_agent=request.headers.get("user-agent"),
    )
    set_cookie_session_id(request, new_sid)
    return DevLoginResponse()
