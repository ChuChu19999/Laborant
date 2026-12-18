from __future__ import annotations
from utils.current_user import set_current_user


def get_user_roles(decoded_token: dict) -> list[str]:
    """Извлечь роли из claims сессии (DEV: access_groups.appRoleName)."""
    access_groups = decoded_token.get("access_groups", [])
    if not isinstance(access_groups, list):
        return []

    roles: list[str] = []
    for group in access_groups:
        if isinstance(group, dict):
            app_role_name = group.get("appRoleName")
            if isinstance(app_role_name, str) and app_role_name.strip():
                roles.append(app_role_name.strip())
    return roles


def is_admin_role(role_name: str) -> bool:
    """Проверить, что имя роли ровно admin (без подстрок вроде NotAdmin)."""
    return role_name.strip().lower() == "admin"


def is_admin_user(decoded_token: dict) -> bool:
    """Проверить admin по ролям в claims (только DEV-сессия)."""
    return any(is_admin_role(role) for role in get_user_roles(decoded_token))


def apply_user_context(decoded_token: dict) -> dict:
    """Записать fullName/hashSnils в contextvars для ORM-аудита."""
    full_name = decoded_token.get("fullName") or ""
    hsnils = decoded_token.get("hashSnils") or ""
    if full_name and hsnils:
        set_current_user(full_name, hsnils)
    return decoded_token
