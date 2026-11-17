from __future__ import annotations
from typing import Any, NoReturn
from urllib.parse import quote
import httpx
from core.config import settings
from core.exceptions import ServiceUnavailableError
from core.http_clients import get_idm_client
from core.logger import logger

_IDM_UNAVAILABLE = "IDM недоступен"


def _idm_user_roles_url(hash_snils: str) -> str:
    """Собрать URL списка ролей пользователя в приложении (IDM)."""
    base = settings.IDM_API_URL.rstrip("/")
    app_id = settings.IDM_APP_ID
    snils = quote(hash_snils, safe="")
    return f"{base}/api/v1/Users/{app_id}/user-roles?hashSnils={snils}"


def _raise_unavailable(exc: Exception, *, url: str) -> NoReturn:
    """Залогировать сбой IDM и выбросить ServiceUnavailableError."""
    logger.error("{} GET {}: {}", _IDM_UNAVAILABLE, url, exc)
    raise ServiceUnavailableError(f"{_IDM_UNAVAILABLE}: {exc}") from exc


def _parse_app_role_names(payload: Any) -> list[str]:
    """Извлечь уникальные appRoleName из ответа IDM."""
    if not isinstance(payload, list):
        logger.warning("IDM roles: ожидался массив, получено {}", type(payload).__name__)
        return []

    roles: list[str] = []
    seen: set[str] = set()
    for item in payload:
        if not isinstance(item, dict):
            continue
        name = item.get("appRoleName")
        if not isinstance(name, str):
            continue
        trimmed = name.strip()
        if not trimmed or trimmed in seen:
            continue
        seen.add(trimmed)
        roles.append(trimmed)
    return roles


async def fetch_app_role_names(hash_snils: str) -> list[str]:
    """Запросить appRoleName пользователя по hashSnils из IDM."""
    trimmed = hash_snils.strip()
    if not trimmed:
        return []

    url = _idm_user_roles_url(trimmed)
    client = get_idm_client()
    try:
        response = await client.get(url)
    except httpx.RequestError as exc:
        _raise_unavailable(exc, url=url)

    if response.status_code >= 500:
        _raise_unavailable(
            RuntimeError(f"HTTP {response.status_code}"),
            url=url,
        )

    if response.status_code != 200:
        logger.warning(
            "IDM roles: HTTP {} для hashSnils={}",
            response.status_code,
            trimmed,
        )
        return []

    try:
        payload = response.json() if response.content else None
    except ValueError as exc:
        _raise_unavailable(exc, url=url)

    return _parse_app_role_names(payload)
