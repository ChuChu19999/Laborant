from __future__ import annotations
from decimal import Decimal
from typing import Any
from core.exceptions import DomainValidationError
from core.logger import logger
from schemas.calculation import CalculateResponse
from services.calculation.fractional_composition import (
    _CALC_ERRORS,
    _average_optional_pair,
    _average_parallel_values,
    _build_fractional_response,
    _extract_parallel_cards,
    _format_one_decimal_str,
    _format_temp_str,
    _is_nonempty_numeric,
    round_condensate_distillate_volume,
    round_to_half,
    round_to_one_decimal,
)
from utils.calculation.constants import (
    METHOD_FRACTIONAL_DGKL,
    METHOD_FRACTIONAL_DIESEL,
    METHOD_FRACTIONAL_GASOLINE,
    METHOD_FRACTIONAL_KGS,
)
from utils.calculation.engine import get_temperature_correction_kpa, parse_decimal_value
from utils.calculation.fractional_keys import (
    VOLUME_DISTILLATE_FIELD,
    VOLUME_LOSSES_FIELD,
    VOLUME_RESIDUE_FIELD,
    get_fractional_card_value,
)

# ДГКЛ: точки (объём → температура). В протокол идут отмеченные.
_DGKL_TEMP_POINTS: tuple[str, ...] = (
    "Температура н.к.",
    "3% отгона при температуре",
    "5% отгона при температуре",
    "7% отгона при температуре",
    "10% отгона при температуре",
    "15% отгона при температуре",
    "45% отгона при температуре",
    "50% отгона при температуре",
    "55% отгона при температуре",
    "85% отгона при температуре",
    "90% отгона при температуре",
    "95% отгона при температуре",
    "Температура к.к.",
)
_DGKL_PROTOCOL_TEMPS: frozenset[str] = frozenset(
    {
        "Температура н.к.",
        "5% отгона при температуре",
        "10% отгона при температуре",
        "50% отгона при температуре",
        "90% отгона при температуре",
        "Температура к.к.",
    }
)

# Бензин: метка точки → (есть V, ключ протокола для V или None, ключ протокола для t или None)
_GASOLINE_POINTS: tuple[tuple[str, bool, str | None, str | None], ...] = (
    ("н.к.", False, None, None),
    ("31%", True, None, None),
    ("И70", True, "И70", None),
    ("41%", True, None, None),
    ("51%", True, None, None),
    ("И100", True, "И100", None),
    ("61%", True, None, None),
    ("90%", True, None, None),
    ("И150", True, "И150", None),
    ("94%", True, None, None),
    ("к.к.", False, None, "Температура к.к."),
)

# ДТ: точки с объёмом и/или температурой
_DIESEL_VOLUME_POINTS: tuple[str, ...] = (
    "31%",
    "до 180 °C",
    "41%",
    "65%",
    "до 210 °C",
    "75%",
    "90%",
    "до 250 °C",
    "94%",
)
_DIESEL_TEMP_POINTS: tuple[str, ...] = (
    "н.к.",
    "31%",
    "41%",
    "65%",
    "75%",
    "90%",
    "94%",
    "к.к.",
)

# КГС: объёмные точки «до T» + температуры
_KGS_VOLUME_POINTS: tuple[str, ...] = (
    "до 100 °C",
    "до 200 °C",
    "до 300 °C",
    "до 360 °C",
)
_KGS_TEMP_POINTS: tuple[str, ...] = (
    "н.к.",
    "до 100 °C",
    "до 200 °C",
    "до 300 °C",
    "до 360 °C",
    "90%",
    "к.к.",
)


def _patm(card_1: dict[str, Any], card_2: dict[str, Any]) -> Any:
    """Взять атмосферное давление с первой заполненной карточки."""
    return card_1.get("Pатм", card_2.get("Pатм", "0"))


def _pt_from_card(card: dict[str, Any], pt_key: str) -> Decimal:
    """Прочитать поправку на термометр по явному ключу поля."""
    raw = card.get(pt_key)
    if _is_nonempty_numeric(raw):
        try:
            return parse_decimal_value(raw)
        except _CALC_ERRORS as e:
            raise DomainValidationError(f"Некорректная поправка на термометр «{pt_key}»: {raw!r}") from e
    raw_common = card.get("Пt")
    if _is_nonempty_numeric(raw_common):
        try:
            return parse_decimal_value(raw_common)
        except _CALC_ERRORS as e:
            raise DomainValidationError(f"Некорректная поправка на термометр «Пt»: {raw_common!r}") from e
    return Decimal("0")


def _correct_temp_value(
    card: dict[str, Any],
    temp_raw: Any,
    pt_key: str,
    patm: Any,
    *,
    use_10mmhg_column: bool = False,
) -> Decimal | None:
    """Сложить t + Пt и поправку по табл. 3 (P в кПа)."""
    if not _is_nonempty_numeric(temp_raw):
        return None
    try:
        temp = parse_decimal_value(temp_raw) + _pt_from_card(card, pt_key)
        correction = get_temperature_correction_kpa(
            temp,
            patm,
            use_10mmhg_column=use_10mmhg_column,
        )
        return temp + correction
    except _CALC_ERRORS as e:
        raise DomainValidationError(f"Ошибка поправки температуры «{pt_key}»: {temp_raw!r}") from e


def _avg_corrected_temp(
    card_1: dict[str, Any],
    card_2: dict[str, Any],
    temp_key: str,
    pt_key: str,
    patm: Any,
    *,
    use_10mmhg_column: bool = False,
) -> Decimal | None:
    """Усреднить скорректированные температуры двух параллелей и округлить до 0,5."""
    t1 = _correct_temp_value(card_1, card_1.get(temp_key), pt_key, patm, use_10mmhg_column=use_10mmhg_column)
    t2 = _correct_temp_value(card_2, card_2.get(temp_key), pt_key, patm, use_10mmhg_column=use_10mmhg_column)
    if t1 is None and t2 is None:
        return None
    if t1 is None:
        return round_to_half(t2)
    if t2 is None:
        return round_to_half(t1)
    return round_to_half((t1 + t2) / 2)


def _avg_volume(card_1: dict[str, Any], card_2: dict[str, Any], key: str) -> Any | None:
    """Усреднить объёмное поле двух параллелей."""
    return _average_optional_pair(
        card_1.get(key, "0"),
        card_2.get(key, "0"),
        rounder=round_condensate_distillate_volume,
    )


def calculate_fs_dgkl(input_data: dict[str, Any]) -> CalculateResponse:
    """Посчитать ФС ДГКЛ: t1/t2/Пt по точкам отгона → протокол."""
    logger.info("Расчёт ФС ДГКЛ (УМТСиК)")
    card_1, card_2 = _extract_parallel_cards(input_data)
    patm = _patm(card_1, card_2)

    corrected_1: dict[str, Any] = {}
    corrected_2: dict[str, Any] = {}
    for field_name in _DGKL_TEMP_POINTS:
        pt_name = f"Пt {field_name}"
        raw_1 = card_1.get(field_name)
        raw_2 = card_2.get(field_name)
        c1 = _correct_temp_value(card_1, raw_1, pt_name, patm)
        c2 = _correct_temp_value(card_2, raw_2, pt_name, patm)
        if c1 is not None:
            corrected_1[field_name] = c1
        if c2 is not None:
            corrected_2[field_name] = c2

    averages = _average_parallel_values(corrected_1, corrected_2, rounder=round_to_half)
    intermediate: dict[str, str] = {}
    for field_name, value in averages.items():
        if field_name not in _DGKL_PROTOCOL_TEMPS:
            continue
        if not _is_nonempty_numeric(value):
            continue
        intermediate[field_name] = _format_temp_str(value, half_degree=True)

    residue = _average_optional_pair(
        get_fractional_card_value(card_1, VOLUME_RESIDUE_FIELD, default=""),
        get_fractional_card_value(card_2, VOLUME_RESIDUE_FIELD, default=""),
        rounder=round_to_one_decimal,
    )
    distillate = _average_optional_pair(
        get_fractional_card_value(card_1, VOLUME_DISTILLATE_FIELD, default=""),
        get_fractional_card_value(card_2, VOLUME_DISTILLATE_FIELD, default=""),
        rounder=round_condensate_distillate_volume,
    )
    if residue is not None and _is_nonempty_numeric(residue):
        intermediate["Остаток"] = _format_one_decimal_str(residue)
    if distillate is not None and _is_nonempty_numeric(distillate):
        intermediate["Выход"] = str(distillate) if isinstance(distillate, int) else _format_one_decimal_str(distillate)
    if (
        distillate is not None
        and residue is not None
        and _is_nonempty_numeric(distillate)
        and _is_nonempty_numeric(residue)
    ):
        intermediate[VOLUME_LOSSES_FIELD] = _format_one_decimal_str(
            round_to_one_decimal(Decimal("100") - parse_decimal_value(distillate) - parse_decimal_value(residue))
        )

    for field_name, value in averages.items():
        if field_name in _DGKL_PROTOCOL_TEMPS or not _is_nonempty_numeric(value):
            continue
        intermediate[field_name] = _format_temp_str(value, half_degree=True)

    return _build_fractional_response(intermediate, method_name=METHOD_FRACTIONAL_DGKL)


def calculate_fs_gasoline(input_data: dict[str, Any]) -> CalculateResponse:
    """Посчитать ФС бензин: t/V/Пt → И70/И100/И150, к.к., остаток."""
    logger.info("Расчёт ФС бензин (УМТСиК)")
    card_1, card_2 = _extract_parallel_cards(input_data)
    patm = _patm(card_1, card_2)
    intermediate: dict[str, str] = {}

    for label, has_volume, protocol_v, protocol_t in _GASOLINE_POINTS:
        t_key = f"t {label}"
        v_key = f"V {label}"
        pt_key = f"Пt {label}"

        if has_volume and protocol_v:
            averaged_v = _avg_volume(card_1, card_2, v_key)
            if averaged_v is not None and _is_nonempty_numeric(averaged_v):
                intermediate[protocol_v] = (
                    str(averaged_v) if isinstance(averaged_v, int) else _format_one_decimal_str(averaged_v)
                )

        if protocol_t:
            averaged_t = _avg_corrected_temp(card_1, card_2, t_key, pt_key, patm)
            if averaged_t is not None:
                intermediate[protocol_t] = _format_temp_str(averaged_t, half_degree=True)

        # Прочие точки — показать Vср / tкор, если заполнены.
        if has_volume and not protocol_v:
            averaged_v = _avg_volume(card_1, card_2, v_key)
            if averaged_v is not None and _is_nonempty_numeric(averaged_v):
                key = f"Vср {label}"
                intermediate[key] = (
                    str(averaged_v) if isinstance(averaged_v, int) else _format_one_decimal_str(averaged_v)
                )
        if not protocol_t:
            averaged_t = _avg_corrected_temp(card_1, card_2, t_key, pt_key, patm)
            if averaged_t is not None:
                intermediate[f"tкор {label}"] = _format_temp_str(averaged_t, half_degree=True)

    residue = _average_optional_pair(
        get_fractional_card_value(card_1, VOLUME_RESIDUE_FIELD, default=""),
        get_fractional_card_value(card_2, VOLUME_RESIDUE_FIELD, default=""),
        rounder=round_to_one_decimal,
    )
    if residue is not None and _is_nonempty_numeric(residue):
        intermediate["Остаток"] = _format_one_decimal_str(residue)

    return _build_fractional_response(intermediate, method_name=METHOD_FRACTIONAL_GASOLINE)


def calculate_fs_diesel(input_data: dict[str, Any]) -> CalculateResponse:
    """Посчитать ФС ДТ: V/t → до 180 °C и до 360 °C (= выход)."""
    logger.info("Расчёт ФС ДТ (УМТСиК)")
    card_1, card_2 = _extract_parallel_cards(input_data)
    patm = _patm(card_1, card_2)
    intermediate: dict[str, str] = {}

    v_180 = _avg_volume(card_1, card_2, "V до 180 °C")
    if v_180 is not None and _is_nonempty_numeric(v_180):
        intermediate["до 180 °C"] = str(v_180) if isinstance(v_180, int) else _format_one_decimal_str(v_180)

    distillate = _average_optional_pair(
        get_fractional_card_value(card_1, VOLUME_DISTILLATE_FIELD, default=""),
        get_fractional_card_value(card_2, VOLUME_DISTILLATE_FIELD, default=""),
        rounder=round_condensate_distillate_volume,
    )
    # В xlsx «до 360 °C» в протоколе = средний выход.
    if distillate is not None and _is_nonempty_numeric(distillate):
        intermediate["до 360 °C"] = (
            str(distillate) if isinstance(distillate, int) else _format_one_decimal_str(distillate)
        )
        intermediate["Выход"] = intermediate["до 360 °C"]

    for label in _DIESEL_VOLUME_POINTS:
        if label == "до 180 °C":
            continue
        averaged_v = _avg_volume(card_1, card_2, f"V {label}")
        if averaged_v is not None and _is_nonempty_numeric(averaged_v):
            intermediate[f"Vср {label}"] = (
                str(averaged_v) if isinstance(averaged_v, int) else _format_one_decimal_str(averaged_v)
            )

    for label in _DIESEL_TEMP_POINTS:
        averaged_t = _avg_corrected_temp(card_1, card_2, f"t {label}", f"Пt {label}", patm)
        if averaged_t is not None:
            intermediate[f"tкор {label}"] = _format_temp_str(averaged_t, half_degree=True)

    return _build_fractional_response(intermediate, method_name=METHOD_FRACTIONAL_DIESEL)


def calculate_fs_kgs(input_data: dict[str, Any]) -> CalculateResponse:
    """Посчитать ФС КГС: V/t/Пt → выходы до T и температура 90 %."""
    logger.info("Расчёт ФС КГС (УМТСиК)")
    card_1, card_2 = _extract_parallel_cards(input_data)
    patm = _patm(card_1, card_2)
    intermediate: dict[str, str] = {}

    for label in _KGS_VOLUME_POINTS:
        averaged_v = _avg_volume(card_1, card_2, f"V {label}")
        if averaged_v is not None and _is_nonempty_numeric(averaged_v):
            intermediate[label] = (
                str(averaged_v) if isinstance(averaged_v, int) else _format_one_decimal_str(averaged_v)
            )

    t_90 = _avg_corrected_temp(
        card_1,
        card_2,
        "t 90%",
        "Пt 90%",
        patm,
        use_10mmhg_column=True,
    )
    if t_90 is not None:
        intermediate["90% отгона при температуре"] = _format_temp_str(t_90, half_degree=True)

    for label in _KGS_TEMP_POINTS:
        if label == "90%":
            continue
        averaged_t = _avg_corrected_temp(
            card_1,
            card_2,
            f"t {label}",
            f"Пt {label}",
            patm,
            use_10mmhg_column=True,
        )
        if averaged_t is not None:
            intermediate[f"tкор {label}"] = _format_temp_str(averaged_t, half_degree=True)

    return _build_fractional_response(intermediate, method_name=METHOD_FRACTIONAL_KGS)


def calculate_fractional_umtsik(
    input_data: dict[str, Any],
    *,
    method_name: str,
) -> CalculateResponse | None:
    """Вернуть расчёт УМТСиК или None, если метод не из четвёрки ФС."""
    if method_name == METHOD_FRACTIONAL_DGKL:
        return calculate_fs_dgkl(input_data)
    if method_name == METHOD_FRACTIONAL_GASOLINE:
        return calculate_fs_gasoline(input_data)
    if method_name == METHOD_FRACTIONAL_DIESEL:
        return calculate_fs_diesel(input_data)
    if method_name == METHOD_FRACTIONAL_KGS:
        return calculate_fs_kgs(input_data)
    return None
