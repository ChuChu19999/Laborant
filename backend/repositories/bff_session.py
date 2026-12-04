from __future__ import annotations
from sqlalchemy import delete, select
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
