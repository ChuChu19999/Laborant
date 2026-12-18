from __future__ import annotations
import asyncio
import base64
from dataclasses import dataclass
import hashlib
import time
from typing import Any, Literal
import uuid
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.ext.asyncio import AsyncSession
from core.config import settings
from core.database import run_isolated
from core.logger import logger
from core.oidc_client import (
    OidcRefreshRejectedError,
    OidcRefreshSoftRejectedError,
    OidcRefreshTransientError,
    refresh_access_token,
    revoke_refresh_token,
)
from models.bff_session import BffSession
from repositories import bff_session as bff_session_repo

# Начать silent refresh за N секунд до exp access-токена IdP.
_ACCESS_SKEW_SECONDS = 60
# При временном сбое Keycloak не сносить сессию — короткий grace и повтор позже.
_ACCESS_REFRESH_GRACE_SECONDS = 90
_ACCESS_REFRESH_RETRY_SECONDS = 0.75
# Soft-reject (User disabled и т.п.): retry, один grace, затем снос.
_ACCESS_SOFT_REJECT_RETRY_SECONDS = 1.0
_ACCESS_SOFT_REJECT_EXTRA_ATTEMPTS = 2
_ACCESS_SOFT_REJECT_GRACE_SECONDS = 120
# Маркер в oidc_state: soft-grace уже выдан; повторный soft-reject → снос сессии.
_SOFT_REFRESH_GRACE_MARKER = "__bff_soft_refresh_grace__"
# Параллельный /callback: ждать, пока сосед обмещает code (не слать code в Keycloak повторно).
_OIDC_CLAIM_WAIT_SECONDS = 35.0
_OIDC_CLAIM_POLL_SECONDS = 0.25
# Не писать last_seen_at на каждый запрос — раз в N секунд достаточно для idle.
_LAST_SEEN_WRITE_MIN_SECONDS = 60
_USER_AGENT_MAX_LEN = 512

OidcClaimStatus = Literal[
    "claimed",
    "already_authenticated",
    "in_progress",
    "missing",
    "invalid_state",
    "timeout",
]


@dataclass(frozen=True, slots=True)
class OidcClaimResult:
    """Итог захвата pending OIDC перед обменом authorization code."""

    status: OidcClaimStatus
    return_to: str | None = None


def _fernet() -> Fernet:
    digest = hashlib.sha256(settings.SESSION_SECRET.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def _encrypt_refresh_token(refresh_token: str) -> str | None:
    """Зашифровать refresh_token для БД."""
    try:
        return _fernet().encrypt(refresh_token.encode("utf-8")).decode("ascii")
    except (ValueError, TypeError, OSError):
        logger.exception("Не удалось зашифровать refresh_token")
        return None


def _decrypt_refresh_token(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        return _fernet().decrypt(raw.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, TypeError):
        logger.warning("Не удалось расшифровать refresh_token из BFF-сессии")
        return None


def _parse_expires_in(raw: object, *, default: int = 300) -> int:
    if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    return value if value > 0 else default


def _session_deadline_ts() -> int:
    return int(time.time()) + int(settings.SESSION_MAX_AGE_SECONDS)


def _access_still_valid(expires_at: int | None) -> bool:
    if expires_at is None:
        return False
    return time.time() + _ACCESS_SKEW_SECONDS < float(expires_at)


def normalize_user_agent(raw: str | None) -> str | None:
    """Нормализовать User-Agent для хранения и сравнения."""
    if not raw:
        return None
    trimmed = " ".join(raw.split())
    if not trimmed:
        return None
    return trimmed[:_USER_AGENT_MAX_LEN]


def _idle_deadline_ts(now_ts: int | None = None) -> int:
    now = int(time.time()) if now_ts is None else now_ts
    return now - int(settings.SESSION_IDLE_SECONDS)


def _is_idle(row: BffSession, *, now_ts: int) -> bool:
    if row.last_seen_at is None:
        return False
    return row.last_seen_at < _idle_deadline_ts(now_ts)


def _user_agent_mismatch(row: BffSession, request_ua: str | None) -> bool:
    stored = normalize_user_agent(row.user_agent)
    current = normalize_user_agent(request_ua)
    if stored is None or current is None:
        return False
    return stored != current


def _claims_from_row(row: BffSession) -> dict[str, Any] | None:
    claims = row.user_claims
    if not isinstance(claims, dict):
        return None
    username = claims.get("preferred_username")
    if not isinstance(username, str) or not username.strip():
        return None
    return claims


async def _revoke_encrypted_refresh(encrypted: str | None) -> None:
    refresh = _decrypt_refresh_token(encrypted)
    if refresh:
        await revoke_refresh_token(refresh)


async def destroy_session(session_id: str | None, *, revoke: bool) -> None:
    """Удалить серверную сессию по id; при revoke=True отозвать refresh в Keycloak."""
    if not session_id:
        return

    async def _op(db: AsyncSession) -> str | None:
        row = await bff_session_repo.get_bff_session_by_id(db, session_id)
        if row is None:
            return None
        encrypted = row.refresh_token_enc
        await bff_session_repo.delete_bff_session_by_id(db, session_id)
        return encrypted

    encrypted = await run_isolated(_op)
    if revoke:
        await _revoke_encrypted_refresh(encrypted)


async def cleanup_expired_sessions(*, limit: int = 200) -> int:
    """Удалить просроченные/idle строки bff_sessions и отозвать их refresh в IdP.

    Чистит pending без callback, истёкшие auth-сессии и сессии без активности
    дольше SESSION_IDLE_SECONDS.
    """
    now_ts = int(time.time())

    async def _op(db: AsyncSession) -> list[str | None]:
        return await bff_session_repo.delete_expired_bff_sessions(
            db,
            now_ts=now_ts,
            idle_before_ts=_idle_deadline_ts(now_ts),
            limit=limit,
        )

    encrypted_list = await run_isolated(_op)
    for encrypted in encrypted_list:
        if encrypted:
            await _revoke_encrypted_refresh(encrypted)
    removed = len(encrypted_list)
    if removed:
        logger.info("BFF GC: удалено просроченных/idle сессий: {}", removed)
    return removed


async def begin_oidc_login(*, previous_session_id: str | None, state: str, return_to: str) -> str:
    """Создать pending-сессию; старую отозвать. Вернуть новый session id."""
    await cleanup_expired_sessions()
    await destroy_session(previous_session_id, revoke=True)

    session_id = str(uuid.uuid4())

    async def _op(db: AsyncSession) -> None:
        row = BffSession(
            id=session_id,
            oidc_state=state,
            return_to=return_to,
            session_expires_at=_session_deadline_ts(),
        )
        await bff_session_repo.add_bff_session(db, row)

    await run_isolated(_op)
    return session_id


async def claim_pending_oidc(session_id: str | None, *, state: str) -> OidcClaimResult:
    """Захватить pending OIDC под FOR UPDATE или дождаться соседнего callback.

    Authorization code одноразовый: повторный обмен в Keycloak убивает сессию,
    выданную первым успешным обменом. Поэтому oidc_state снимаем до HTTP к IdP,
    а параллельный запрос ждёт готовую auth-сессию вместо второго exchange.
    """
    if not session_id:
        return OidcClaimResult(status="missing")

    deadline = time.monotonic() + _OIDC_CLAIM_WAIT_SECONDS

    while True:

        async def _op(db: AsyncSession) -> OidcClaimResult:
            row = await bff_session_repo.get_bff_session_by_id_for_update(db, session_id)
            if row is None:
                return OidcClaimResult(status="missing")

            stored_state = row.oidc_state if isinstance(row.oidc_state, str) else None
            stored_return = row.return_to if isinstance(row.return_to, str) else None

            if stored_state:
                if stored_state != state:
                    return OidcClaimResult(status="invalid_state")
                # Снимаем только state до exchange — второй callback не пойдёт в Keycloak.
                # return_to оставляем до establish: параллельный запрос сможет на него уйти.
                row.oidc_state = None
                return OidcClaimResult(status="claimed", return_to=stored_return)

            if _claims_from_row(row) is not None:
                return OidcClaimResult(status="already_authenticated", return_to=stored_return)

            # Сосед уже claim'нул, exchange ещё идёт.
            return OidcClaimResult(status="in_progress")

        result = await run_isolated(_op)
        if result.status != "in_progress":
            return result
        if time.monotonic() >= deadline:
            logger.warning(
                "OIDC callback: таймаут ожидания соседнего обмена code (session_id={})",
                session_id,
            )
            return OidcClaimResult(status="timeout")
        await asyncio.sleep(_OIDC_CLAIM_POLL_SECONDS)


async def get_authenticated_return_to(session_id: str | None) -> str | None:
    """Вернуть return_to, если сессия уже с claims (параллельный callback успел)."""
    if not session_id:
        return None

    async def _op(db: AsyncSession) -> str | None:
        row = await bff_session_repo.get_bff_session_by_id(db, session_id)
        if row is None or _claims_from_row(row) is None:
            return None
        return row.return_to if isinstance(row.return_to, str) else ""

    return await run_isolated(_op)


async def establish_authenticated_session(
    session_id: str | None,
    *,
    user: dict[str, Any],
    expires_in: int | None = None,
    refresh_token: str | None = None,
    user_agent: str | None = None,
) -> str:
    """Записать auth в серверную сессию; одна живая сессия на username; вернуть id для cookie."""
    sid = session_id or str(uuid.uuid4())

    username = str(user.get("preferred_username") or "").strip() or None
    now_ts = int(time.time())
    access_expires_at: int | None = None
    if expires_in is not None and expires_in > 0:
        access_expires_at = now_ts + int(expires_in)

    encrypted: str | None = None
    if refresh_token:
        encrypted = _encrypt_refresh_token(refresh_token)
    normalized_ua = normalize_user_agent(user_agent)

    async def _op(db: AsyncSession) -> list[str | None]:
        row = await bff_session_repo.get_bff_session_by_id_for_update(db, sid)
        to_revoke: list[str | None] = []
        previous_enc: str | None = None
        if row is None:
            row = BffSession(
                id=sid,
                username=username,
                user_claims=user,
                access_expires_at=access_expires_at,
                refresh_token_enc=encrypted,
                oidc_state=None,
                session_expires_at=_session_deadline_ts(),
                last_seen_at=now_ts,
                user_agent=normalized_ua,
            )
            await bff_session_repo.add_bff_session(db, row)
        else:
            previous_enc = row.refresh_token_enc
            row.username = username
            row.user_claims = user
            row.access_expires_at = access_expires_at
            row.refresh_token_enc = encrypted
            row.oidc_state = None
            # return_to не трогаем: параллельный /callback читает его для редиректа.
            row.session_expires_at = _session_deadline_ts()
            row.last_seen_at = now_ts
            row.user_agent = normalized_ua
        if previous_enc and previous_enc != encrypted:
            to_revoke.append(previous_enc)
        if username:
            to_revoke.extend(
                await bff_session_repo.delete_other_bff_sessions_by_username(
                    db,
                    username=username,
                    keep_session_id=sid,
                )
            )
        return to_revoke

    encrypted_to_revoke = await run_isolated(_op)
    for item in encrypted_to_revoke:
        if item:
            await _revoke_encrypted_refresh(item)
    return sid


async def _refresh_access_token_resilient(
    refresh_token: str,
    *,
    username: str,
) -> dict[str, Any]:
    """Выполнить refresh: soft-reject — доп. попытки с паузой; transient — одна повторная."""
    try:
        return await refresh_access_token(refresh_token)
    except OidcRefreshSoftRejectedError as first_exc:
        last_soft = first_exc
        for attempt in range(1, _ACCESS_SOFT_REJECT_EXTRA_ATTEMPTS + 1):
            logger.warning(
                "BFF silent refresh soft-reject для {} ({}/{}): {} — пауза {:.0f}с",
                username,
                attempt,
                _ACCESS_SOFT_REJECT_EXTRA_ATTEMPTS,
                last_soft,
                _ACCESS_SOFT_REJECT_RETRY_SECONDS,
            )
            await asyncio.sleep(_ACCESS_SOFT_REJECT_RETRY_SECONDS)
            try:
                return await refresh_access_token(refresh_token)
            except OidcRefreshSoftRejectedError as retry_soft:
                last_soft = retry_soft
            except OidcRefreshTransientError:
                raise
            except OidcRefreshRejectedError:
                raise
        raise last_soft from None
    except OidcRefreshTransientError as exc:
        logger.warning(
            "BFF silent refresh временно недоступен для {}: {} — повтор через {:.0f}с",
            username,
            exc,
            _ACCESS_REFRESH_RETRY_SECONDS,
        )
        await asyncio.sleep(_ACCESS_REFRESH_RETRY_SECONDS)
        return await refresh_access_token(refresh_token)


async def _apply_silent_refresh(row: BffSession) -> dict[str, Any] | None:
    """Продлить сессию по refresh; row должен быть под FOR UPDATE."""
    claims = _claims_from_row(row)
    if claims is None:
        return None

    if _access_still_valid(row.access_expires_at):
        return claims

    refresh_token = _decrypt_refresh_token(row.refresh_token_enc)
    if not refresh_token:
        logger.info("BFF access TTL истек без refresh_token — нужен повторный login")
        return None

    username = str(claims.get("preferred_username") or "").strip() or "unknown"
    already_soft_grace = row.oidc_state == _SOFT_REFRESH_GRACE_MARKER
    try:
        tokens = await _refresh_access_token_resilient(refresh_token, username=username)
    except OidcRefreshTransientError as retry_exc:
        # Сеть/5xx: не убиваем сессию из‑за мигания Keycloak.
        logger.warning(
            "BFF silent refresh снова временно недоступен для {}: {} — grace {}s",
            username,
            retry_exc,
            _ACCESS_REFRESH_GRACE_SECONDS,
        )
        row.access_expires_at = int(time.time()) + _ACCESS_REFRESH_GRACE_SECONDS
        return claims
    except OidcRefreshSoftRejectedError as soft_exc:
        if already_soft_grace:
            logger.info(
                "BFF silent refresh soft-reject после grace для {}: {} — сессия сброшена",
                username,
                soft_exc,
            )
            return None
        logger.warning(
            "BFF silent refresh soft-reject для {}: {} — однократный grace {}s",
            username,
            soft_exc,
            _ACCESS_SOFT_REJECT_GRACE_SECONDS,
        )
        row.oidc_state = _SOFT_REFRESH_GRACE_MARKER
        row.access_expires_at = int(time.time()) + _ACCESS_SOFT_REJECT_GRACE_SECONDS
        return claims
    except OidcRefreshRejectedError as exc:
        logger.info("BFF silent refresh отклонен IdP: {} — сессия сброшена", exc)
        return None

    access_token = tokens.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        logger.info("BFF silent refresh без access_token — сессия сброшена")
        return None

    new_refresh = tokens.get("refresh_token")
    next_refresh = new_refresh if isinstance(new_refresh, str) and new_refresh else refresh_token
    new_encrypted = _encrypt_refresh_token(next_refresh)
    if not new_encrypted:
        logger.warning("Не удалось зашифровать новый refresh — сессия сброшена")
        return None

    row.access_expires_at = int(time.time()) + _parse_expires_in(tokens.get("expires_in"))
    row.refresh_token_enc = new_encrypted
    row.oidc_state = None
    row.session_expires_at = _session_deadline_ts()
    logger.info("BFF silent refresh успешен для {}", username)
    return claims


async def resolve_session_user(
    session_id: str | None,
    *,
    user_agent: str | None = None,
) -> tuple[dict[str, Any] | None, bool]:
    """Вернуть (claims | None, clear_cookie).

    clear_cookie=True — cookie нужно сбросить (сессии больше нет).
    Проверяет абсолютный TTL, idle и совпадение User-Agent.
    При продлении строка блокируется SELECT FOR UPDATE на время запроса к Keycloak.
    """
    if not session_id:
        return None, False

    now = int(time.time())
    request_ua = normalize_user_agent(user_agent)

    async def _read(
        db: AsyncSession,
    ) -> tuple[str, dict[str, Any] | None, str | None]:
        row = await bff_session_repo.get_bff_session_by_id(db, session_id)
        if row is None:
            return "expired", None, None
        if row.session_expires_at < now or _is_idle(row, now_ts=now):
            encrypted = row.refresh_token_enc
            await bff_session_repo.delete_bff_session_by_id(db, session_id)
            return "expired", None, encrypted
        if _user_agent_mismatch(row, request_ua):
            logger.info("BFF session UA mismatch — сессия сброшена")
            encrypted = row.refresh_token_enc
            await bff_session_repo.delete_bff_session_by_id(db, session_id)
            return "expired", None, encrypted
        claims = _claims_from_row(row)
        if claims is None:
            return "pending", None, None
        # Legacy-строки без UA: привязать при первом успешном запросе.
        if row.user_agent is None and request_ua is not None:
            row.user_agent = request_ua
        if row.last_seen_at is None or now - int(row.last_seen_at) >= _LAST_SEEN_WRITE_MIN_SECONDS:
            row.last_seen_at = now
        if row.access_expires_at is None or _access_still_valid(row.access_expires_at):
            return "ok", claims, None
        return "need_refresh", claims, None

    status, claims, encrypted_to_revoke = await run_isolated(_read)
    if status == "expired":
        if encrypted_to_revoke:
            await _revoke_encrypted_refresh(encrypted_to_revoke)
        return None, True
    if status == "pending":
        return None, False
    if status == "ok":
        return claims, False

    async def _refresh(db: AsyncSession) -> tuple[dict[str, Any] | None, str | None, bool]:
        row = await bff_session_repo.get_bff_session_by_id_for_update(db, session_id)
        now_locked = int(time.time())
        if row is None or row.session_expires_at < now_locked or _is_idle(row, now_ts=now_locked):
            return None, None, True
        if _user_agent_mismatch(row, request_ua):
            encrypted = row.refresh_token_enc
            await bff_session_repo.delete_bff_session_by_id(db, session_id)
            return None, encrypted, True
        still_valid_claims = _claims_from_row(row)
        if still_valid_claims is not None and (
            row.access_expires_at is None or _access_still_valid(row.access_expires_at)
        ):
            if row.user_agent is None and request_ua is not None:
                row.user_agent = request_ua
            row.last_seen_at = now_locked
            return still_valid_claims, None, False
        refreshed = await _apply_silent_refresh(row)
        if refreshed is None:
            encrypted = row.refresh_token_enc
            await bff_session_repo.delete_bff_session_by_id(db, session_id)
            return None, encrypted, True
        if row.user_agent is None and request_ua is not None:
            row.user_agent = request_ua
        row.last_seen_at = now_locked
        return refreshed, None, False

    refreshed, encrypted_to_revoke, clear_cookie = await run_isolated(_refresh)
    if encrypted_to_revoke:
        await _revoke_encrypted_refresh(encrypted_to_revoke)
    return refreshed, clear_cookie
