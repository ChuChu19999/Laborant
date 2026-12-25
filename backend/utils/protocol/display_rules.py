from __future__ import annotations
from sqlalchemy import func, literal, select
from models.protocol import Protocol
from models.sample import Sample
from models.test_object import TestObject

# Номер протокола с аккредитованной частью.
PROTOCOL_DISPLAY_EMPTY = "-"
PROTOCOL_ACCREDITED_MARK = "/07"
PROTOCOL_DATE_LABEL = "от"

PROTOCOL_ACCREDITED_WITH_SUFFIX = f"{PROTOCOL_ACCREDITED_MARK}/"
PROTOCOL_DATE_SEPARATOR = f" {PROTOCOL_DATE_LABEL} "
PROTOCOL_DATE_ONLY_PREFIX = f"{PROTOCOL_DATE_LABEL} "


def get_protocol_suffix(abbreviation: str | None) -> str:
    """Вернуть аббревиатуру объекта испытаний для аккредитованного номера."""
    return (abbreviation or "").strip()


def build_protocol_suffix_sql_case():
    """Аббревиатура протокола: снимок, иначе справочник по ключу пробы, включая удалённый объект."""
    snapshot = func.nullif(func.trim(func.coalesce(Protocol.protocol_abbreviation, literal(""))), literal(""))
    catalog = (
        select(TestObject.protocol_abbreviation)
        .where(
            Sample.test_object_id == TestObject.id,
            TestObject.protocol_abbreviation.is_not(None),
            func.trim(TestObject.protocol_abbreviation) != literal(""),
        )
        .limit(1)
        .correlate(Sample)
        .scalar_subquery()
    )
    return func.coalesce(snapshot, catalog, literal(""))


def build_accredited_protocol_number(number: str, abbreviation: str | None) -> str:
    """Собрать аккредитованную часть: «N/07/ABB» или «N/07»."""
    suffix = get_protocol_suffix(abbreviation)
    if suffix:
        return f"{number}{PROTOCOL_ACCREDITED_WITH_SUFFIX}{suffix}"
    return f"{number}{PROTOCOL_ACCREDITED_MARK}"
