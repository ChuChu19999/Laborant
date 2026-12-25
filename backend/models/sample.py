from __future__ import annotations
from datetime import date
from typing import TYPE_CHECKING, Any
from sqlalchemy import JSON, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from core.config import get_database_schema
from models.base import BaseModel

if TYPE_CHECKING:
    from models.branch import Branch
    from models.calculation import Calculation
    from models.department import Department
    from models.laboratory import Laboratory
    from models.sampling_location import SamplingLocation
    from models.test_object import TestObject


class Sample(BaseModel):
    __tablename__ = "samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    registration_number: Mapped[str] = mapped_column(String(50), nullable=False, comment="Регистрационный номер пробы")
    sample_type: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="Тип пробы")
    test_object_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(f"{get_database_schema()}.test_objects.id", ondelete="RESTRICT"),
        nullable=False,
        comment="ID объекта испытаний",
    )
    test_object: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="Снимок наименования объекта испытаний"
    )
    sampling_date: Mapped[date | None] = mapped_column(Date, nullable=True, comment="Дата отбора пробы")
    receiving_date: Mapped[date | None] = mapped_column(
        Date, nullable=True, comment="Дата получения пробы в лабораторию"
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
    branch_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(f"{get_database_schema()}.branches.id", ondelete="SET NULL"),
        nullable=True,
    )
    sampling_location_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(f"{get_database_schema()}.sampling_locations.id", ondelete="SET NULL"),
        nullable=True,
    )
    well: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="Название скважины")
    mode: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="Режим работы скважины")
    indicators_count: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="Количество показателей")
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True, comment="Номер телефона филиала")
    test_object_nd: Mapped[str | None] = mapped_column(
        String(255), nullable=True, comment="Нормативный документ на объект испытаний"
    )
    test_purpose: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="Цель испытаний")
    selection_conditions: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True, comment="JSON с условиями отбора и их значениями"
    )
    added_by: Mapped[str | None] = mapped_column(String(150), nullable=True, comment="hsnils лица, добавившего пробу")

    laboratory: Mapped["Laboratory"] = relationship(back_populates="samples")
    department: Mapped["Department | None"] = relationship(back_populates="samples")
    branch: Mapped["Branch | None"] = relationship(back_populates="samples")
    sampling_location: Mapped["SamplingLocation | None"] = relationship(back_populates="samples")
    test_object_ref: Mapped["TestObject"] = relationship()
    calculations: Mapped[list["Calculation"]] = relationship(back_populates="sample")

    __table_args__ = (
        Index(
            "unique_sample_registration_number_per_lab_dept",
            "registration_number",
            "laboratory_id",
            "department_id",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index("idx_sample_laboratory", "laboratory_id"),
        Index("idx_sample_department", "department_id"),
        Index("idx_sample_test_object_id", "test_object_id"),
        {"schema": get_database_schema()},
    )

    def __repr__(self) -> str:
        return f"<Sample(id={self.id}, registration_number='{self.registration_number}', laboratory_id={self.laboratory_id})>"
