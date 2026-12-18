from __future__ import annotations
from fastapi import APIRouter
from core.auth_decorators import IsAuthenticated
from core.deps import BranchListFiltersDep, DbSession, UserPermissions
from schemas.branch import (
    BranchCreate,
    BranchResponse,
    BranchTestObjectsResponse,
    BranchTestObjectsUpdate,
    BranchUpdate,
)
from services.access_control import enforce_crud_access, filter_by_role_scope
from services.branch import (
    create_branch as create_branch_service,
    delete_branch_by_id,
    get_branch_test_objects,
    get_branches,
    replace_branch_test_objects,
    require_branch_by_id,
    update_branch as update_branch_service,
)
from services.user_permissions import require_scope_access

router = APIRouter()


@router.get(
    "/branches/",
    response_model=list[BranchResponse],
    summary="Получение списка филиалов",
    description=(
        "Возвращает список филиалов. Поддерживает фильтрацию по лабораториям и подразделениям, поиск и сортировку."
    ),
    responses={200: {"description": "Список филиалов успешно получен"}},
)
@IsAuthenticated
async def list_branches(
    db: DbSession,
    effective: UserPermissions,
    filters: BranchListFiltersDep,
):
    require_scope_access(effective, filters.laboratory_id, filters.department_id)
    branches = await get_branches(
        db,
        laboratory_id=filters.laboratory_id,
        department_id=filters.department_id,
        search=filters.search,
        sort_by=filters.sort_by,
        sort_order=filters.sort_order,
    )
    return filter_by_role_scope(
        effective,
        branches,
        laboratory_id_of=lambda item: item.laboratory_id,
        department_id_of=lambda item: item.department_id,
    )


@router.post(
    "/branches/",
    response_model=BranchResponse,
    status_code=201,
    summary="Добавление нового филиала",
    description="Добавляет новый филиал на основе переданных данных.",
    responses={
        201: {"description": "Филиал успешно добавлен"},
        400: {"description": "Некорректные данные для добавления филиала"},
        403: {"description": "Отказано в доступе"},
    },
)
@IsAuthenticated
async def create_branch(
    branch_data: BranchCreate,
    db: DbSession,
    effective: UserPermissions,
):
    enforce_crud_access(
        effective,
        "sampling_locations",
        "create",
        branch_data.laboratory_id,
        branch_data.department_id,
    )
    return await create_branch_service(db, branch_data)


@router.get(
    "/branches/{branch_id:int}/test-objects/",
    response_model=BranchTestObjectsResponse,
    summary="Привязки объектов испытаний к филиалу",
    description="Возвращает привязанные объекты испытаний филиала.",
    responses={
        200: {"description": "Список привязок успешно получен"},
        403: {"description": "Отказано в доступе"},
        404: {"description": "Филиал не найден"},
    },
)
@IsAuthenticated
async def list_branch_test_objects(
    branch_id: int,
    db: DbSession,
    effective: UserPermissions,
) -> BranchTestObjectsResponse:
    branch = await require_branch_by_id(db, branch_id)
    enforce_crud_access(
        effective,
        "sampling_locations",
        "read",
        branch.laboratory_id,
        branch.department_id,
    )
    return await get_branch_test_objects(db, branch)


@router.put(
    "/branches/{branch_id:int}/test-objects/",
    response_model=BranchTestObjectsResponse,
    summary="Замена привязок объектов испытаний филиала",
    description="Полностью заменяет набор объектов испытаний, привязанных к филиалу.",
    responses={
        200: {"description": "Привязки успешно обновлены"},
        400: {"description": "Некорректные данные"},
        403: {"description": "Отказано в доступе"},
        404: {"description": "Филиал не найден"},
    },
)
@IsAuthenticated
async def put_branch_test_objects(
    branch_id: int,
    data: BranchTestObjectsUpdate,
    db: DbSession,
    effective: UserPermissions,
) -> BranchTestObjectsResponse:
    branch = await require_branch_by_id(db, branch_id)
    enforce_crud_access(
        effective,
        "sampling_locations",
        "update",
        branch.laboratory_id,
        branch.department_id,
    )
    return await replace_branch_test_objects(db, branch, data)


@router.patch(
    "/branches/{branch_id:int}/",
    response_model=BranchResponse,
    summary="Обновление филиала",
    description="Обновляет существующий филиал.",
    responses={
        200: {"description": "Филиал успешно обновлен"},
        403: {"description": "Отказано в доступе"},
        404: {"description": "Филиал не найден"},
    },
)
@IsAuthenticated
async def update_branch(
    branch_id: int,
    branch_data: BranchUpdate,
    db: DbSession,
    effective: UserPermissions,
):
    branch = await require_branch_by_id(db, branch_id)
    enforce_crud_access(
        effective,
        "sampling_locations",
        "update",
        branch.laboratory_id,
        branch.department_id,
    )
    return await update_branch_service(db, branch, branch_data)


@router.delete(
    "/branches/{branch_id:int}/",
    status_code=204,
    summary="Удаление филиала",
    description="Выполняет мягкое удаление филиала.",
    responses={
        204: {"description": "Филиал успешно удалён"},
        403: {"description": "Отказано в доступе"},
        404: {"description": "Филиал не найден"},
    },
)
@IsAuthenticated
async def delete_branch(
    branch_id: int,
    db: DbSession,
    effective: UserPermissions,
) -> None:
    branch = await require_branch_by_id(db, branch_id, load_sampling_locations=True)
    enforce_crud_access(
        effective,
        "sampling_locations",
        "delete",
        branch.laboratory_id,
        branch.department_id,
    )
    await delete_branch_by_id(db, branch_id, branch=branch)
