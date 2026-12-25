from __future__ import annotations
from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from models.branch import branch_test_objects_association
from models.test_object import TestObject
from repositories.base import (
    add_and_flush,
    execute_exists,
    execute_scalar_one_or_none,
    execute_scalars_all,
    filter_not_deleted,
    filter_not_deleted_unless,
    refresh_entity,
)
from utils.pagination import apply_pagination, get_total_count
from utils.sorting import build_order_by
from utils.test_object_visibility_sql import build_test_object_visibility_sql_predicate


async def get_test_object_tags(db: AsyncSession) -> set[str]:
    """Получить теги из справочника объектов испытаний."""
    tags = await execute_scalars_all(
        db,
        filter_not_deleted(select(TestObject.tag), TestObject.deleted_at).distinct(),
    )
    return {tag for tag in tags if tag}


async def get_test_object_by_id(
    db: AsyncSession,
    test_object_id: int,
    include_deleted: bool = False,
) -> TestObject | None:
    """Получить объект испытаний по ID."""
    query = select(TestObject).where(TestObject.id == test_object_id)
    query = filter_not_deleted_unless(query, TestObject.deleted_at, include_deleted)
    return await execute_scalar_one_or_none(db, query)


async def get_test_objects(
    db: AsyncSession,
    search: str | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
    page: int | None = None,
    page_size: int | None = None,
    laboratory_id: int | None = None,
    department_id: int | None = None,
    *,
    apply_visibility_filter: bool = False,
    branch_id: int | None = None,
) -> tuple[list[TestObject], int]:
    """Получить список объектов испытаний из справочника."""
    query = filter_not_deleted(select(TestObject), TestObject.deleted_at)
    conditions: list[ColumnElement[bool]] = []

    if search:
        conditions.append(
            or_(
                TestObject.name.ilike(f"%{search}%"),
                TestObject.tag.ilike(f"%{search}%"),
            )
        )

    if apply_visibility_filter:
        conditions.append(build_test_object_visibility_sql_predicate(laboratory_id, department_id))

    if branch_id is not None:
        query = query.join(
            branch_test_objects_association,
            branch_test_objects_association.c.test_object_id == TestObject.id,
        ).where(branch_test_objects_association.c.branch_id == branch_id)

    if conditions:
        query = query.where(*conditions)

    sort_mapping = {
        "name": TestObject.name,
        "tag": TestObject.tag,
        "created_at": TestObject.created_at,
        "updated_at": TestObject.updated_at,
    }
    order_by = build_order_by(
        sort_by,
        sort_order,
        sort_mapping,
        TestObject.id,
        default_order="asc",
    )
    query = query.order_by(order_by)

    count_query = filter_not_deleted(
        select(func.count()).select_from(TestObject),
        TestObject.deleted_at,
    )
    if branch_id is not None:
        count_query = count_query.join(
            branch_test_objects_association,
            branch_test_objects_association.c.test_object_id == TestObject.id,
        ).where(branch_test_objects_association.c.branch_id == branch_id)
    if conditions:
        count_query = count_query.where(*conditions)
    total = await get_total_count(db, count_query)

    if page is not None and page_size is not None:
        query = apply_pagination(query, page, page_size)

    items = await execute_scalars_all(db, query)
    return items, total


async def exists_test_object_by_name(
    db: AsyncSession,
    name: str,
    exclude_id: int | None = None,
) -> bool:
    """Проверить существование объекта испытаний с таким наименованием."""
    query = filter_not_deleted(
        select(TestObject.id).where(func.lower(TestObject.name) == name.lower()),
        TestObject.deleted_at,
    )
    if exclude_id is not None:
        query = query.where(TestObject.id != exclude_id)
    return await execute_exists(db, query)


async def exists_test_object_by_tag(
    db: AsyncSession,
    tag: str,
    exclude_id: int | None = None,
) -> bool:
    """Проверить существование живого объекта испытаний с таким тегом."""
    query = filter_not_deleted(
        select(TestObject.id).where(func.lower(TestObject.tag) == tag.lower()),
        TestObject.deleted_at,
    )
    if exclude_id is not None:
        query = query.where(TestObject.id != exclude_id)
    return await execute_exists(db, query)


async def get_deleted_test_objects_by_name_or_tag(
    db: AsyncSession,
    *,
    name: str | None = None,
    tag: str | None = None,
    exclude_id: int | None = None,
) -> list[TestObject]:
    """Вернуть удалённые объекты испытаний с тем же именем или тегом."""
    conditions = [TestObject.deleted_at.is_not(None)]
    name_or_tag = []
    if name:
        name_or_tag.append(func.lower(TestObject.name) == name.lower())
    if tag:
        name_or_tag.append(func.lower(TestObject.tag) == tag.lower())
    if not name_or_tag:
        return []
    query = select(TestObject).where(*conditions, or_(*name_or_tag))
    if exclude_id is not None:
        query = query.where(TestObject.id != exclude_id)
    return list(await execute_scalars_all(db, query))


async def resolve_tag_by_id(
    db: AsyncSession,
    test_object_id: int,
) -> str | None:
    """Найти тег объекта испытаний по ID, включая удалённые записи."""
    query = select(TestObject.tag).where(TestObject.id == test_object_id).limit(1)
    return await execute_scalar_one_or_none(db, query)


async def get_test_objects_by_ids(
    db: AsyncSession,
    test_object_ids: list[int],
    include_deleted: bool = False,
) -> list[TestObject]:
    """Вернуть объекты испытаний по списку id."""
    if not test_object_ids:
        return []
    query = select(TestObject).where(TestObject.id.in_(test_object_ids))
    query = filter_not_deleted_unless(query, TestObject.deleted_at, include_deleted)
    return list(await execute_scalars_all(db, query))


async def add_test_object(db: AsyncSession, item: TestObject) -> TestObject:
    """Добавить объект испытаний.

    Refresh после INSERT: подтянуть created_at и updated_at, которые выставляет БД.
    """
    await add_and_flush(db, item)
    await refresh_entity(db, item)
    return item
