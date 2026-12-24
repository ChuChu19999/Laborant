---
doc_type: code_reference
roles: [laborant, engineer, admin]
expose_code_to_user: false
expose_in_chat: false
source: backend/utils/calculation/engine.py
title: Код расчёта — utils/calculation/engine.py
---

# Код расчёта — utils/calculation/engine.py

**ВНУТРЕННЕЕ.** Исходник для сверки логики помощником.

**Запрещено** пользователю: показывать, цитировать, пересказывать построчно, называть функции/модули/пути. Ответ только по-русски: «сначала …, затем …, поэтому на экране …».

Актуальная копия на момент выгрузки в справочник. При расхождении с живой системой приоритет у поведения и карточки метода в системе.

`python
from __future__ import annotations
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


def parse_decimal_value(value: Any) -> Decimal:
    """Число в Decimal: строки и целые точно, float без лишнего хвоста."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise ValueError(f"недопустимое числовое значение: {value!r}")
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        text = format(value, ".15g")
        if "e" in text or "E" in text:
            text = format(value, ".15f").rstrip("0").rstrip(".")
        return Decimal(text if text else "0")
    if isinstance(value, str):
        text = value.strip().replace(",", ".")
        if not text:
            raise ValueError("пустое числовое значение")
        return Decimal(text)
    raise ValueError(f"не удалось преобразовать в число: {value!r}")


def round_decimal_half_up(value: Any, decimal_places: int) -> Decimal:
    """Округление до N знаков после запятой, 0.5 вверх, как при ручном счёте."""
    places = int(decimal_places)
    quant = Decimal("1") if places == 0 else Decimal("0.1") ** places
    return parse_decimal_value(value).quantize(quant, rounding=ROUND_HALF_UP)


def _formula_variable_value(value: Any) -> Decimal:
    """Значение переменной формулы: ввод пользователя или округлённый промежуточный шаг."""
    return parse_decimal_value(value)


def _eval_numeric_result(result: Any) -> Decimal:
    """Привести результат формулы к Decimal; иначе ValueError."""
    if isinstance(result, Decimal):
        return result
    if isinstance(result, (int, float)):
        return parse_decimal_value(result)
    raise ValueError(f"формула вернула не число: {result!r}")


def _round_half_up(value, ndigits=0):
    """Округляет число по правилу 0.5 вверх (для round() внутри формул)."""
    return round_decimal_half_up(value, ndigits)


def round_significant_half_up(value: Any, significant_figures: int) -> Decimal:
    """Округление до N значащих цифр, 0.5 вверх."""
    sf = int(significant_figures)
    if sf <= 0:
        raise ValueError(f"число значащих цифр должно быть положительным: {significant_figures}")
    d = parse_decimal_value(value)
    if d.is_zero():
        return Decimal("0")
    quant_exp = d.adjusted() - sf + 1
    quant = Decimal("1").scaleb(quant_exp)
    return d.quantize(quant, rounding=ROUND_HALF_UP)


def count_fractional_decimal_places(value: Any) -> int:
    """Число знаков после запятой у числа в обычной записи (не в экспоненциальной)."""
    d = parse_decimal_value(value)
    if d.is_zero():
        return 0
    exponent = d.as_tuple().exponent
    if not isinstance(exponent, int) or exponent >= 0:
        return 0
    return -exponent


def round_result_by_error_significant(
    result: Any,
    measurement_error: Any,
    significant_figures: int,
) -> tuple[Decimal, Decimal]:
    """Округлить погрешность до N значащих цифр и итог до того же числа знаков после запятой."""
    error_rounded = round_significant_half_up(measurement_error, significant_figures)
    places = count_fractional_decimal_places(error_rounded)
    result_rounded = round_decimal_half_up(result, places)
    return result_rounded, error_rounded


def evaluate_raw_measurement_error(
    research_method: dict[str, Any],
    variables: dict[str, Any],
    result_for_formula: Any,
) -> Decimal | None:
    """Посчитать сырую погрешность метода (до округления под знаки итога)."""
    error_config = research_method.get("measurement_error") or {}
    error_type = error_config.get("type")
    if not error_type:
        return None
    if error_type == "fixed":
        return parse_decimal_value(error_config["value"])
    if error_type == "formula":
        error_variables = dict(variables)
        error_variables["result"] = result_for_formula
        return parse_decimal_value(evaluate_formula(error_config["value"], error_variables))
    logger.warning("Неподдерживаемый тип погрешности: %s", error_type)
    return Decimal("0")


def _round_to_multiple(number: Any, multiple: Any) -> Decimal:
    """Округляет число до ближайшего кратного заданному числу."""
    try:
        d = parse_decimal_value(number)
        m = parse_decimal_value(multiple)
        quotient = (d / m).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return quotient * m
    except (ArithmeticError, InvalidOperation, KeyError, TypeError, ValueError, ZeroDivisionError) as e:
        raise ValueError(f"Ошибка при округлении до кратного: {e!s}") from e


def round_value_by_params(
    value: Any,
    rounding_type: str | None = None,
    rounding_decimal: Any = None,
    threshold_table_values: dict[str, Any] | None = None,
    variables: dict[str, Any] | None = None,
) -> Any:
    """Округляет значение по типу: decimal, multiple или threshold_table."""
    try:
        if value is None:
            return value

        value = parse_decimal_value(value.replace(",", ".")) if isinstance(value, str) else parse_decimal_value(value)

        if rounding_type == "threshold_table":
            if not threshold_table_values or not isinstance(threshold_table_values, dict) or not variables:
                logger.error("Отсутствуют необходимые параметры для табличного округления")
                return value

            target_variable = threshold_table_values.get("target_variable")
            higher_variable = threshold_table_values.get("higher_variable")
            lower_variable = threshold_table_values.get("lower_variable")
            formula = threshold_table_values.get("formula")

            if (
                not isinstance(target_variable, str)
                or not isinstance(higher_variable, str)
                or not isinstance(lower_variable, str)
                or not isinstance(formula, str)
                or not target_variable
                or not higher_variable
                or not lower_variable
                or not formula
            ):
                logger.error("Не все необходимые переменные определены")
                return value

            try:
                target_value = parse_decimal_value(variables.get(target_variable, "0"))
                formula_value = parse_decimal_value(variables.get(formula, "0"))
                higher_value = parse_decimal_value(variables.get(higher_variable, "0"))
                lower_value = parse_decimal_value(variables.get(lower_variable, "0"))

                logger.debug("Значения для сравнения:")
                logger.debug(f"{target_variable}: {target_value}")
                logger.debug(f"{formula}: {formula_value}")
                logger.debug(f"{higher_variable}: {higher_value}")
                logger.debug(f"{lower_variable}: {lower_value}")

            except (ValueError, TypeError) as e:
                logger.error(f"Ошибка преобразования значений: {e!s}")
                return value

            if formula_value < target_value:
                logger.debug(f"formula_value ({formula_value}) < target_value ({target_value})")
                logger.debug(f"Выбрано верхнее значение: {higher_value}")
                return higher_value

            logger.debug(f"formula_value ({formula_value}) >= target_value ({target_value})")
            logger.debug(f"Выбрано нижнее значение: {lower_value}")
            return lower_value

        if rounding_type == "multiple":
            if not rounding_decimal:
                return value
            return _round_to_multiple(value, rounding_decimal)

        if rounding_type == "decimal":
            if rounding_decimal is None:
                return value
            return round_decimal_half_up(value, rounding_decimal)

        return value

    except (ValueError, TypeError) as e:
        logger.error(f"Ошибка в round_value: {e!s}")
        return value


def round_result(result, rounding_type, rounding_decimal):
    """Округляет результат по заданному типу и количеству знаков."""
    if rounding_type == "decimal":
        return round_decimal_half_up(result, rounding_decimal)
    if rounding_type == "significant":
        return round_significant_half_up(result, rounding_decimal)
    raise ValueError(f"неподдерживаемый тип округления результата: {rounding_type}")


def _replace_subscript_digits(text):
    """Заменяет подстрочные символы на обычные."""
    subscript_map = {
        "₀": "0",
        "₁": "1",
        "₂": "2",
        "₃": "3",
        "₄": "4",
        "₅": "5",
        "₆": "6",
        "₇": "7",
        "₈": "8",
        "₉": "9",
        "ₐ": "a",
        "ₑ": "e",
        "ₕ": "h",
        "ᵢ": "i",
        "ⱼ": "j",
        "ₖ": "k",
        "ₗ": "l",
        "ₘ": "m",
        "ₙ": "n",
        "ₒ": "o",
        "ₚ": "p",
        "ᵣ": "r",
        "ₛ": "s",
        "ₜ": "t",
        "ᵤ": "u",
        "ᵥ": "v",
        "ₓ": "x",
        "ᵦ": "β",
        "ᵧ": "γ",
        "ᵨ": "ρ",
        "ᵩ": "φ",
        "ᵪ": "χ",
    }

    result = text
    for subscript, normal in subscript_map.items():
        result = result.replace(subscript, normal)
    return result


_FORMULA_NUMBER_RE = re.compile(r"(?<![\w.])(-?\d+\.\d+|-?\d+\.|-?\.\d+|-?\d+)(?![\w.])")
_FORMULA_EVAL_ERRORS = (
    ArithmeticError,
    InvalidOperation,
    KeyError,
    SyntaxError,
    TypeError,
    ValueError,
    ZeroDivisionError,
)


def _normalize_formula_text(formula: str) -> str:
    """Нормализовать текст формулы: подстрочные символы и знаки ×/÷."""
    text = _replace_subscript_digits(formula)
    return text.replace("×", "*").replace("÷", "/")


def _decimalize_formula_literals(formula: str) -> str:
    """Числовые литералы в формуле становятся Decimal, чтобы не смешивать float и Decimal."""

    def repl(match: re.Match[str]) -> str:
        return f"Decimal('{match.group(1)}')"

    return _FORMULA_NUMBER_RE.sub(repl, formula)


def _formula_safe_dict(decimal_vars: dict[str, Decimal]) -> dict[str, Any]:
    """Собрать безопасный namespace для eval формулы (без builtins + Decimal/math)."""
    return {
        "__builtins__": {},
        "Decimal": Decimal,
        "abs": abs,
        "pow": pow,
        "round": _round_half_up,
        "max": max,
        "min": min,
        **decimal_vars,
    }


def _split_top_level(formula: str, separator: str) -> list[str]:
    """Разбить формулу по разделителю только вне скобок."""
    parts: list[str] = []
    depth = 0
    start = 0
    index = 0
    sep_len = len(separator)
    while index < len(formula):
        char = formula[index]
        if char == "(":
            depth += 1
            index += 1
            continue
        if char == ")":
            depth -= 1
            index += 1
            continue
        if depth == 0 and formula.startswith(separator, index):
            parts.append(formula[start:index].strip())
            index += sep_len
            start = index
            continue
        index += 1
    parts.append(formula[start:].strip())
    return parts


def _unwrap_outer_parens(expression: str) -> str:
    """Снять пары внешних скобок, охватывающих всё выражение."""
    text = expression.strip()
    while text.startswith("(") and text.endswith(")"):
        depth = 0
        wraps_all = True
        for index, char in enumerate(text):
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0 and index != len(text) - 1:
                    wraps_all = False
                    break
                if depth < 0:
                    wraps_all = False
                    break
        if not wraps_all or depth != 0:
            break
        text = text[1:-1].strip()
    return text


def _substitute_formula_variables(formula: str, variables: dict[str, Any]) -> str:
    """Подставить значения переменных целиком, не ломая слова вроде or/and."""
    text = formula
    names = sorted(
        {_replace_subscript_digits(name) for name in variables} | set(variables),
        key=len,
        reverse=True,
    )
    values_by_token: dict[str, str] = {}
    for name, value in variables.items():
        if isinstance(value, str):
            value = value.strip().replace(",", ".")
        value_text = str(value)
        values_by_token[name] = value_text
        values_by_token[_replace_subscript_digits(name)] = value_text
    for token in names:
        value_text = values_by_token.get(token)
        if value_text is None:
            continue
        pattern = re.compile(rf"(?<![\w]){re.escape(token)}(?![\w])", re.UNICODE)
        text = pattern.sub(value_text, text)
    return text


def evaluate_formula(formula, variables, is_condition=False, range_calculation=None, rounding_params=None):
    """Вычисляет результат формулы."""
    try:
        formula = _normalize_formula_text(formula)

        # Если есть диапазонный расчёт, сразу его применяем
        if not is_condition and range_calculation and "ranges" in range_calculation:
            # Создаем словарь переменных для диапазонного расчёта
            decimal_vars = {}
            for name, value in variables.items():
                try:
                    new_name = _replace_subscript_digits(name)
                    decimal_vars[new_name] = _formula_variable_value(value)
                except (ArithmeticError, InvalidOperation, KeyError, TypeError, ValueError, ZeroDivisionError) as e:
                    raise ValueError(f"Ошибка преобразования значения {name} = {value} в число: {e!s}") from e

            safe_dict = _formula_safe_dict(decimal_vars)

            # Проверяем каждый диапазон
            for range_item in range_calculation["ranges"]:
                # Сначала разбиваем условие на части по or
                or_conditions = range_item["condition"].split(" or ")
                any_or_condition_met = False

                for or_condition in or_conditions:
                    # Разбиваем каждое or-условие на and-условия
                    and_conditions = or_condition.strip().split(" and ")
                    all_and_conditions_met = True

                    for and_condition in and_conditions:
                        and_condition = and_condition.strip().strip("()")  # Убираем скобки
                        condition_result = evaluate_formula(and_condition, variables, is_condition=True)
                        if not condition_result:
                            all_and_conditions_met = False
                            break

                    if all_and_conditions_met:
                        any_or_condition_met = True
                        break

                if any_or_condition_met:
                    range_formula = _normalize_formula_text(range_item["formula"])
                    prepared = _decimalize_formula_literals(range_formula)
                    return _eval_numeric_result(eval(prepared, {"__builtins__": None}, safe_dict))

            # Если ни одно условие не выполнилось, возвращаем 0
            return Decimal("0")

        # Проверяем, является ли формула простым числом
        try:
            return parse_decimal_value(formula.strip().replace(",", "."))
        except (ArithmeticError, InvalidOperation, KeyError, TypeError, ValueError, ZeroDivisionError):
            pass

        # Создаем словарь переменных для обычного расчёта
        decimal_vars = {}
        for name, value in variables.items():
            try:
                new_name = _replace_subscript_digits(name)
                decimal_vars[new_name] = _formula_variable_value(value)
            except (ArithmeticError, InvalidOperation, KeyError, TypeError, ValueError, ZeroDivisionError) as e:
                raise ValueError(f"Ошибка преобразования значения {name} = {value} в число: {e!s}") from e

        safe_dict = _formula_safe_dict(decimal_vars)

        if is_condition:
            formula = _unwrap_outer_parens(formula)
            or_conditions = _split_top_level(formula, " or ")
            if len(or_conditions) > 1:
                return any(
                    bool(evaluate_formula(or_condition, variables, is_condition=True)) for or_condition in or_conditions
                )
            and_conditions = _split_top_level(formula, " and ")
            if len(and_conditions) > 1:
                return all(
                    bool(evaluate_formula(and_condition, variables, is_condition=True))
                    for and_condition in and_conditions
                )
            for operator in ["<=", ">=", ">", "<", "="]:
                if operator in formula:
                    left, right = formula.split(operator, 1)
                    left_result = _eval_numeric_result(
                        eval(
                            _decimalize_formula_literals(left),
                            {"__builtins__": None},
                            safe_dict,
                        )
                    )
                    right_result = _eval_numeric_result(
                        eval(
                            _decimalize_formula_literals(right),
                            {"__builtins__": None},
                            safe_dict,
                        )
                    )

                    if operator == "<=":
                        return left_result <= right_result
                    if operator == ">=":
                        return left_result >= right_result
                    if operator == ">":
                        return left_result > right_result
                    if operator == "<":
                        return left_result < right_result
                    return left_result == right_result

            raise ValueError(f"Неподдерживаемый оператор сравнения в формуле: {formula}")
        else:
            prepared = _decimalize_formula_literals(formula)
            result = _eval_numeric_result(eval(prepared, {"__builtins__": None}, safe_dict))

            # Применяем округление, если заданы параметры
            if rounding_params:
                if rounding_params.get("use_multiple_rounding"):
                    multiple_raw = rounding_params.get("multiple_value")
                    rounding_type = rounding_params.get("rounding_type")
                    if rounding_type == "multiple" or multiple_raw not in (None, ""):
                        multiple = parse_decimal_value(multiple_raw or "1")
                        result = _round_to_multiple(result, multiple)
                    elif rounding_type in ("decimal", "significant") and (
                        rounding_params.get("rounding_decimal") is not None
                    ):
                        result = round_result(
                            result,
                            rounding_type,
                            rounding_params.get("rounding_decimal"),
                        )
                elif (
                    rounding_params.get("rounding_type")
                    in (
                        "decimal",
                        "significant",
                    )
                    and rounding_params.get("rounding_decimal") is not None
                ):
                    result = round_result(
                        result,
                        rounding_params.get("rounding_type"),
                        rounding_params.get("rounding_decimal"),
                    )

            return result

    except _FORMULA_EVAL_ERRORS as e:
        raise ValueError(f"Ошибка при вычислении формулы '{formula}': {e!s}") from e


def _format_step_decimal(value: Decimal, decimal_places: int | None = None) -> str:
    """Число для отображения в шагах повторяемости."""
    if decimal_places is not None:
        rounded = round_decimal_half_up(value, decimal_places)
        return format(rounded, "f").replace(".", ",")
    text = format(value.normalize(), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _format_formula_numbers_for_display(formula: str, decimal_places: int) -> str:
    """Показать все числа формулы с заданным числом знаков после запятой."""

    def repl(match: re.Match[str]) -> str:
        raw = match.group(1).replace(",", ".")
        try:
            rounded = round_decimal_half_up(Decimal(raw), decimal_places)
        except (InvalidOperation, ValueError):
            return match.group(0)
        return format(rounded, "f")

    return _FORMULA_NUMBER_RE.sub(repl, formula)


def _build_convergence_steps_tree(
    expression: str,
    safe_dict: dict[str, Any],
    display_decimal_places: int | None = None,
) -> dict[str, Any] | None:
    """Собрать дерево шагов повторяемости с учётом скобок у and/or."""
    text = _unwrap_outer_parens(expression)
    or_parts = _split_top_level(text, " or ")
    if len(or_parts) > 1:
        steps = []
        for or_part in or_parts:
            and_parts = _split_top_level(_unwrap_outer_parens(or_part), " and ")
            if len(and_parts) > 1:
                and_steps = []
                for and_part in and_parts:
                    step = _calculate_single_condition(
                        _unwrap_outer_parens(and_part),
                        safe_dict,
                        display_decimal_places,
                    )
                    if step:
                        and_steps.append(step)
                if and_steps:
                    steps.append({"type": "and", "conditions": and_steps})
                continue
            step = _calculate_single_condition(
                _unwrap_outer_parens(or_part),
                safe_dict,
                display_decimal_places,
            )
            if step:
                steps.append({"type": "single", "condition": step})
        return {"type": "or", "steps": steps} if steps else None

    and_parts = _split_top_level(text, " and ")
    if len(and_parts) > 1:
        steps = []
        for and_part in and_parts:
            nested = _build_convergence_steps_tree(and_part, safe_dict, display_decimal_places)
            if nested is None:
                continue
            if nested.get("type") == "single" and nested.get("step"):
                steps.append(nested["step"])
            elif nested.get("type") == "and" and nested.get("steps"):
                steps.extend(nested["steps"])
            elif nested.get("type") == "or":
                # Вложенный or внутри and: оставляем как один элемент-группу в списке and.
                steps.append(nested)
            else:
                steps.append(nested)
        return {"type": "and", "steps": steps} if steps else None

    step = _calculate_single_condition(text, safe_dict, display_decimal_places)
    if step:
        return {"type": "single", "step": step}
    return None


def calculate_convergence_steps(formula, variables, display_decimal_places: int | None = None):
    """Вычислить шаги расчёта повторяемости."""
    try:
        normalized_formula = _normalize_formula_text(formula)
        step1 = _substitute_formula_variables(normalized_formula, variables)
        return _build_convergence_steps_tree(step1, _formula_safe_dict({}), display_decimal_places)
    except _FORMULA_EVAL_ERRORS as e:
        logger.error(f"Ошибка при вычислении шагов повторяемости: {e!s}")
        return None


def _calculate_single_condition(condition, safe_dict, display_decimal_places: int | None = None):
    """Вычислить шаги для одиночного условия."""
    for operator in ["<=", ">=", ">", "<", "="]:
        if operator in condition:
            left, right = condition.split(operator, 1)
            try:
                left_prepared = _decimalize_formula_literals(left.strip())
                right_prepared = _decimalize_formula_literals(right.strip())
                left_result = _eval_numeric_result(eval(left_prepared, {"__builtins__": None}, safe_dict))
                right_result = _eval_numeric_result(eval(right_prepared, {"__builtins__": None}, safe_dict))

                left_str = _format_step_decimal(left_result, display_decimal_places)
                right_str = _format_step_decimal(right_result, display_decimal_places)
                original = condition
                if display_decimal_places is not None:
                    original = _format_formula_numbers_for_display(condition, display_decimal_places)

                return {
                    "original": original.replace("*", "×").replace("/", "÷"),
                    "evaluated": f"{left_str}{operator}{right_str}",
                }
            except _FORMULA_EVAL_ERRORS as e:
                logger.error(f"Ошибка при вычислении условия {condition}: {e!s}")
                return None
    return None


def get_pressure_correction_coefficient(patm):
    """Определяет коэффициент поправки на атмосферное давление для фракционного состава."""
    try:
        patm_value = parse_decimal_value(patm)

        if (patm_value < 750 and patm_value >= 740) or (patm_value > 770 and patm_value <= 780):
            return 1
        if (patm_value < 740 and patm_value >= 730) or (patm_value > 780 and patm_value <= 790):
            return 2
        if (patm_value < 730 and patm_value >= 720) or (patm_value > 790 and patm_value <= 800):
            return 3
        return 0
    except (ValueError, TypeError):
        return 0


def get_temperature_correction_table():
    """Возвращает таблицу поправок на температуру для фракционного состава."""
    return {
        (11, 20): 0.35,
        (21, 30): 0.36,
        (31, 40): 0.37,
        (41, 50): 0.38,
        (51, 60): 0.39,
        (61, 70): 0.41,
        (71, 80): 0.42,
        (81, 90): 0.43,
        (91, 100): 0.44,
        (101, 110): 0.45,
        (111, 120): 0.47,
        (121, 130): 0.48,
        (131, 140): 0.49,
        (141, 150): 0.50,
        (151, 160): 0.51,
        (161, 170): 0.53,
        (171, 180): 0.54,
        (181, 190): 0.55,
        (191, 200): 0.56,
        (201, 210): 0.57,
        (211, 220): 0.59,
        (221, 230): 0.60,
        (231, 240): 0.61,
        (241, 250): 0.62,
        (251, 260): 0.63,
        (261, 270): 0.65,
        (271, 280): 0.66,
        (281, 290): 0.67,
        (291, 300): 0.68,
        (301, 310): 0.69,
        (311, 320): 0.71,
        (321, 330): 0.72,
        (331, 340): 0.73,
        (341, 350): 0.74,
        (351, 360): 0.75,
    }


def get_temperature_correction(temperature, patm):
    """Определяет поправку на температуру для фракционного состава."""
    try:
        temp_value = parse_decimal_value(temperature)

        if temp_value > 360:
            return Decimal("0")

        pressure_coeff = get_pressure_correction_coefficient(patm)
        if pressure_coeff == 0:
            return Decimal("0")

        correction_table = get_temperature_correction_table()

        for (min_temp, max_temp), correction_value in correction_table.items():
            if min_temp <= temp_value <= max_temp:
                final_correction = Decimal(str(correction_value)) * pressure_coeff

                patm_value = parse_decimal_value(patm)
                if patm_value > 770:
                    return -final_correction
                if patm_value < 750:
                    return final_correction
                return Decimal("0")

        return Decimal("0")
    except (ValueError, TypeError):
        return Decimal("0")


def get_temperature_correction_table_per_kpa() -> dict[tuple[int, int], Decimal]:
    """Таблица 3 ГОСТ 2177: поправка на каждые 10³ Па."""
    return {
        (10, 30): Decimal("0.26"),
        (30, 50): Decimal("0.29"),
        (50, 70): Decimal("0.30"),
        (70, 90): Decimal("0.32"),
        (90, 110): Decimal("0.34"),
        (110, 130): Decimal("0.35"),
        (130, 150): Decimal("0.38"),
        (150, 170): Decimal("0.39"),
        (170, 190): Decimal("0.41"),
        (190, 210): Decimal("0.43"),
        (210, 230): Decimal("0.44"),
        (230, 250): Decimal("0.46"),
        (250, 270): Decimal("0.48"),
        (270, 290): Decimal("0.50"),
        (290, 310): Decimal("0.52"),
        (310, 330): Decimal("0.53"),
        (330, 350): Decimal("0.56"),
        (350, 370): Decimal("0.57"),
        (370, 390): Decimal("0.59"),
        (390, 410): Decimal("0.60"),
    }


def get_temperature_correction_table_per_10mmhg() -> dict[tuple[int, int], Decimal]:
    """Таблица 3 ГОСТ 2177: поправка на каждые 10 мм рт. ст.."""
    return {
        (10, 30): Decimal("0.35"),
        (30, 50): Decimal("0.38"),
        (50, 70): Decimal("0.40"),
        (70, 90): Decimal("0.42"),
        (90, 110): Decimal("0.45"),
        (110, 130): Decimal("0.47"),
        (130, 150): Decimal("0.50"),
        (150, 170): Decimal("0.52"),
        (170, 190): Decimal("0.54"),
        (190, 210): Decimal("0.57"),
        (210, 230): Decimal("0.59"),
        (230, 250): Decimal("0.62"),
        (250, 270): Decimal("0.64"),
        (270, 290): Decimal("0.66"),
        (290, 310): Decimal("0.69"),
        (310, 330): Decimal("0.71"),
        (330, 350): Decimal("0.74"),
        (350, 370): Decimal("0.76"),
        (370, 390): Decimal("0.78"),
        (390, 410): Decimal("0.81"),
    }


def _lookup_table3_coeff(temperature: Decimal, table: dict[tuple[int, int], Decimal]) -> Decimal | None:
    """Найти коэффициент таблицы 3 для температуры."""
    for (min_temp, max_temp), coeff in table.items():
        if Decimal(min_temp) <= temperature <= Decimal(max_temp):
            return coeff
    return None


def get_temperature_correction_kpa(
    temperature: Any,
    patm_kpa: Any,
    *,
    use_10mmhg_column: bool = False,
) -> Decimal:
    """Поправка температуры по табл. 3: (101,3 − P)·k, как в xlsx УМТСиК.

    P — в кПа. Колонка k — «на 10³ Па» либо «на 10 мм рт. ст.» (лист КГС).
    """
    try:
        temp_value = parse_decimal_value(temperature)
        patm_value = parse_decimal_value(patm_kpa)
        if temp_value > 410:
            return Decimal("0")
        table = (
            get_temperature_correction_table_per_10mmhg()
            if use_10mmhg_column
            else get_temperature_correction_table_per_kpa()
        )
        coeff = _lookup_table3_coeff(temp_value, table)
        if coeff is None:
            return Decimal("0")
        return (Decimal("101.3") - patm_value) * coeff
    except (ValueError, TypeError, InvalidOperation):
        return Decimal("0")
`
