from __future__ import annotations
from decimal import Decimal
from utils.calculation.constants import (
    METHOD_FRACTIONAL_DGKL,
    METHOD_FRACTIONAL_DIESEL,
    METHOD_FRACTIONAL_GASOLINE,
    METHOD_FRACTIONAL_KGS,
)
from utils.calculation.engine import round_decimal_half_up
from utils.calculation.fractional_keys import normalize_fractional_key

# Δ = r_норма / 2,77 × 1,96 (расширенная неопределённость по r).
_R_TO_DELTA_DIVISOR = Decimal("2.77")
_R_TO_DELTA_COVERAGE = Decimal("1.96")

# r норма по точкам протокола.
_DGKL_R_BY_FIELD: dict[str, Decimal] = {
    "Температура н.к.": Decimal("3.5"),
    "5% отгона при температуре": Decimal("4.5"),
    "10% отгона при температуре": Decimal("3"),
    "50% отгона при температуре": Decimal("2.5"),
    "90% отгона при температуре": Decimal("4"),
    "Температура к.к.": Decimal("3.5"),
}
_GASOLINE_R_BY_FIELD: dict[str, Decimal] = {
    "И70": Decimal("3"),
    "И100": Decimal("2"),
    "И150": Decimal("2"),
    "Температура к.к.": Decimal("4"),
}
_DIESEL_R_BY_FIELD: dict[str, Decimal] = {
    "до 180 °C": Decimal("4"),
    "до 360 °C": Decimal("3"),
    "Выход": Decimal("3"),
}

_FIXED_VOLUME_YIELD = "±0,5"
_FIXED_VOLUME_RESIDUE = "±0,1"
_FIXED_KGS_VOLUME = "±1,4"
_FIXED_KGS_T90 = "±5"


def _format_plus_minus(value: Decimal) -> str:
    """Собрать строку погрешности «±N» с запятой."""
    rounded = round_decimal_half_up(value, 1)
    text = f"{rounded:.1f}".replace(".", ",")
    return f"±{text}"


def uncertainty_from_repeatability(r: Decimal) -> str:
    """Перевести r норма в Δ: r/2,77×1,96."""
    return _format_plus_minus((r / _R_TO_DELTA_DIVISOR) * _R_TO_DELTA_COVERAGE)


def _dgkl_error(field_name: str) -> str:
    if field_name in _DGKL_R_BY_FIELD:
        return uncertainty_from_repeatability(_DGKL_R_BY_FIELD[field_name])
    if field_name in {"Выход", "Объёмная доля отгона"}:
        return _FIXED_VOLUME_YIELD
    if field_name in {"Остаток", "Объёмная доля остатка"}:
        return _FIXED_VOLUME_RESIDUE
    return "-"


def _gasoline_error(field_name: str) -> str:
    if field_name in _GASOLINE_R_BY_FIELD:
        return uncertainty_from_repeatability(_GASOLINE_R_BY_FIELD[field_name])
    if field_name in {"Остаток", "Объёмная доля остатка"}:
        return _FIXED_VOLUME_RESIDUE
    return "-"


def _diesel_error(field_name: str) -> str:
    if field_name in _DIESEL_R_BY_FIELD:
        return uncertainty_from_repeatability(_DIESEL_R_BY_FIELD[field_name])
    return "-"


def _kgs_error(field_name: str) -> str:
    if field_name in {
        "до 100 °C",
        "до 200 °C",
        "до 300 °C",
        "до 360 °C",
    }:
        return _FIXED_KGS_VOLUME
    if field_name == "90% отгона при температуре":
        return _FIXED_KGS_T90
    return "-"


def umtsik_fractional_error_for_field(method_name: str, field_name: str) -> str:
    """Вернуть погрешность показателя ФС УМТСиК для протокола/таблицы."""
    key = normalize_fractional_key(field_name)
    if method_name == METHOD_FRACTIONAL_DGKL:
        return _dgkl_error(key)
    if method_name == METHOD_FRACTIONAL_GASOLINE:
        return _gasoline_error(key)
    if method_name == METHOD_FRACTIONAL_DIESEL:
        return _diesel_error(key)
    if method_name == METHOD_FRACTIONAL_KGS:
        return _kgs_error(key)
    return "-"


def is_umtsik_fractional_method(method_name: str) -> bool:
    """Проверить, что методика — ФС УМТСиК (ДГКЛ / бензин / ДТ / КГС)."""
    return method_name in {
        METHOD_FRACTIONAL_DGKL,
        METHOD_FRACTIONAL_GASOLINE,
        METHOD_FRACTIONAL_DIESEL,
        METHOD_FRACTIONAL_KGS,
    }
