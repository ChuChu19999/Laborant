from __future__ import annotations
from typing import TYPE_CHECKING, Any
from sqlalchemy import JSON, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from core.config import get_database_schema
from models.base import BaseModel

if TYPE_CHECKING:
    from models.department import Department
    from models.laboratory import Laboratory
    from models.test_object import TestObject


class NdNorm(BaseModel):
    __tablename__ = "nd_norms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Наименование нормы",
    )
    test_object_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(f"{get_database_schema()}.test_objects.id", ondelete="RESTRICT"),
        nullable=False,
        comment="ID объекта испытаний",
    )
    test_object: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Снимок наименования объекта испытаний",
    )
    laboratory_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(f"{get_database_schema()}.laboratories.id", ondelete="CASCADE"),
        nullable=False,
    )
    department_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(f"{get_database_schema()}.departments.id", ondelete="CASCADE"),
        nullable=True,
    )
    method_data: Mapped[list[Any]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
        comment="Значения нормы по методам: method_id и value",
    )

    laboratory: Mapped["Laboratory"] = relationship(back_populates="nd_norms")
    department: Mapped["Department | None"] = relationship(back_populates="nd_norms")
    test_object_ref: Mapped["TestObject"] = relationship()

    __table_args__ = (
        Index("idx_nd_norm_name", "name"),
        Index("idx_nd_norm_test_object", "test_object"),
        Index("idx_nd_norm_test_object_id", "test_object_id"),
        {"schema": get_database_schema()},
    )

    def __repr__(self) -> str:
        return f"<NdNorm(id={self.id}, name='{self.name}', laboratory_id={self.laboratory_id})>"
