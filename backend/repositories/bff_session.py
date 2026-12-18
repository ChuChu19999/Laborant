from __future__ import annotations
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from models.bff_session import BffSession
from repositories.base import execute_scalar_one_or_none


async def get_bff_session_by_id(db: AsyncSession, session_id: str) -> BffSession | None:
    """Вернуть BFF-сессию по id без блокировки."""
    query = select(BffSession).where(BffSession.id == session_id)
    return await execute_scalar_one_or_none(db, query)


async def get_bff_session_by_id_for_update(db: AsyncSession, session_id: str) -> BffSession | None:
    """Вернуть BFF-сессию по id с блокировкой строки (SELECT FOR UPDATE)."""
    query = select(BffSession).where(BffSession.id == session_id).with_for_update()
    return await execute_scalar_one_or_none(db, query)


async def add_bff_session(db: AsyncSession, session: BffSession) -> BffSession:
    """Добавить строку BFF-сессии и сбросить в БД."""
    db.add(session)
    await db.flush()
    return session


async def delete_bff_session_by_id(db: AsyncSession, session_id: str) -> None:
    """Удалить BFF-сессию по id."""
    await db.execute(delete(BffSession).where(BffSession.id == session_id))
    await db.flush()


async def delete_other_bff_sessions_by_username(
    db: AsyncSession,
    *,
    username: str,
    keep_session_id: str,
) -> list[str | None]:
    """Удалить прочие сессии пользователя; вернуть их refresh_token_enc для revoke."""
    query = select(BffSession.id, BffSession.refresh_token_enc).where(
        BffSession.username == username,
        BffSession.id != keep_session_id,
    )
    rows = (await db.execute(query)).all()
    if not rows:
        return []
    ids = [row[0] for row in rows]
    encrypted = [row[1] for row in rows]
    await db.execute(delete(BffSession).where(BffSession.id.in_(ids)))
    await db.flush()
    return encrypted


async def delete_expired_bff_sessions(
    db: AsyncSession,
    *,
    now_ts: int,
    idle_before_ts: int | None = None,
    limit: int = 200,
) -> list[str | None]:
    """Удалить просроченные / idle BFF-сессии; вернуть refresh_token_enc для revoke в IdP."""
    conditions = [BffSession.session_expires_at < now_ts]
    if idle_before_ts is not None:
        conditions.append(
            (BffSession.last_seen_at.is_not(None)) & (BffSession.last_seen_at < idle_before_ts),
        )
    query = select(BffSession.id, BffSession.refresh_token_enc).where(or_(*conditions)).limit(limit)
    rows = (await db.execute(query)).all()
    if not rows:
        return []
    ids = [row[0] for row in rows]
    encrypted = [row[1] for row in rows]
    await db.execute(delete(BffSession).where(BffSession.id.in_(ids)))
    await db.flush()
    return encrypted
