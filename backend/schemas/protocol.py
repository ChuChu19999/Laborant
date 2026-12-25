from __future__ import annotations
from datetime import date, datetime
import re
from typing import Annotated, Any
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, computed_field
from schemas.common import NonEmptyStr, OptionalExecutorHsnils, OptionalNonEmptyStr, related_entity_name
from schemas.sample import SampleResponse
from utils.protocol.test_objects import format_protocol_test_objects

SamplingActNumber = Annotated[NonEmptyStr, Field(max_length=50)]
RAILWAY_TANK_CARS_PATTERN = re.compile(r"^(0|[1-9]\d*)(, (0|[1-9]\d*))*$")
RAILWAY_TANK_CARS_ERROR = "Ж/Д цистерны: укажите целые числа от 0 через запятую и пробел, например 1279, 1367, 8089"


def normalize_railway_tank_cars(value: Any) -> str | None:
    """Привести номера Ж/Д цистерн к строке или None и проверить формат."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if not RAILWAY_TANK_CARS_PATTERN.fullmatch(text):
        raise ValueError(RAILWAY_TANK_CARS_ERROR)
    return text


OptionalRailwayTankCars = Annotated[str | None, BeforeValidator(normalize_railway_tank_cars)]


class ProtocolBase(BaseModel):
    """Общие поля протокола испытаний."""

    test_protocol_number: str | None = Field(None, max_length=100, description="Номер протокола испытаний")
    test_protocol_date: date | None = Field(None, description="Дата протокола испытаний")
    is_accredited: bool = Field(default=False, description="Признак аккредитации протокола")
    sampling_act_number: SamplingActNumber = Field(..., description="Номер акта отбора")
    sampling_act_date: date | None = Field(None, description="Дата акта отбора")
    sampling_request_number: str | None = Field(None, max_length=100, description="Номер заявки на отбор пробы")
    sampling_request_date: date | None = Field(None, description="Дата заявки отбора пробы")
    sampling_method_nd: str | None = Field(
        None, max_length=255, description="Нормативный документ на метод отбора пробы"
    )
    sampling_plan_number: str | None = Field(None, max_length=100, description="Номер плана отбора проб")
    railway_tank_cars: OptionalRailwayTankCars = Field(None, description="Номера Ж/Д цистерн через запятую")
    issued: OptionalExecutorHsnils = Field(None, description="hsnils лица, оформившего протокол")
    approved: OptionalExecutorHsnils = Field(None, description="hsnils лица, утвердившего протокол")
    issued_position: str | None = Field(None, max_length=100, description="Должность оформившего")
    approved_position: str | None = Field(None, max_length=100, description="Должность утвердившего")
    samples: list[int] | None = Field(None, description="Массив ID проб, привязанных к протоколу")


class ProtocolCreate(ProtocolBase):
    """Запрос на создание протокола испытаний."""

    laboratory_id: int = Field(..., description="ID лаборатории")
    department_id: int | None = Field(None, description="ID подразделения")
    protocol_template_id: int | None = Field(None, description="ID шаблона протокола")


class ProtocolUpdate(BaseModel):
    """Частичное обновление протокола испытаний."""

    test_protocol_number: str | None = Field(None, max_length=100)
    test_protocol_date: date | None = None
    is_accredited: bool | None = None
    sampling_act_number: OptionalNonEmptyStr = Field(None, max_length=50)
    sampling_act_date: date | None = None
    sampling_request_number: str | None = Field(None, max_length=100)
    sampling_request_date: date | None = None
    sampling_method_nd: str | None = Field(None, max_length=255)
    sampling_plan_number: str | None = Field(None, max_length=100)
    railway_tank_cars: OptionalRailwayTankCars = None
    issued: OptionalExecutorHsnils = None
    approved: OptionalExecutorHsnils = None
    issued_position: str | None = Field(None, max_length=100)
    approved_position: str | None = Field(None, max_length=100)
    protocol_template_id: int | None = None
    samples: list[int] | None = None
    laboratory_id: int | None = None
    department_id: int | None = None


class ProtocolResponse(BaseModel):
    """Ответ API с данными протокола испытаний."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    test_protocol_number: str | None = Field(None, max_length=100, description="Номер протокола испытаний")
    test_protocol_date: date | None = Field(None, description="Дата протокола испытаний")
    is_accredited: bool = Field(default=False, description="Признак аккредитации протокола")
    sampling_act_number: SamplingActNumber = Field(..., description="Номер акта отбора")
    sampling_act_date: date | None = Field(None, description="Дата акта отбора")
    sampling_request_number: str | None = Field(None, max_length=100, description="Номер заявки на отбор пробы")
    sampling_request_date: date | None = Field(None, description="Дата заявки отбора пробы")
    sampling_method_nd: str | None = Field(
        None, max_length=255, description="Нормативный документ на метод отбора пробы"
    )
    sampling_plan_number: str | None = Field(None, max_length=100, description="Номер плана отбора проб")
    railway_tank_cars: str | None = Field(None, description="Номера Ж/Д цистерн через запятую")
    issued: OptionalExecutorHsnils = Field(None, description="hsnils лица, оформившего протокол")
    approved: OptionalExecutorHsnils = Field(None, description="hsnils лица, утвердившего протокол")
    issued_position: str | None = Field(None, max_length=100, description="Должность оформившего")
    approved_position: str | None = Field(None, max_length=100, description="Должность утвердившего")
    samples: list[int] | None = Field(None, description="Массив ID проб, привязанных к протоколу")
    protocol_abbreviation: str | None = Field(
        None, description="Снимок аббревиатуры объекта испытаний для номера протокола"
    )
    laboratory_id: int
    department_id: int | None = None
    protocol_template_id: int | None = None
    laboratory: Any = Field(default=None, exclude=True)
    department: Any = Field(default=None, exclude=True)
    samples_data: list[SampleResponse] | None = None
    formatted_protocol_number: str | None = None
    has_undeleted_calculations: bool | None = None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    @computed_field
    @property
    def laboratory_name(self) -> str | None:
        return related_entity_name(self.laboratory)

    @computed_field
    @property
    def department_name(self) -> str | None:
        return related_entity_name(self.department)

    @computed_field
    @property
    def test_objects(self) -> str | None:
        if not self.samples_data:
            return None
        return format_protocol_test_objects([sample.test_object for sample in self.samples_data])


class ProtocolTemplateBase(BaseModel):
    """Общие поля шаблона протокола."""

    name: Annotated[NonEmptyStr, Field(max_length=100)] = Field(..., description="Название шаблона")
    file_name: Annotated[NonEmptyStr, Field(max_length=100)] = Field(..., description="Оригинальное имя файла")


class ProtocolTemplateCreate(ProtocolTemplateBase):
    """Запрос на создание шаблона протокола."""

    file: NonEmptyStr = Field(..., description="xlsx файл (base64 или путь)")
    laboratory_id: int = Field(..., description="ID лаборатории")
    department_id: int | None = Field(None, description="ID подразделения")
    footer_font_size: int = Field(
        11,
        ge=1,
        le=72,
        description="Размер шрифта нижнего колонтитула (pt)",
    )


class ProtocolTemplateUpdate(BaseModel):
    """Частичное обновление шаблона протокола."""

    name: OptionalNonEmptyStr = Field(None, max_length=100)
    file: OptionalNonEmptyStr = None
    file_name: OptionalNonEmptyStr = Field(None, max_length=100)
    footer_font_size: int | None = Field(None, ge=1, le=72)


class ProtocolTemplateResponse(ProtocolTemplateBase):
    """Ответ API с данными шаблона протокола."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    version: str
    footer_font_size: int
    laboratory_id: int
    department_id: int | None = None
    laboratory: Any = Field(default=None, exclude=True)
    department: Any = Field(default=None, exclude=True)
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    @computed_field
    @property
    def laboratory_name(self) -> str | None:
        return related_entity_name(self.laboratory)

    @computed_field
    @property
    def department_name(self) -> str | None:
        return related_entity_name(self.department)


class ExcelCellStyle(BaseModel):
    """Стиль ячейки редактора шапки шаблона."""

    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    font_weight: str = Field(default="normal", alias="fontWeight")
    font_style: str = Field(default="normal", alias="fontStyle")
    font_size: str = Field(default="14px", alias="fontSize")
    font_family: str | None = Field(default=None, alias="fontFamily")
    text_align: str = Field(default="center", alias="textAlign")


class ExcelStylesResponse(BaseModel):
    """Стили ячеек секции Excel-шаблона."""

    styles: dict[str, ExcelCellStyle] = Field(
        default_factory=dict,
        description="Стили ячеек: ключ — координата вида 'row-col'",
    )


class SaveExcelSectionResponse(BaseModel):
    """Результат сохранения секции Excel-шаблона."""

    message: str | None = Field(default=None, description="Текстовый статус операции")
    version: str | None = Field(default=None, description="Новая версия шаблона")
    template_id: int | None = Field(default=None, description="ID созданной версии шаблона")
