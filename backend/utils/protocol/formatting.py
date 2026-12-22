from __future__ import annotations
from datetime import date
import re
import pendulum
from utils.protocol.display_rules import (
    PROTOCOL_DATE_ONLY_PREFIX,
    PROTOCOL_DATE_SEPARATOR,
    PROTOCOL_DISPLAY_EMPTY,
    build_accredited_protocol_number,
)

_PROTOCOL_FILENAME_FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1F]')


def format_protocol_display(
    number: str | None,
    protocol_date: date | pendulum.Date | None,
    is_accredited: bool,
    protocol_abbreviation: str | None = None,
) -> str:
    """
    Собрать номер протокола для отображения.

    Без номера и даты — «-»; неаккредитованный — номер или «-»;
    аккредитованный — «N/07[/ABB] от DD.MM.YYYY» (или частичный вариант).
    """
    if not number and not protocol_date:
        return PROTOCOL_DISPLAY_EMPTY

    if not is_accredited:
        return number or PROTOCOL_DISPLAY_EMPTY

    if protocol_date:
        if isinstance(protocol_date, pendulum.Date):
            formatted_date = protocol_date.format("DD.MM.YYYY")
        else:
            # datetime.date (stdlib).
            pendulum_date = pendulum.date(protocol_date.year, protocol_date.month, protocol_date.day)
            formatted_date = pendulum_date.format("DD.MM.YYYY")
    else:
        formatted_date = None

    if not number:
        return f"{PROTOCOL_DATE_ONLY_PREFIX}{formatted_date}" if formatted_date else PROTOCOL_DISPLAY_EMPTY

    if not formatted_date:
        return number

    protocol_number = build_accredited_protocol_number(number, protocol_abbreviation)
    return f"{protocol_number}{PROTOCOL_DATE_SEPARATOR}{formatted_date}"


def _sanitize_protocol_filename_part(value: str) -> str:
    """Заменить в части имени файла символы, недопустимые в ОС, и пробелы."""
    return _PROTOCOL_FILENAME_FORBIDDEN.sub("_", value).replace(" ", "_")


def build_protocol_excel_filename(
    protocol_number: str,
    *,
    is_accredited: bool,
    protocol_abbreviation: str | None = None,
) -> str:
    """Собрать имя Excel-файла протокола: для аккредитованного добавить /07 и аббревиатуру."""
    filename_number = protocol_number
    if is_accredited:
        filename_number = build_accredited_protocol_number(protocol_number, protocol_abbreviation)
    return f"Протокол_{_sanitize_protocol_filename_part(filename_number)}.xlsx"
