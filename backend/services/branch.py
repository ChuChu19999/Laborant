from __future__ import annotations
from sqlalchemy.ext.asyncio import AsyncSession
from core.exceptions import DomainValidationError, NotFoundError
from models.branch import Branch
from repositories import (
    branch as branch_repo,
    branch_test_object as branch_test_object_repo,
    test_object as test_object_repo,
)
from repositories.base import flush_entity
from schemas.branch import (
    BranchCreate,
    BranchTestObjectItem,
    BranchTestObjectsResponse,
    BranchTestObjectsUpdate,
    BranchUpdate,
)
from services.department import require_department_by_id
from services.laboratory import require_laboratory_by_id
from utils.visibility_scope import is_visible_in_scope


async def get_branch_by_id(
    db: AsyncSession,
    branch_id: int,
    include_deleted: bool = False,
    *,
    load_sampling_locations: bool = False,
) -> Branch | None:
    """Получить филиал по ID."""
    return await branch_repo.get_branch_by_id(
        db,
        branch_id,
        include_deleted,
        load_sampling_locations=load_sampling_locations,
    )


async def require_branch_by_id(
    db: AsyncSession,
    branch_id: int,
    include_deleted: bool = False,
    *,
    load_sampling_locations: bool = False,
) -> Branch:
    """Вернуть филиал по ID, иначе вызвать NotFoundError."""
    branch = await get_branch_by_id(
        db,
        branch_id,
        include_deleted,
        load_sampling_locations=load_sampling_locations,
    )
    if not branch:
        raise NotFoundError("Филиал не найден")
    return branch


async def get_branches(
    db: AsyncSession,
    laboratory_id: int | None = None,
    department_id: int | None = None,
    search: str | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
) -> list[Branch]:
    """Получить список филиалов."""
    return await branch_repo.get_branches(db, laboratory_id, department_id, search, sort_by, sort_order)


async def _validate_and_set_branch_test_objects(
    db: AsyncSession,
    branch: Branch,
    test_object_ids: list[int],
) -> None:
    """Проверить видимость объектов в scope филиала и заменить привязки."""
    unique_ids = sorted(set(test_object_ids))
    if not unique_ids:
        await branch_test_object_repo.replace_branch_test_objects(db, branch.id, [])
        return

    items = await test_object_repo.get_test_objects_by_ids(db, unique_ids)
    found_ids = {item.id for item in items}
    missing = [item_id for item_id in unique_ids if item_id not in found_ids]
    if missing:
        raise DomainValidationError(f"Объекты испытаний не найдены: {', '.join(map(str, missing))}")

    invalid = [
        item.name
        for item in items
        if not is_visible_in_scope(item.visibility_scope, branch.laboratory_id, branch.department_id)
    ]
    if invalid:
        raise DomainValidationError("Объекты испытаний недоступны в области видимости филиала: " + ", ".join(invalid))

    await branch_test_object_repo.replace_branch_test_objects(db, branch.id, unique_ids)


async def create_branch(db: AsyncSession, branch_data: BranchCreate) -> Branch:
    """Создать филиал и привязать выбранные объекты испытаний."""
    await require_laboratory_by_id(db, branch_data.laboratory_id, include_deleted=True)

    if branch_data.department_id is not None:
        department = await require_department_by_id(db, branch_data.department_id, include_deleted=True)
        if department.laboratory_id != branch_data.laboratory_id:
            raise DomainValidationError("Подразделение должно принадлежать выбранной лаборатории")

    branch = Branch(
        name=branch_data.name,
        phone=branch_data.phone,
        note=branch_data.note,
        customer_activity_place=branch_data.customer_activity_place,
        laboratory_id=branch_data.laboratory_id,
        department_id=branch_data.department_id,
    )
    await branch_repo.add_branch(db, branch)
    await _validate_and_set_branch_test_objects(db, branch, branch_data.test_object_ids)
    await flush_entity(db)
    return await require_branch_by_id(db, branch.id)


async def update_branch(db: AsyncSession, branch: Branch, branch_data: BranchUpdate) -> Branch:
    """Обновить филиал."""
    update_data = branch_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(branch, key, value)

    await flush_entity(db)
    return await require_branch_by_id(db, branch.id)


async def get_branch_test_objects(db: AsyncSession, branch: Branch) -> BranchTestObjectsResponse:
    """Вернуть привязки объектов испытаний филиала."""
    linked_items = await branch_test_object_repo.get_test_objects_linked_to_branch(db, branch.id)
    return BranchTestObjectsResponse(
        items=[BranchTestObjectItem(id=item.id, name=item.name) for item in linked_items],
    )


async def replace_branch_test_objects(
    db: AsyncSession,
    branch: Branch,
    data: BranchTestObjectsUpdate,
) -> BranchTestObjectsResponse:
    """Заменить привязки объектов испытаний у филиала."""
    await _validate_and_set_branch_test_objects(db, branch, data.test_object_ids)
    await flush_entity(db)
    return await get_branch_test_objects(db, branch)


async def delete_branch(db: AsyncSession, branch: Branch) -> None:
    """Мягко удалить филиал вместе с активными местами отбора проб."""
    await branch_test_object_repo.delete_branch_test_object_links(db, branch.id)
    for sampling_location in branch.sampling_locations:
        if sampling_location.deleted_at is None:
            sampling_location.soft_delete()

    branch.soft_delete()
    await flush_entity(db)


async def delete_branch_by_id(
    db: AsyncSession,
    branch_id: int,
    *,
    branch: Branch | None = None,
) -> None:
    """Мягко удалить филиал по ID вместе с активными местами отбора проб."""
    if branch is None:
        branch = await require_branch_by_id(db, branch_id, load_sampling_locations=True)
    await delete_branch(db, branch)
