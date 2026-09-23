from __future__ import annotations
from sqlalchemy import ColumnElement, and_, cast, func, or_
from sqlalchemy.dialects.postgresql import JSONB
from models.test_object import TestObject


def build_test_object_visibility_sql_predicate(
    laboratory_id: int | None,
    department_id: int | None,
) -> ColumnElement[bool]:
    """SQL-предикат видимости объекта испытаний по лаборатории/подразделению."""
    scope = cast(TestObject.visibility_scope, JSONB)
    lab_ids = cast(scope["laboratory_ids"], JSONB)
    dept_ids = cast(scope["department_ids"], JSONB)

    empty_scope = and_(
        func.coalesce(func.jsonb_array_length(lab_ids), 0) == 0,
        func.coalesce(func.jsonb_array_length(dept_ids), 0) == 0,
    )

    parts: list[ColumnElement[bool]] = [empty_scope]
    if department_id is not None:
        parts.append(scope.contains({"department_ids": [department_id]}))
    if laboratory_id is not None:
        parts.append(scope.contains({"laboratory_ids": [laboratory_id]}))
    return or_(*parts)


__all__ = ["build_test_object_visibility_sql_predicate"]
