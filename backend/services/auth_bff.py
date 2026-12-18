from __future__ import annotations
import base64
import hashlib
import secrets
from typing import Any
from urllib.parse import urlencode
from core.config import settings
from core.logger import logger
from core.oidc_client import (
    decode_oidc_jwt_claims,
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


def new_pkce_pair() -> tuple[str, str]:
    """Сгенерировать PKCE code_verifier и S256 code_challenge (RFC 7636)."""
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return verifier, challenge


async def build_oidc_authorize_url(*, state: str, code_challenge: str) -> str:
    """Собрать URL редиректа на IdP (Authorization Code + PKCE S256)."""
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
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
    )
    return f"{authorize_url}?{query}"


def new_oidc_state() -> str:
    """Сгенерировать anti-CSRF state для OIDC."""
    return secrets.token_urlsafe(32)


def _raw_claims_after_token_exchange(tokens: dict[str, Any], access_token: str) -> dict[str, Any]:
    """Взять raw claims: сначала id_token, иначе payload access_token."""
    id_token = tokens.get("id_token")
    if isinstance(id_token, str):
        from_id = decode_oidc_jwt_claims(id_token)
        if from_id is not None:
            return from_id
    from_access = decode_oidc_jwt_claims(access_token)
    if from_access is not None:
        return from_access
    raise RuntimeError("Нет claims: userinfo недоступен и JWT не разобрался")


async def _load_oidc_raw_claims(tokens: dict[str, Any], access_token: str) -> dict[str, Any]:
    """Userinfo, при сбое — claims из id_token/access_token (code уже погашен)."""
    try:
        return await fetch_userinfo(access_token)
    except RuntimeError as exc:
        logger.warning("OIDC userinfo недоступен после обмена code — fallback на JWT: {}", exc)
        return _raw_claims_after_token_exchange(tokens, access_token)


async def complete_oidc_login(code: str, *, code_verifier: str) -> dict[str, Any]:
    """Обменять code (+ PKCE verifier); вернуть user + токены для BFF-сессии."""
    tokens = await exchange_authorization_code(code, code_verifier=code_verifier)
    access_token = tokens.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise RuntimeError("В ответе токена нет access_token")
    raw_claims = await _load_oidc_raw_claims(tokens, access_token)
    expires_in_raw = tokens.get("expires_in")
    try:
        expires_in = int(expires_in_raw) if expires_in_raw is not None else 300
    except (TypeError, ValueError):
        expires_in = 300
    refresh = tokens.get("refresh_token")
    return {
        "user": normalize_oidc_user_claims(raw_claims),
        "access_token": access_token,
        "refresh_token": refresh if isinstance(refresh, str) else None,
        "expires_in": expires_in,
    }
