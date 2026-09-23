from __future__ import annotations
from sqlalchemy import delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession
from models.branch import branch_test_objects_association
from models.test_object import TestObject
from repositories.base import execute_scalars_all, filter_not_deleted


async def replace_branch_test_objects(
    db: AsyncSession,
    branch_id: int,
    test_object_ids: list[int],
) -> None:
    """Заменить набор объектов испытаний филиала."""
    await db.execute(
        delete(branch_test_objects_association).where(branch_test_objects_association.c.branch_id == branch_id)
    )
    unique_ids = sorted(set(test_object_ids))
    if not unique_ids:
        return
    await db.execute(
        insert(branch_test_objects_association).values(
            [{"branch_id": branch_id, "test_object_id": item_id} for item_id in unique_ids]
        )
    )


async def delete_branch_test_object_links(db: AsyncSession, branch_id: int) -> None:
    """Удалить все привязки объектов испытаний к филиалу."""
    await db.execute(
        delete(branch_test_objects_association).where(branch_test_objects_association.c.branch_id == branch_id)
    )


async def delete_test_object_branch_links(db: AsyncSession, test_object_id: int) -> None:
    """Удалить все привязки филиалов к объекту испытаний."""
    await db.execute(
        delete(branch_test_objects_association).where(
            branch_test_objects_association.c.test_object_id == test_object_id
        )
    )


async def get_branch_ids_linked_to_test_object(db: AsyncSession, test_object_id: int) -> list[int]:
    """Вернуть id филиалов, привязанных к объекту испытаний."""
    return list(
        await execute_scalars_all(
            db,
            select(branch_test_objects_association.c.branch_id).where(
                branch_test_objects_association.c.test_object_id == test_object_id
            ),
        )
    )


async def delete_test_object_branch_links_for_branches(
    db: AsyncSession,
    test_object_id: int,
    branch_ids: list[int],
) -> None:
    """Удалить привязки объекта испытаний к указанным филиалам."""
    if not branch_ids:
        return
    await db.execute(
        delete(branch_test_objects_association).where(
            branch_test_objects_association.c.test_object_id == test_object_id,
            branch_test_objects_association.c.branch_id.in_(branch_ids),
        )
    )


async def get_test_objects_linked_to_branch(
    db: AsyncSession,
    branch_id: int,
) -> list[TestObject]:
    """Вернуть активные объекты испытаний, привязанные к филиалу."""
    query = (
        filter_not_deleted(select(TestObject), TestObject.deleted_at)
        .join(
            branch_test_objects_association,
            branch_test_objects_association.c.test_object_id == TestObject.id,
        )
        .where(branch_test_objects_association.c.branch_id == branch_id)
        .order_by(TestObject.name.asc())
    )
    return list(await execute_scalars_all(db, query))
