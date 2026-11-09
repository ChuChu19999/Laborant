from __future__ import annotations
import pendulum
from sqlalchemy import ColumnElement, cast, func, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from models.nd_norm import NdNorm
from repositories.base import (
    add_and_flush,
    execute_scalar_one_or_none,
    execute_scalars_all,
    filter_not_deleted,
    filter_not_deleted_unless,
)
from utils.filters import add_date_range_filter
from utils.pagination import apply_pagination, get_total_count
from utils.sorting import build_order_by


def _build_nd_norm_conditions(
    *,
    laboratory_id: int | None = None,
    department_id: int | None = None,
    search: str | None = None,
    test_object: str | None = None,
    test_objects: list[str] | None = None,
    created_at_from: pendulum.DateTime | None = None,
    created_at_to: pendulum.DateTime | None = None,
) -> list[ColumnElement[bool]]:
    """Собрать условия фильтрации норм НД."""
    conditions: list[ColumnElement[bool]] = []
    if laboratory_id:
        conditions.append(NdNorm.laboratory_id == laboratory_id)
    if department_id:
        conditions.append(NdNorm.department_id == department_id)
    if search:
        conditions.append(NdNorm.name.ilike(f"%{search}%"))
    if test_objects:
        conditions.append(NdNorm.test_object.in_(test_objects))
    elif test_object:
        conditions.append(NdNorm.test_object == test_object)
    add_date_range_filter(conditions, created_at_from, created_at_to, NdNorm.created_at)
    return conditions


async def get_nd_norm_by_id(
    db: AsyncSession,
    nd_norm_id: int,
    include_deleted: bool = False,
) -> NdNorm | None:
    """Получить норму НД по ID."""
    query = (
        select(NdNorm)
        .where(NdNorm.id == nd_norm_id)
        .options(selectinload(NdNorm.laboratory), selectinload(NdNorm.department))
    )
    query = filter_not_deleted_unless(query, NdNorm.deleted_at, include_deleted)
    return await execute_scalar_one_or_none(db, query)


async def get_nd_norms(
    db: AsyncSession,
    laboratory_id: int | None = None,
    department_id: int | None = None,
    page: int | None = None,
    page_size: int | None = None,
    search: str | None = None,
    test_object: str | None = None,
    test_objects: list[str] | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
    created_at_from: pendulum.DateTime | None = None,
    created_at_to: pendulum.DateTime | None = None,
) -> tuple[list[NdNorm], int]:
    """Получить список норм НД."""
    query = filter_not_deleted(select(NdNorm), NdNorm.deleted_at).options(
        selectinload(NdNorm.laboratory), selectinload(NdNorm.department)
    )

    conditions = _build_nd_norm_conditions(
        laboratory_id=laboratory_id,
        department_id=department_id,
        search=search,
        test_object=test_object,
        test_objects=test_objects,
        created_at_from=created_at_from,
        created_at_to=created_at_to,
    )
    if conditions:
        query = query.where(*conditions)

    sort_mapping = {
        "name": NdNorm.name,
        "test_object": NdNorm.test_object,
        "created_at": NdNorm.created_at,
        "updated_at": NdNorm.updated_at,
    }
    order_by = build_order_by(sort_by, sort_order, sort_mapping, NdNorm.name)
    query = query.order_by(order_by)

    count_query = filter_not_deleted(
        select(func.count()).select_from(NdNorm),
        NdNorm.deleted_at,
    )
    if conditions:
        count_query = count_query.where(*conditions)

    total = await get_total_count(db, count_query)

    if page is not None and page_size is not None:
        query = apply_pagination(query, page, page_size)

    items = await execute_scalars_all(db, query)
    return items, total


async def get_nd_norms_by_method_id(db: AsyncSession, method_id: int) -> list[NdNorm]:
    """Вернуть активные нормы НД, в method_data которых есть указанный method_id."""
    query = (
        filter_not_deleted(select(NdNorm), NdNorm.deleted_at)
        .where(cast(NdNorm.method_data, JSONB).contains([{"method_id": method_id}]))
        .options(selectinload(NdNorm.laboratory), selectinload(NdNorm.department))
    )
    return await execute_scalars_all(db, query)


async def add_nd_norm(db: AsyncSession, nd_norm: NdNorm) -> NdNorm:
    """Добавить норму НД."""
    await add_and_flush(db, nd_norm)
    return nd_norm
