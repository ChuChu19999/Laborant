from __future__ import annotations
from typing import Any
import orjson
from utils.calculation.constants import (
    METHOD_FRACTIONAL_CONDENSATE,
    METHOD_FRACTIONAL_OIL,
)
from utils.calculation.fractional_keys import normalize_fractional_key
from utils.calculation.fractional_umtsik_errors import (
    is_umtsik_fractional_method,
    umtsik_fractional_error_for_field,
)

_CONDENSATE_ERROR_BY_FIELD: dict[str, str] = {
    "Температура н.к.": "±5",
    "10% отгона при температуре": "±4",
    "50% отгона при температуре": "±2",
    "90% отгона при температуре": "±5",
    "Объёмная доля остатка": "±0,3",
}


def condensate_kk_measurement_error(raw_value: Any) -> str:
    """Погрешность температуры к.к. конденсата: «-» при значении выше 360."""
    str_val = str(raw_value or "").strip().lower()
    if str_val == "выше 360" or "выше 360" in str_val:
        return "-"
    try:
        num = float(str(raw_value).replace(",", "."))
        if num > 360:
            return "-"
    except (TypeError, ValueError):
        pass
    return "±7"


def condensate_error_for_field(field_name: str, raw_value: Any) -> str:
    """Вернуть погрешность показателя фракционного состава конденсата."""
    key = normalize_fractional_key(field_name)
    if key == "Температура к.к.":
        return condensate_kk_measurement_error(raw_value)
    return _CONDENSATE_ERROR_BY_FIELD.get(key, "-")


def oil_error_for_field(field_name: str) -> str:
    """Вернуть погрешность показателя фракционного состава нефти."""
    key = normalize_fractional_key(field_name)
    if key == "Температура н.к.":
        return "±5"
    lower_name = key.lower()
    if "% отгона при температуре" in key or "выход фракций" in lower_name:
        return "±1,4"
    return "-"


def build_fractional_error_map(parsed_result: dict[str, Any], method_name: str) -> dict[str, str]:
    """Собрать карту погрешностей по показателям фракционного результата."""
    error_map: dict[str, str] = {}
    is_condensate = method_name == METHOD_FRACTIONAL_CONDENSATE
    is_oil = method_name == METHOD_FRACTIONAL_OIL
    is_umtsik = is_umtsik_fractional_method(method_name)

    if not (is_condensate or is_oil or is_umtsik):
        return error_map

    for key, raw_value in parsed_result.items():
        corrected_key = normalize_fractional_key(str(key))
        if is_condensate:
            error_map[corrected_key] = condensate_error_for_field(corrected_key, raw_value)
        elif is_oil:
            error_map[corrected_key] = oil_error_for_field(corrected_key)
        else:
            error_map[corrected_key] = umtsik_fractional_error_for_field(method_name, corrected_key)
    return error_map


def _parse_fractional_result(result: str | dict[str, Any] | None) -> dict[str, Any] | None:
    """Разобрать JSON-результат фракционного состава в dict."""
    if result is None:
        return None
    if isinstance(result, dict):
        return result
    if not isinstance(result, str) or not result.strip():
        return None
    try:
        parsed = orjson.loads(result)
    except (orjson.JSONDecodeError, TypeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def fractional_measurement_errors_from_result(
    method_name: str | None,
    result: str | dict[str, Any] | None,
) -> dict[str, str] | None:
    """Вернуть карту погрешностей ФС для API; None если метод не фракционный или результат пуст."""
    if not method_name:
        return None
    parsed = _parse_fractional_result(result)
    if parsed is None:
        return None
    error_map = build_fractional_error_map(parsed, method_name)
    return error_map or None
