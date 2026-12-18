from __future__ import annotations
import asyncio
from typing import Any
import httpx
import jwt
from core.config import settings
from core.logger import logger

_discovery_cache: dict[str, Any] | None = None


def _tls_verify() -> bool | str:
    if settings.CERT_PATH:
        return settings.CERT_PATH
    return True


def oidc_authority() -> str:
    """Вернуть OIDC authority (realm URL)."""
    authority = (settings.OIDC_AUTHORITY or settings.KEYCLOAK_PUBLIC_KEY_URL or "").rstrip("/")
    return authority


def oidc_is_configured() -> bool:
    """Проверить, заданы ли client_id, secret и redirect для OIDC."""
    return bool(
        oidc_authority()
        and settings.OIDC_CLIENT_ID.strip()
        and settings.OIDC_CLIENT_SECRET.strip()
        and settings.OIDC_REDIRECT_URI.strip()
    )


async def get_oidc_discovery() -> dict[str, Any]:
    """Загрузить OpenID Provider Metadata с кэшем в процессе."""
    global _discovery_cache
    if _discovery_cache is not None:
        return _discovery_cache

    authority = oidc_authority()
    if not authority:
        raise RuntimeError("OIDC_AUTHORITY / KEYCLOAK_PUBLIC_KEY_URL не задан")

    url = f"{authority}/.well-known/openid-configuration"
    async with httpx.AsyncClient(timeout=30.0, verify=_tls_verify()) as client:
        response = await client.get(url)
    if response.status_code != 200:
        logger.error("OIDC discovery failed: HTTP {}", response.status_code)
        raise RuntimeError("Не удалось загрузить OIDC discovery")

    data = response.json()
    if not isinstance(data, dict) or "authorization_endpoint" not in data:
        raise RuntimeError("OIDC discovery: некорректный ответ")
    _discovery_cache = data
    return data


def _token_error_detail(response: httpx.Response) -> str:
    """Собрать краткое описание ошибки token endpoint без секретов."""
    try:
        payload = response.json()
    except ValueError:
        return f"HTTP {response.status_code}"
    if not isinstance(payload, dict):
        return f"HTTP {response.status_code}"
    error = payload.get("error")
    description = payload.get("error_description")
    parts: list[str] = []
    if isinstance(error, str) and error.strip():
        parts.append(error.strip())
    if isinstance(description, str) and description.strip():
        parts.append(description.strip())
    if parts:
        return "; ".join(parts)
    return f"HTTP {response.status_code}"


async def exchange_authorization_code(code: str, *, code_verifier: str) -> dict[str, Any]:
    """Обменять authorization code на токены (с PKCE code_verifier)."""
    discovery = await get_oidc_discovery()
    token_url = discovery.get("token_endpoint")
    if not isinstance(token_url, str) or not token_url:
        raise RuntimeError("OIDC discovery без token_endpoint")

    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": settings.OIDC_REDIRECT_URI,
        "client_id": settings.OIDC_CLIENT_ID,
        "client_secret": settings.OIDC_CLIENT_SECRET,
        "code_verifier": code_verifier,
    }
    async with httpx.AsyncClient(timeout=30.0, verify=_tls_verify()) as client:
        response = await client.post(token_url, data=data)
    if response.status_code != 200:
        # Часто invalid_grant = code уже использован (двойной /callback) или истёк.
        detail = _token_error_detail(response)
        logger.error(
            "OIDC token exchange failed: HTTP {} {}",
            response.status_code,
            response.text[:500],
        )
        raise RuntimeError(f"Обмен authorization code не удался ({detail})")

    payload = response.json()
    if not isinstance(payload, dict) or "access_token" not in payload:
        raise RuntimeError("OIDC token response без access_token")
    return payload


def decode_oidc_jwt_claims(token: str) -> dict[str, Any] | None:
    """Прочитать claims JWT без проверки подписи.

    Только для токена, только что полученного с token_endpoint IdP по TLS:
    fallback, если userinfo недоступен. Не использовать для произвольного Bearer.
    """
    if not token.strip():
        return None
    try:
        payload = jwt.decode(token, options={"verify_signature": False})
    except jwt.InvalidTokenError:
        return None
    return payload if isinstance(payload, dict) else None


async def fetch_userinfo(access_token: str) -> dict[str, Any]:
    """Получить claims пользователя из userinfo endpoint."""
    discovery = await get_oidc_discovery()
    userinfo_url = discovery.get("userinfo_endpoint")
    if not isinstance(userinfo_url, str) or not userinfo_url:
        raise RuntimeError("OIDC discovery без userinfo_endpoint")

    headers = {"Authorization": f"Bearer {access_token}"}
    async with httpx.AsyncClient(timeout=30.0, verify=_tls_verify()) as client:
        response = await client.get(userinfo_url, headers=headers)
    if response.status_code != 200:
        logger.error(
            "OIDC userinfo failed: HTTP {} {}",
            response.status_code,
            response.text[:500],
        )
        raise RuntimeError("Не удалось получить userinfo")

    payload = response.json()
    if not isinstance(payload, dict):
        raise RuntimeError("OIDC userinfo: некорректный ответ")
    return payload


class OidcRefreshRejectedError(RuntimeError):
    """IdP отверг refresh (invalid_grant и т.п.) — сессию BFF нужно сбросить."""


class OidcRefreshSoftRejectedError(OidcRefreshRejectedError):
    """Reject IdP, который допустимо один раз пережить retry+grace (User disabled и т.п.)."""


class OidcRefreshTransientError(RuntimeError):
    """Сеть/5xx при refresh — сессию BFF не сбрасывать, дать короткий grace."""


# error_description для кратковременного soft-reject.
_SOFT_REFRESH_REJECT_MARKERS = (
    "user disabled",
    "account temporarily disabled",
)


def is_soft_refresh_reject_detail(detail: str) -> bool:
    """Проверить, похож ли ответ token endpoint на кратковременный soft-reject."""
    lowered = detail.lower()
    return any(marker in lowered for marker in _SOFT_REFRESH_REJECT_MARKERS)


async def refresh_access_token(refresh_token: str) -> dict[str, Any]:
    """Обновить access_token по refresh_token (grant_type=refresh_token)."""
    discovery = await get_oidc_discovery()
    token_url = discovery.get("token_endpoint")
    if not isinstance(token_url, str) or not token_url:
        raise RuntimeError("OIDC discovery без token_endpoint")

    data = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": settings.OIDC_CLIENT_ID,
        "client_secret": settings.OIDC_CLIENT_SECRET,
    }
    try:
        async with httpx.AsyncClient(timeout=30.0, verify=_tls_verify()) as client:
            response = await client.post(token_url, data=data)
    except httpx.HTTPError as exc:
        logger.warning("OIDC refresh network error: {}", exc)
        raise OidcRefreshTransientError("Сеть при обновлении access_token") from exc

    if response.status_code != 200:
        detail = _token_error_detail(response)
        logger.warning(
            "OIDC refresh failed: HTTP {} {}",
            response.status_code,
            response.text[:300],
        )
        # 4xx от IdP — токен мёртв или soft-reject; 5xx — временный сбой IdP.
        if 400 <= response.status_code < 500:
            message = f"Обновление access_token отклонено ({detail})"
            if is_soft_refresh_reject_detail(detail):
                raise OidcRefreshSoftRejectedError(message)
            raise OidcRefreshRejectedError(message)
        raise OidcRefreshTransientError(f"Обновление access_token временно недоступно ({detail})")

    payload = response.json()
    if not isinstance(payload, dict) or "access_token" not in payload:
        raise OidcRefreshRejectedError("OIDC refresh response без access_token")
    return payload


def _revocation_endpoint(discovery: dict[str, Any]) -> str:
    """Вернуть URL revoke из discovery или собрать по authority."""
    raw = discovery.get("revocation_endpoint")
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    authority = oidc_authority()
    if not authority:
        raise RuntimeError("OIDC authority не задан для revoke")
    return f"{authority}/protocol/openid-connect/revoke"


_REVOKE_MAX_ATTEMPTS = 3
_REVOKE_BACKOFF_SECONDS = (0.5, 1.0, 2.0)


async def revoke_refresh_token(refresh_token: str) -> None:
    """Отозвать refresh_token в Keycloak (RFC 7009); до 3 попыток с backoff."""
    if not refresh_token.strip():
        return
    if not oidc_is_configured():
        logger.info("OIDC не настроен — revoke пропущен")
        return

    try:
        discovery = await get_oidc_discovery()
        revoke_url = _revocation_endpoint(discovery)
    except RuntimeError as exc:
        logger.warning("OIDC revoke: не удалось получить endpoint: {}", exc)
        return

    data = {
        "token": refresh_token,
        "token_type_hint": "refresh_token",
        "client_id": settings.OIDC_CLIENT_ID,
        "client_secret": settings.OIDC_CLIENT_SECRET,
    }

    async def _once() -> bool:
        async with httpx.AsyncClient(timeout=30.0, verify=_tls_verify()) as client:
            response = await client.post(revoke_url, data=data)
        # RFC 7009: при успехе и уже отозванном токене — 200.
        if response.status_code >= 400:
            logger.warning(
                "OIDC revoke failed: HTTP {} {}",
                response.status_code,
                response.text[:300],
            )
            return False
        logger.info("OIDC refresh_token отозван")
        return True

    for attempt in range(1, _REVOKE_MAX_ATTEMPTS + 1):
        try:
            if await _once():
                return
        except httpx.HTTPError as exc:
            logger.warning(
                "OIDC revoke network error (попытка {}/{}): {}",
                attempt,
                _REVOKE_MAX_ATTEMPTS,
                exc,
            )
        if attempt < _REVOKE_MAX_ATTEMPTS:
            delay = _REVOKE_BACKOFF_SECONDS[attempt - 1]
            await asyncio.sleep(delay)

    logger.warning("OIDC revoke не удался после {} попыток", _REVOKE_MAX_ATTEMPTS)
