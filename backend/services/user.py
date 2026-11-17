from __future__ import annotations
from schemas.user import UserResponse


def build_user_response_from_token(decoded_token: dict) -> UserResponse:
    """Собрать UserResponse из claims BFF-сессии."""
    return UserResponse(
        full_name=decoded_token.get("fullName"),
        ad_login=decoded_token.get("preferred_username"),
        hsnils=decoded_token.get("hashSnils"),
        is_staff=False,
    )
