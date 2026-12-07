from __future__ import annotations
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from core.bff_cookie import clear_cookie_session, get_cookie_session_id, set_cookie_session_id
from core.config import settings
from core.oidc_client import oidc_is_configured
from schemas.auth import DevLoginResponse, TokenGenerationRequest, TokenGenerationResponse
from services.auth_bff import (
    build_oidc_authorize_url,
    build_user_claims_from_dev_request,
    complete_oidc_login,
    new_oidc_state,
)
from services.auth_token import generate_self_signed_token
from services.bff_session import (
    begin_oidc_login,
    claim_pending_oidc,
    destroy_session,
    establish_authenticated_session,
)

router = APIRouter(prefix="/auth", tags=["auth"])

_SAFE_RETURN_DEFAULT = "/"


def _safe_return_to(value: str | None) -> str:
    """Разрешить только относительный путь или http(s) URL без javascript:."""
    if not value:
        return _SAFE_RETURN_DEFAULT
    trimmed = value.strip()
    if not trimmed:
        return _SAFE_RETURN_DEFAULT
    if trimmed.startswith("/") and not trimmed.startswith("//"):
        return trimmed
    if trimmed.startswith("http://") or trimmed.startswith("https://"):
        return trimmed
    return _SAFE_RETURN_DEFAULT


@router.get(
    "/login",
    summary="Начать OIDC-вход (BFF)",
    description="Редирект на Keycloak Authorization Code. return_to — куда вернуть после callback.",
    responses={302: {"description": "Redirect на IdP"}, 503: {"description": "OIDC не настроен"}},
)
async def oidc_login(request: Request, return_to: str | None = None) -> RedirectResponse:
    if not oidc_is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OIDC не настроен: задайте OIDC_CLIENT_ID, OIDC_CLIENT_SECRET, OIDC_REDIRECT_URI",
        )
    state = new_oidc_state()
    previous_sid = get_cookie_session_id(request)
    try:
        session_id = await begin_oidc_login(
            previous_session_id=previous_sid,
            state=state,
            return_to=_safe_return_to(return_to),
        )
    except Exception:
        clear_cookie_session(request)
        raise
    set_cookie_session_id(request, session_id)
    try:
        authorize_url = await build_oidc_authorize_url(state=state)
    except RuntimeError as exc:
        await destroy_session(session_id, revoke=False)
        clear_cookie_session(request)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    return RedirectResponse(url=authorize_url, status_code=status.HTTP_302_FOUND)


@router.get(
    "/callback",
    summary="OIDC callback (BFF)",
    description=(
        "Обмен code на токены, запись claims + refresh в серверную сессию (cookie — только id), "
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
    if error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"OIDC error: {error}")
    if not code or not state:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нет code или state")

    session_id = get_cookie_session_id(request)
    claimed = await claim_pending_oidc(session_id, state=state)
    if claimed.status == "missing":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нет pending OIDC-сессии")
    if claimed.status == "invalid_state":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Неверный OIDC state")
    if claimed.status == "timeout":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OIDC callback занят слишком долго — повторите вход",
        )

    return_to = _safe_return_to(claimed.return_to)

    # Параллельный /callback: сосед уже обменял code — не трогаем Keycloak повторно.
    if claimed.status == "already_authenticated":
        if session_id:
            set_cookie_session_id(request, session_id)
        return RedirectResponse(url=return_to, status_code=status.HTTP_302_FOUND)

    try:
        payload = await complete_oidc_login(code)
    except (RuntimeError, ValueError) as exc:
        await destroy_session(session_id, revoke=False)
        clear_cookie_session(request)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    refresh_token = payload.get("refresh_token")
    new_sid = await establish_authenticated_session(
        session_id,
        user=payload["user"],
        expires_in=payload.get("expires_in"),
        refresh_token=refresh_token if isinstance(refresh_token, str) else None,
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
    )
    set_cookie_session_id(request, new_sid)
    return DevLoginResponse()


@router.post(
    "/generate-token/",
    response_model=TokenGenerationResponse,
    summary="Выпуск самописного JWT для локальной разработки",
    description=(
        "Генерирует HS256 access_token (ручные проверки API). "
        "Для SPA в DEV используйте POST /api/auth/dev-login (BFF-сессия)."
    ),
    responses={
        200: {
            "description": "Токен успешно сгенерирован",
            "content": {"application/json": {"example": {"access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."}}},
        },
        404: {"description": "Not Found"},
    },
)
async def generate_token(body: TokenGenerationRequest) -> TokenGenerationResponse:
    if not settings.DEBUG:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    return TokenGenerationResponse(access_token=generate_self_signed_token(body))
