from __future__ import annotations
import secrets
from typing import Any
from urllib.parse import urlencode
from core.config import settings
from core.oidc_client import (
    exchange_authorization_code,
    fetch_userinfo,
    get_oidc_discovery,
    oidc_is_configured,
)
from schemas.auth import TokenGenerationRequest


def build_user_claims_from_dev_request(body: TokenGenerationRequest) -> dict[str, Any]:
    """Собрать claims пользователя для DEV BFF-сессии (тот же shape, что у JWT)."""
    claims: dict[str, Any] = {
        "preferred_username": body.preferred_username,
        "fullName": body.full_name,
        "hashSnils": body.hash_snils,
        "access_groups": [{"appRoleName": role} for role in body.roles],
    }
    if body.email:
        claims["email"] = body.email
    if body.personnel_number:
        claims["personnelNumber"] = body.personnel_number
    if body.department_number is not None:
        claims["departmentNumber"] = body.department_number
    return claims


def _claim_str(raw: dict[str, Any], *keys: str) -> str:
    """Вернуть первую непустую строку claim по списку ключей."""
    for key in keys:
        value = raw.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _full_name_from_parts(raw: dict[str, Any]) -> str:
    """Собрать ФИО из last_name + first_name + middle_name."""
    parts = [
        _claim_str(raw, "last_name"),
        _claim_str(raw, "first_name"),
        _claim_str(raw, "middle_name"),
    ]
    return " ".join(part for part in parts if part)


def normalize_oidc_user_claims(raw: dict[str, Any]) -> dict[str, Any]:
    """Привести userinfo Keycloak к внутреннему shape сессии.

    Keycloak: username, hsnils, last_name/first_name/middle_name.
    Внутри: preferred_username, hashSnils, fullName (роли — из IDM, не из токена).
    """
    username = _claim_str(raw, "username", "preferred_username", "sub")
    if not username:
        raise ValueError("В userinfo нет username")

    hash_snils = _claim_str(raw, "hsnils", "hashSnils", "hash_snils")
    return {
        "preferred_username": username,
        "fullName": _full_name_from_parts(raw),
        "hashSnils": hash_snils,
        "access_groups": [],
    }


async def build_oidc_authorize_url(*, state: str) -> str:
    """Собрать URL редиректа на IdP (Authorization Code)."""
    if not oidc_is_configured():
        raise RuntimeError("OIDC не настроен (CLIENT_ID / SECRET / REDIRECT_URI)")

    discovery = await get_oidc_discovery()
    authorize_url = discovery.get("authorization_endpoint")
    if not isinstance(authorize_url, str) or not authorize_url:
        raise RuntimeError("OIDC discovery без authorization_endpoint")

    scopes = settings.OIDC_SCOPES.strip() or "openid profile email"
    query = urlencode(
        {
            "response_type": "code",
            "client_id": settings.OIDC_CLIENT_ID,
            "redirect_uri": settings.OIDC_REDIRECT_URI,
            "scope": scopes,
            "state": state,
        }
    )
    return f"{authorize_url}?{query}"


def new_oidc_state() -> str:
    """Сгенерировать anti-CSRF state для OIDC."""
    return secrets.token_urlsafe(32)


async def complete_oidc_login(code: str) -> dict[str, Any]:
    """Обменять code; вернуть user + токены для BFF-сессии."""
    tokens = await exchange_authorization_code(code)
    access_token = tokens.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise RuntimeError("В ответе токена нет access_token")
    userinfo = await fetch_userinfo(access_token)
    expires_in_raw = tokens.get("expires_in")
    try:
        expires_in = int(expires_in_raw) if expires_in_raw is not None else 300
    except (TypeError, ValueError):
        expires_in = 300
    refresh = tokens.get("refresh_token")
    return {
        "user": normalize_oidc_user_claims(userinfo),
        "access_token": access_token,
        "refresh_token": refresh if isinstance(refresh, str) else None,
        "expires_in": expires_in,
    }
