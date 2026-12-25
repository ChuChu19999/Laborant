from __future__ import annotations
from typing import Literal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value
from core.exceptions import ConflictError, DomainValidationError, NotFoundError
from models.test_object import TestObject
from repositories import (
    branch as branch_repo,
    branch_test_object as branch_test_object_repo,
    nd_norm as nd_norm_repo,
    research as research_repo,
    sample as sample_repo,
    test_object as test_object_repo,
)
from repositories.base import flush_entity, refresh_entity
from schemas.test_object import (
    TestObjectCreate,
    TestObjectResponse,
    TestObjectSelectItem,
    TestObjectUpdate,
)
from services.visibility import (
    apply_visibility_scope_labels,
    enrich_visibility_scope_labels,
    load_lab_dept_name_maps,
    validate_visibility_scope_ids,
    visibility_scope_to_dict,
)
from utils.visibility_scope import is_visible_in_scope, normalize_visibility_scope

RESERVED_IDENTITY_MESSAGE = (
    "Такое наименование или тег уже были у объекта, который используется в старых пробах. Укажите другие значения."
)
IDENTITY_LOCKED_MESSAGE = "Наименование и тег нельзя изменить: объект уже используется в пробах, нормах НД или методах."


async def _attach_visibility_scope_labels(db: AsyncSession, item: TestObject) -> TestObject:
    """Добавить названия лабораторий и подразделений в область видимости без пометки ORM изменённым."""
    scope = normalize_visibility_scope(item.visibility_scope)
    labels = await enrich_visibility_scope_labels(db, scope)
    set_committed_value(item, "visibility_scope", labels)
    return item


async def _drop_branch_links_outside_visibility(
    db: AsyncSession,
    test_object_id: int,
    visibility_scope: dict,
) -> None:
    """Удалить привязки объекта к филиалам вне новой области видимости.

    Пустой scope означает видимость везде — связи не трогаем.
    """
    normalized = normalize_visibility_scope(visibility_scope)
    if not normalized["laboratory_ids"] and not normalized["department_ids"]:
        return

    linked_branch_ids = await branch_test_object_repo.get_branch_ids_linked_to_test_object(db, test_object_id)
    if not linked_branch_ids:
        return

    branches = await branch_repo.get_branches_by_ids(db, linked_branch_ids, include_deleted=True)
    to_remove = [
        branch.id
        for branch in branches
        if not is_visible_in_scope(normalized, branch.laboratory_id, branch.department_id)
    ]
    await branch_test_object_repo.delete_test_object_branch_links_for_branches(db, test_object_id, to_remove)


async def attach_visibility_scope_labels_batch(db: AsyncSession, items: list[TestObject]) -> list[TestObject]:
    """Добавить названия в области видимости списка одной пакетной загрузкой справочников."""
    scopes = [normalize_visibility_scope(item.visibility_scope) for item in items]
    laboratory_ids = sorted({lab_id for scope in scopes for lab_id in scope["laboratory_ids"]})
    department_ids = sorted({dept_id for scope in scopes for dept_id in scope["department_ids"]})
    lab_names, dept_names = await load_lab_dept_name_maps(db, laboratory_ids, department_ids)
    for item, scope in zip(items, scopes, strict=True):
        set_committed_value(
            item,
            "visibility_scope",
            apply_visibility_scope_labels(scope, lab_names, dept_names),
        )
    return items


async def get_test_object_tags(db: AsyncSession) -> set[str]:
    """Получить теги из справочника объектов испытаний."""
    return await test_object_repo.get_test_object_tags(db)


async def is_test_object_used(db: AsyncSession, item: TestObject) -> bool:
    """Проверить, использовался ли объект в пробах, нормах НД или методах."""
    if await sample_repo.exists_sample_by_test_object_id(db, item.id):
        return True
    if await nd_norm_repo.exists_nd_norm_by_test_object_id(db, item.id):
        return True
    return await research_repo.exists_research_method_by_sample_type_tag(db, item.tag)


async def get_identity_locked_ids(db: AsyncSession, items: list[TestObject]) -> set[int]:
    """Вернуть id использованных объектов испытаний."""
    if not items:
        return set()
    ids = [item.id for item in items]
    used_ids = await sample_repo.get_sample_test_object_ids_in_use(db, ids)
    used_ids.update(await nd_norm_repo.get_nd_norm_test_object_ids_in_use(db, ids))
    method_tags = await research_repo.get_research_method_sample_type_tags(db)
    used_ids.update(item.id for item in items if item.tag in method_tags)
    return used_ids


async def _ensure_reserved_identity_available(
    db: AsyncSession,
    *,
    name: str | None = None,
    tag: str | None = None,
    exclude_id: int | None = None,
) -> None:
    """Запретить имя или тег удалённого использованного объекта."""
    deleted_items = await test_object_repo.get_deleted_test_objects_by_name_or_tag(
        db,
        name=name,
        tag=tag,
        exclude_id=exclude_id,
    )
    for deleted_item in deleted_items:
        if await is_test_object_used(db, deleted_item):
            raise ConflictError(RESERVED_IDENTITY_MESSAGE)


async def validate_research_method_sample_types(
    db: AsyncSession,
    sample_types: list[str],
    allowed_existing_tags: set[str] | None = None,
) -> None:
    """Проверить, что типы проб совпадают с тегами справочника объектов испытаний."""
    if not sample_types:
        raise DomainValidationError("Не указаны объекты испытаний")

    valid_tags = await get_test_object_tags(db)
    if allowed_existing_tags:
        valid_tags = valid_tags | allowed_existing_tags
    if not valid_tags:
        raise DomainValidationError("Справочник объектов испытаний пуст. Сначала добавьте объекты испытаний.")

    invalid = [sample_type for sample_type in sample_types if sample_type not in valid_tags]
    if invalid:
        raise DomainValidationError(
            "Недопустимый объект испытаний: "
            f"{', '.join(invalid)}. "
            "Допустимые теги из справочника объектов испытаний: "
            f"{', '.join(sorted(valid_tags))}"
        )


async def get_test_object_by_id(
    db: AsyncSession,
    test_object_id: int,
    include_deleted: bool = False,
) -> TestObject | None:
    """Получить объект испытаний по ID."""
    return await test_object_repo.get_test_object_by_id(db, test_object_id, include_deleted)


async def require_test_object_by_id(
    db: AsyncSession,
    test_object_id: int,
    include_deleted: bool = False,
) -> TestObject:
    """Вернуть объект испытаний по ID, иначе вызвать NotFoundError."""
    item = await get_test_object_by_id(db, test_object_id, include_deleted)
    if not item:
        raise NotFoundError("Объект испытаний не найден")
    return item


async def require_live_test_object_for_write(
    db: AsyncSession,
    test_object_id: int,
    laboratory_id: int,
    department_id: int | None,
    branch_id: int | None = None,
) -> TestObject:
    """Вернуть живой объект испытаний, доступный в области и филиале."""
    item = await require_test_object_by_id(db, test_object_id, include_deleted=False)
    if not is_visible_in_scope(item.visibility_scope, laboratory_id, department_id):
        raise DomainValidationError("Объект испытаний недоступен в выбранной лаборатории или подразделении")
    if branch_id is not None:
        linked = await branch_test_object_repo.get_test_objects_linked_to_branch(db, branch_id)
        if item.id not in {linked_item.id for linked_item in linked}:
            raise DomainValidationError("Объект испытаний не привязан к выбранному филиалу")
    return item


async def get_test_objects_list(
    db: AsyncSession,
    page: int | None = None,
    page_size: int | None = None,
    search: str | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
    laboratory_id: int | None = None,
    department_id: int | None = None,
    for_select: bool = False,
    branch_id: int | None = None,
) -> tuple[list[TestObject], int]:
    """Получить список объектов испытаний из справочника."""
    return await test_object_repo.get_test_objects(
        db,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
        laboratory_id=laboratory_id,
        department_id=department_id,
        apply_visibility_filter=for_select or laboratory_id is not None or department_id is not None,
        branch_id=branch_id,
    )


async def get_test_object_names(
    db: AsyncSession,
    laboratory_id: int | None = None,
    department_id: int | None = None,
    branch_id: int | None = None,
    include_historical: bool = False,
    historical_source: Literal["samples", "nd_norms"] | None = None,
) -> list[str]:
    """Получить наименования объектов испытаний для селектов и фильтров."""
    items, _ = await get_test_objects_list(
        db,
        laboratory_id=laboratory_id,
        department_id=department_id,
        for_select=True,
        branch_id=branch_id,
    )
    names = [item.name for item in items]
    if not include_historical:
        return names

    live_names = {name.lower() for name in names}
    historical_names: list[str] = []
    if historical_source == "nd_norms":
        historical_names = await nd_norm_repo.get_nd_norm_test_object_names(db, laboratory_id, department_id)
    else:
        historical_names = await sample_repo.get_sample_test_object_names(db, laboratory_id, department_id)

    extra = [name for name in historical_names if name.lower() not in live_names]
    extra.sort(key=str.lower)
    return names + extra


async def get_test_objects_for_select(
    db: AsyncSession,
    laboratory_id: int | None = None,
    department_id: int | None = None,
    branch_id: int | None = None,
) -> list[TestObjectSelectItem]:
    """Вернуть объекты испытаний для селектов форм."""
    items, _ = await get_test_objects_list(
        db,
        laboratory_id=laboratory_id,
        department_id=department_id,
        for_select=True,
        branch_id=branch_id,
    )
    return [TestObjectSelectItem(id=item.id, name=item.name, tag=item.tag) for item in items]


async def resolve_tag_by_id(
    db: AsyncSession,
    test_object_id: int | None,
) -> str | None:
    """Найти тег объекта испытаний по ID, включая удалённые записи."""
    if test_object_id is None:
        return None
    return await test_object_repo.resolve_tag_by_id(db, test_object_id)


async def resolve_protocol_abbreviation_snapshot(
    db: AsyncSession,
    samples: list,
) -> str | None:
    """Снять актуальную аббревиатуру объекта первой пробы, включая удалённый объект."""
    if not samples:
        return None
    first_sample = samples[0]
    item = await get_test_object_by_id(db, first_sample.test_object_id, include_deleted=True)
    if item is None or not item.protocol_abbreviation:
        return None
    abbreviation = item.protocol_abbreviation.strip()
    return abbreviation or None


async def resolve_protocol_display_abbreviation(
    db: AsyncSession,
    protocol_abbreviation: str | None,
    samples: list,
) -> str:
    """Вернуть аббревиатуру протокола: снимок, иначе справочник по ключу пробы."""
    stored = (protocol_abbreviation or "").strip()
    if stored:
        return stored
    snapshot = await resolve_protocol_abbreviation_snapshot(db, samples)
    return snapshot or ""


async def get_test_object_for_response(
    db: AsyncSession,
    test_object_id: int,
    include_deleted: bool = False,
) -> TestObjectResponse:
    """Получить объект испытаний для ответа API с названиями в области видимости."""
    item = await require_test_object_by_id(db, test_object_id, include_deleted)
    item = await _attach_visibility_scope_labels(db, item)
    return build_test_object_response(item, identity_locked=await is_test_object_used(db, item))


def build_test_object_response(item: TestObject, *, identity_locked: bool = False) -> TestObjectResponse:
    """Собрать TestObjectResponse из ORM-объекта испытаний."""
    response = TestObjectResponse.model_validate(item)
    return response.model_copy(update={"identity_locked": identity_locked})


async def create_test_object_for_response(db: AsyncSession, data: TestObjectCreate) -> TestObjectResponse:
    """Создать объект испытаний и вернуть ответ API."""
    item = await create_test_object(db, data)
    return build_test_object_response(item, identity_locked=False)


async def update_test_object_for_response(
    db: AsyncSession,
    test_object_id: int,
    data: TestObjectUpdate,
) -> TestObjectResponse:
    """Обновить объект испытаний и вернуть ответ API."""
    item = await update_test_object(db, test_object_id, data)
    return build_test_object_response(item, identity_locked=await is_test_object_used(db, item))


async def get_test_objects_for_response(
    db: AsyncSession,
    page: int | None = None,
    page_size: int | None = None,
    search: str | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
    laboratory_id: int | None = None,
    department_id: int | None = None,
) -> tuple[list[TestObjectResponse], int]:
    """Получить список объектов испытаний с названиями в области видимости."""
    items, total = await get_test_objects_list(
        db,
        page=page,
        page_size=page_size,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        laboratory_id=laboratory_id,
        department_id=department_id,
    )
    labeled = await attach_visibility_scope_labels_batch(db, items)
    locked_ids = await get_identity_locked_ids(db, labeled)
    return (
        [build_test_object_response(item, identity_locked=item.id in locked_ids) for item in labeled],
        total,
    )


async def create_test_object(
    db: AsyncSession,
    data: TestObjectCreate,
) -> TestObject:
    """Создать объект испытаний в справочнике."""
    if await test_object_repo.exists_test_object_by_name(db, data.name):
        raise ConflictError("Объект испытаний с таким наименованием уже существует")
    if await test_object_repo.exists_test_object_by_tag(db, data.tag):
        raise ConflictError("Объект испытаний с таким тегом уже существует")
    await _ensure_reserved_identity_available(db, name=data.name, tag=data.tag)

    scope = visibility_scope_to_dict(data.visibility_scope)
    await validate_visibility_scope_ids(db, scope)

    item = TestObject(
        name=data.name,
        tag=data.tag,
        protocol_abbreviation=data.protocol_abbreviation,
        visibility_scope=scope,
    )
    item = await test_object_repo.add_test_object(db, item)
    return await _attach_visibility_scope_labels(db, item)


async def update_test_object(
    db: AsyncSession,
    test_object_id: int,
    data: TestObjectUpdate,
) -> TestObject:
    """Обновить объект испытаний в справочнике."""
    item = await require_test_object_by_id(db, test_object_id)
    identity_locked = await is_test_object_used(db, item)

    name_changed = data.name is not None and data.name != item.name
    tag_changed = data.tag is not None and data.tag != item.tag
    if identity_locked and (name_changed or tag_changed):
        raise DomainValidationError(IDENTITY_LOCKED_MESSAGE)

    if name_changed and data.name is not None:
        if data.name.lower() != item.name.lower() and await test_object_repo.exists_test_object_by_name(
            db, data.name, exclude_id=test_object_id
        ):
            raise ConflictError("Объект испытаний с таким наименованием уже существует")
        await _ensure_reserved_identity_available(db, name=data.name, exclude_id=test_object_id)
        item.name = data.name

    if tag_changed and data.tag is not None:
        if await test_object_repo.exists_test_object_by_tag(db, data.tag, exclude_id=test_object_id):
            raise ConflictError("Объект испытаний с таким тегом уже существует")
        await _ensure_reserved_identity_available(db, tag=data.tag, exclude_id=test_object_id)
        item.tag = data.tag

    update_data = data.model_dump(exclude_unset=True)
    if "protocol_abbreviation" in update_data:
        item.protocol_abbreviation = update_data["protocol_abbreviation"]

    if data.visibility_scope is not None:
        scope = visibility_scope_to_dict(data.visibility_scope)
        await validate_visibility_scope_ids(db, scope)
        item.visibility_scope = scope
        await _drop_branch_links_outside_visibility(db, item.id, scope)

    await flush_entity(db)
    await refresh_entity(db, item)
    return await _attach_visibility_scope_labels(db, item)


async def delete_test_object(db: AsyncSession, test_object_id: int) -> None:
    """Мягко удалить объект испытаний из справочника."""
    item = await require_test_object_by_id(db, test_object_id)
    await branch_test_object_repo.delete_test_object_branch_links(db, item.id)
    item.soft_delete()
    await flush_entity(db)
