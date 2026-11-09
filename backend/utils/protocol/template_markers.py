from __future__ import annotations
import base64
import contextlib
from copy import copy
from io import BytesIO
from math import ceil
import re
import openpyxl
from openpyxl.styles import Alignment, Font
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.worksheet.cell_range import CellRange
from openpyxl.worksheet.dimensions import RowDimension
from openpyxl.worksheet.worksheet import Worksheet
from core.logger import logger
from utils.calculation.result_display import get_chloride_salts_result_display
from utils.excel_typing import as_writable_cell

DEFAULT_ROW_HEIGHT = 21  # Стандартная высота строки в пикселях

# Константы для расчёта размеров текста
FONT_SIZE_PIXELS = 11  # Размер шрифта в пикселях (Times New Roman 11pt)
CHAR_WIDTH_PIXELS = 7.4  # Примерная ширина символа в пикселях
LINE_HEIGHT_PIXELS = 21  # Высота строки в пикселях
PIXELS_TO_POINTS = 0.75  # Коэффициент перевода пикселей в точки Excel

IF_LINE_PATTERN = re.compile(
    r"\{if\s+line\s+\{([^{}]*)\}\}",
    re.IGNORECASE,
)
IF_COL_PATTERN = re.compile(
    r"\{if\s+col\s+\{([^{}]*)\}\}",
    re.IGNORECASE,
)
IF_LINE_CONDITION_PATTERN = re.compile(
    r"(name_method|group_name)\s*=\s*[\"“«]([^\"”»]+)[\"”»]",
    re.IGNORECASE,
)
# «ГОСТ 33 (метод А)» → перенос скобок на новую строку при наличии метки {\n}.
_PARENTHETICAL_GROUP_RE = re.compile(r"\s+(\([^)]*\))")
IF_MULTIPLE_SAMPLES_MARKER = "{if multiple samples line}"
CELL_NEWLINE_MARKER = r"{\n}"
START_WIDTH_MARKER = "{{start_width}}"
END_WIDTH_MARKER = "{{end_width}}"
TABLE1_STRUCTURAL_MARKERS = (
    "{start_table1}",
    "{end_table1}",
    START_WIDTH_MARKER,
    END_WIDTH_MARKER,
    IF_MULTIPLE_SAMPLES_MARKER,
)


def _parse_method_group_conditions(condition_body: str) -> dict[str, str] | None:
    """Разбирает name_method/group_name из тела условия if line / if col."""
    conditions: dict[str, str] = {}
    for key, value in IF_LINE_CONDITION_PATTERN.findall(condition_body or ""):
        conditions[key.lower()] = value.strip()
    return conditions or None


def parse_if_line_condition(cell_text: str) -> dict[str, str] | None:
    """
    Разбирает условие {if line {...}} из текста ячейки.

    Возвращает словарь с ключами name_method и/или group_name либо None.
    """
    if not cell_text or not isinstance(cell_text, str):
        return None
    match = IF_LINE_PATTERN.search(cell_text)
    if not match:
        return None
    return _parse_method_group_conditions(match.group(1))


def parse_if_col_condition(cell_text: str) -> dict[str, str] | None:
    """
    Разбирает условие {if col {...}} из текста ячейки.

    Возвращает словарь с ключами name_method и/или group_name либо None.
    """
    if not cell_text or not isinstance(cell_text, str):
        return None
    match = IF_COL_PATTERN.search(cell_text)
    if not match:
        return None
    return _parse_method_group_conditions(match.group(1))


def strip_if_line_marker(cell_text: str) -> str:
    """Убирает маркер {if line {...}} из текста ячейки."""
    if not cell_text or not isinstance(cell_text, str):
        return cell_text
    return IF_LINE_PATTERN.sub("", cell_text).strip()


def strip_if_col_marker(cell_text: str) -> str:
    """Убирает маркер {if col {...}} из текста ячейки."""
    if not cell_text or not isinstance(cell_text, str):
        return cell_text
    return IF_COL_PATTERN.sub("", cell_text).strip()


def has_if_multiple_samples_marker(cell_text: str) -> bool:
    """Проверяет точный маркер {if multiple samples line}."""
    if not cell_text or not isinstance(cell_text, str):
        return False
    return IF_MULTIPLE_SAMPLES_MARKER in cell_text


def strip_if_multiple_samples_marker(cell_text: str) -> str:
    """Убирает маркер {if multiple samples line} из текста ячейки."""
    if not cell_text or not isinstance(cell_text, str):
        return cell_text
    return cell_text.replace(IF_MULTIPLE_SAMPLES_MARKER, "").strip()


def strip_width_markers(cell_text: str) -> str:
    """Убирает {{start_width}} / {{end_width}} из текста ячейки."""
    if not cell_text or not isinstance(cell_text, str):
        return cell_text
    return cell_text.replace(START_WIDTH_MARKER, "").replace(END_WIDTH_MARKER, "").strip()


def strip_table1_structural_markers(cell_text: str) -> str:
    """Убирает служебные метки таблицы 1 из текста ячейки."""
    if not cell_text or not isinstance(cell_text, str):
        return cell_text
    value = strip_if_line_marker(cell_text)
    value = strip_if_col_marker(value)
    value = strip_if_multiple_samples_marker(value)
    value = strip_width_markers(value)
    for marker in TABLE1_STRUCTURAL_MARKERS:
        value = value.replace(marker, "")
    return value.strip()


def strip_cell_newline_marker(cell_text: str) -> str:
    """Убирает служебную метку {\\n} из текста ячейки."""
    if not cell_text or not isinstance(cell_text, str):
        return cell_text
    return cell_text.replace(CELL_NEWLINE_MARKER, "").strip()


def format_measurement_method_display(text: str, *, break_parenthetical: bool) -> str:
    """Вернуть текст метода измерения; при флаге — фрагмент в скобках с новой строки."""
    if not break_parenthetical or not text:
        return text
    return _PARENTHETICAL_GROUP_RE.sub(r"\n\1", text)


def replace_measurement_method_placeholder(
    cell_text: str,
    measurement_method: str,
    *,
    marker: str = "{measurement_method}",
) -> tuple[str, str]:
    """
    Подставить marker в текст ячейки.

    Если в ячейке есть {\\n}, фрагмент в скобках переносится на новую строку
    (например «ГОСТ 33 (метод А)» → две строки), метка {\\n} удаляется.
    Без {\\n} текст остаётся в одну строку.
    """
    if marker not in cell_text:
        return cell_text, measurement_method
    break_parenthetical = CELL_NEWLINE_MARKER in cell_text
    display = format_measurement_method_display(
        measurement_method,
        break_parenthetical=break_parenthetical,
    )
    value = cell_text.replace(marker, display)
    if break_parenthetical:
        value = strip_cell_newline_marker(value)
    return value, display


def enable_wrap_text_if_multiline(cell, text: str) -> None:
    """Включить перенос текста в ячейке, если в значении есть перевод строки."""
    if not text or "\n" not in text:
        return
    current = cell.alignment
    if current is not None and current.wrap_text:
        return
    cell.alignment = Alignment(
        horizontal=current.horizontal if current else None,
        vertical=current.vertical if current else None,
        textRotation=current.textRotation if current else 0,
        wrap_text=True,
        shrinkToFit=current.shrinkToFit if current else None,
        indent=current.indent if current else 0,
    )


def normalize_protocol_label(value: str | None) -> str:
    """
    Нормализовать подпись метода/группы для сравнения с метками шаблона.

    Сводит ℃ / °C / °С / ˚C (и пробелы вокруг) к единому «°C», аналогично для F.
    """
    text = (value or "").strip()
    if not text:
        return ""
    text = text.replace("℃", "°C").replace("℉", "°F")
    text = re.sub(r"[°˚]\s*[CcСс]", "°C", text)
    text = re.sub(r"[°˚]\s*[Ff]", "°F", text)
    return re.sub(r"\s+", " ", text).strip()


def group_name_matches(required: str, actual: str) -> bool:
    """Сравнивает имена групп с нормализацией градусов и допуском продолжений."""
    required_norm = normalize_protocol_label(required)
    actual_norm = normalize_protocol_label(actual)
    if not required_norm or not actual_norm:
        return False
    if required_norm == actual_norm:
        return True
    return required_norm.startswith(actual_norm) or actual_norm.startswith(required_norm)


def format_measurement_error_value(error_value: str | None) -> str:
    """Форматирует погрешность для ячейки протокола (всегда «± N», с пробелом после знака)."""
    if error_value and error_value.startswith("-"):
        return error_value
    if error_value and error_value != "-":
        text = str(error_value).strip()
        if text.startswith("±"):
            rest = text[1:].lstrip()
            return f"± {rest}" if rest else "±"
        return f"± {text}"
    return "-"


def join_unique_values(values: list[str], separator: str = ", ") -> str:
    """Склеивает значения без дубликатов, сохраняя порядок первого появления."""
    unique: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        unique.append(text)
    return separator.join(unique)


def format_decimal_ru(value) -> str:
    """
    Форматирует десятичное число для отображения в русском формате.
    Заменяет точку на запятую, для отрицательных подставляет слово "минус",
    для целых не добавляет дробную часть (,0).
    """
    if value is None:
        return ""

    try:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return ""
            try:
                value = float(value)
            except ValueError:
                return value

        if isinstance(value, (int, float)):
            num = float(value)
            is_negative = num < 0
            abs_num = abs(num)
            is_integer = abs_num == int(abs_num)
            num_str = str(int(abs_num)) if is_integer else str(abs_num).replace(".", ",")
            return f"минус {num_str}" if is_negative else num_str

        return str(value)
    except Exception:  # noqa: BLE001
        return str(value)


MASS_FRACTION_OIL_DISPLAY_NAME = "Массовая доля нефти"
MFOIL_PROTOCOL_BELOW_TEXT = "менее 0,1"


def format_protocol_calculation_result(calc) -> str:
    """
    Для массовой доли нефти: при сохранённых нулях C и метках в input_data итог < 0,1
    в протоколе показываем как «менее 0,1» (согласовано с интерфейсом).

    Для хлористых солей: в БД число, подпись «менее 1,0» / «более 10,0» — в input_data.
    """
    inp = getattr(calc, "input_data", None)
    chloride_display = get_chloride_salts_result_display(inp)
    if chloride_display:
        return chloride_display

    base = format_decimal_ru(calc.result)
    rm = getattr(calc, "research_method", None)
    if rm is None:
        return base
    method_name = (getattr(rm, "name", None) or "").strip()
    in_mf_oil = method_name == MASS_FRACTION_OIL_DISPLAY_NAME
    if not in_mf_oil:
        for g in getattr(rm, "groups", None) or []:
            if (getattr(g, "name", None) or "").strip() == MASS_FRACTION_OIL_DISPLAY_NAME:
                in_mf_oil = True
                break
    if not in_mf_oil:
        return base
    inp = getattr(calc, "input_data", None)
    if not isinstance(inp, dict):
        return base
    if not inp.get("_mf_oil_display_labels"):
        return base
    raw = getattr(calc, "result", None)
    if raw is None:
        return base
    try:
        s = str(raw).strip().replace(",", ".")
        if "±" in s:
            s = s.split("±", 1)[0].strip()
        r = float(s)
    except (ValueError, TypeError):
        return base
    if r < 0.1:
        return MFOIL_PROTOCOL_BELOW_TEXT
    return base


def copy_cell_style(source_cell, target_cell):
    """Безопасное копирование стилей из одной ячейки в другую."""
    if not source_cell or not source_cell.has_style:
        return

    f = source_cell.font
    target_cell.font = Font(
        name=f.name,
        size=f.size,
        bold=f.bold,
        italic=f.italic,
        underline=f.underline,
        strike=f.strike,
        vertAlign=f.vertAlign,
        color="FF000000",
    )
    target_cell.fill = copy(source_cell.fill)
    target_cell.border = copy(source_cell.border)
    target_cell.alignment = copy(source_cell.alignment)
    target_cell.number_format = source_cell.number_format
    target_cell.protection = copy(source_cell.protection)


def copy_row_with_styles(
    source_sheet: Worksheet,
    target_sheet: Worksheet,
    source_row: int,
    target_row: int,
    max_col: int | None = None,
) -> None:
    """Копирует строку с сохранением стилей из исходного листа в целевой."""
    try:
        if max_col is None:
            max_col = get_row_copy_max_col(source_sheet, source_row)

        for col in range(1, max_col + 1):
            try:
                source_cell = source_sheet.cell(row=source_row, column=col)
                target_cell = target_sheet.cell(row=target_row, column=col)
                writable_cell = as_writable_cell(target_cell)
                if writable_cell is None:
                    continue
                writable_cell.value = source_cell.value
                copy_cell_style(source_cell, writable_cell)

            except Exception as cell_error:  # noqa: BLE001
                logger.error(f"Ошибка при копировании ячейки [{source_row}, {col}]: {cell_error!s}")
                continue

    except Exception as e:
        logger.error(f"Ошибка при копировании строки {source_row}: {e!s}")
        raise


def copy_row_dimension(
    source_sheet,
    target_sheet,
    source_row: int,
    target_row: int,
) -> None:
    """
    Копирует высоту и hidden строки.

    Индекс стиля строки (xf) из шаблона не переносится: он валиден только
    в styles.xml шаблона и ломает книгу при открытии в Excel.
    """
    if source_row not in source_sheet.row_dimensions:
        return
    src_dim = source_sheet.row_dimensions[source_row]
    tgt_dim = target_sheet.row_dimensions[target_row]
    if src_dim.height is not None:
        tgt_dim.height = src_dim.height
    tgt_dim.hidden = bool(src_dim.hidden)


def purge_sheet_cells_beyond(
    sheet,
    max_row: int,
    max_col: int,
) -> None:
    """Удаляет ячейки правее/ниже границы, чтобы не раздувать used range."""
    # Merge целиком за границей — убрать; частично выступающий — обрезать,
    # чтобы шапка A1:AA1 не пропала при печати до столбца T.
    for merged_range in list(sheet.merged_cells.ranges):
        if merged_range.min_row > max_row or merged_range.min_col > max_col:
            _safe_remove_merged_range(sheet, merged_range)
            continue
        if merged_range.max_row <= max_row and merged_range.max_col <= max_col:
            continue
        clipped = CellRange(
            min_col=merged_range.min_col,
            min_row=merged_range.min_row,
            max_col=min(merged_range.max_col, max_col),
            max_row=min(merged_range.max_row, max_row),
        )
        _safe_remove_merged_range(sheet, merged_range)
        if clipped.min_row == clipped.max_row and clipped.min_col == clipped.max_col:
            continue
        with contextlib.suppress(ValueError):
            sheet.merge_cells(str(clipped))
    for row_idx, col_idx in list(sheet._cells):
        if row_idx > max_row or col_idx > max_col:
            del sheet._cells[(row_idx, col_idx)]


def _safe_remove_merged_range(sheet, merged_range) -> None:
    """
    Убирает merge без падения, если ячейки-«рабы» уже удалены.

    sheet.unmerge_cells удаляет ключи из _cells и даёт KeyError,
    если часть диапазона уже вычищена.
    """
    with contextlib.suppress(KeyError, ValueError):
        sheet.merged_cells.remove(str(merged_range))


def sanitize_protocol_template_sheet(sheet, col_limit: int = 100) -> tuple[int, int]:
    """
    Обрезает «хвост» пустых стилизованных ячеек Excel.

    Иначе max_row/max_column раздуваются, и редактор
    шапки / генератор зависают на полном обходе листа.
    """
    last_row, last_col = get_template_content_bounds(sheet, col_limit)
    purge_sheet_cells_beyond(sheet, last_row, last_col)
    prune_column_dimensions_beyond(sheet, last_col)
    for row_idx in list(sheet.row_dimensions.keys()):
        if row_idx > last_row:
            del sheet.row_dimensions[row_idx]
    return last_row, last_col


def workbook_to_xlsx_bytes(workbook) -> bytes:
    """Сохраняет workbook openpyxl в bytes xlsx."""
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def load_sanitized_template_workbook(file_bytes: bytes):
    """Загружает xlsx шаблона и обрезает раздутый used range."""
    workbook = openpyxl.load_workbook(BytesIO(file_bytes))
    sanitize_protocol_template_sheet(workbook.active)
    return workbook


def decode_protocol_template_file(file_data: str | bytes) -> bytes:
    """Достаёт сырые bytes xlsx из base64 / пути / сырых байт шаблона."""
    try:
        return base64.b64decode(file_data)
    except Exception:  # noqa: BLE001
        try:
            with open(file_data, "rb") as f:
                return f.read()
        except Exception:  # noqa: BLE001  # noqa: BLE001
            if isinstance(file_data, bytes):
                return file_data
            return file_data.encode()


def copy_row_formatting(source_sheet, target_sheet, source_row, target_row, merged_cells_map=None):
    """Копирует все форматирование строки: стили, размеры и объединенные ячейки."""
    copy_row_dimension(source_sheet, target_sheet, source_row, target_row)

    copy_row_with_styles(source_sheet, target_sheet, source_row, target_row)

    if merged_cells_map is not None:
        for merged_range in source_sheet.merged_cells.ranges:
            if merged_range.min_row == source_row:
                new_range = CellRange(
                    min_col=merged_range.min_col,
                    min_row=target_row,
                    max_col=merged_range.max_col,
                    max_row=target_row + (merged_range.max_row - merged_range.min_row),
                )
                merged_cells_map.add(new_range)


def get_template_content_bounds(
    sheet,
    col_limit: int = 100,
) -> tuple[int, int]:
    """
    Возвращает последнюю строку и столбец с содержимым в шаблоне.

    Excel часто раздувает max_row/max_column из-за пустых отформатированных
    ячеек — поэтому есть верхний col_limit. Но sheet.max_column бывает
    занижен и не должен обрезать скан раньше col_limit: иначе {if col}
    правее (сера, закрытый тигель и т.п.) не находятся.
    """
    last_row = 1
    last_col = 1
    # Скан до col_limit, без min(..., sheet.max_column).
    max_col = col_limit

    for merged_range in sheet.merged_cells.ranges:
        last_row = max(last_row, merged_range.max_row)
        if merged_range.max_col <= max_col:
            last_col = max(last_col, merged_range.max_col)

    # Только существующие ячейки — sheet.cell() создаёт пустые и раздувает лист.
    for (row_num, col_num), cell in sheet._cells.items():
        if col_num > max_col or cell.value is None:
            continue
        last_row = max(last_row, row_num)
        last_col = max(last_col, col_num)

    return last_row, last_col


def get_row_last_used_col(
    sheet,
    row_num: int,
    min_col: int = 1,
    col_limit: int | None = None,
) -> int:
    """Возвращает последний столбец с значением в строке шаблона."""
    max_col = col_limit if col_limit is not None else 100
    last = min_col
    for col in range(min_col, max_col + 1):
        cell = sheet._cells.get((row_num, col))
        if cell is not None and cell.value is not None:
            last = col
    return last


def get_row_copy_max_col(
    sheet,
    row_num: int,
    col_limit: int | None = None,
) -> int:
    """Возвращает последний столбец строки, который нужно копировать."""
    limit = col_limit if col_limit is not None else 100
    max_col = get_row_last_used_col(sheet, row_num, col_limit=limit)
    for merged_range in sheet.merged_cells.ranges:
        if merged_range.min_row <= row_num <= merged_range.max_row:
            max_col = max(max_col, min(merged_range.max_col, limit))
    return max(max_col, 1)


def _cell_has_print_value(cell) -> bool:
    """Есть ли в ячейке непустое значение для печати."""
    if cell is None or cell.value is None:
        return False
    return not isinstance(cell.value, str) or bool(cell.value.strip())


def _cell_has_print_signal(cell) -> bool:
    """Есть ли значение или видимая граница — признак «живого» столбца печати."""
    if _cell_has_print_value(cell):
        return True
    border = getattr(cell, "border", None)
    if not border:
        return False
    return any(getattr(getattr(border, edge, None), "style", None) for edge in ("left", "right", "top", "bottom"))


def _trim_trailing_empty_print_cols(sheet, last_row: int, last_col: int) -> int:
    """Убрать справа столбцы без значений и границ (хвост пустых merge вроде U–AA)."""
    while last_col > 1:
        has_signal = False
        for row in range(1, last_row + 1):
            cell = sheet._cells.get((row, last_col))
            if cell is not None and _cell_has_print_signal(cell):
                has_signal = True
                break
        if has_signal:
            break
        last_col -= 1
    return last_col


def get_sheet_print_bounds(
    sheet,
    col_limit: int = 100,
    max_row: int | None = None,
) -> tuple[int, int]:
    """Возвращает границы листа для печати по данным и объединениям."""
    last_row = 1
    last_col = 1
    row_limit = max_row if max_row is not None else sheet.max_row
    # Не резать по sheet.max_column — он бывает занижен после упаковки table1.
    max_col = col_limit

    for merged_range in sheet.merged_cells.ranges:
        if merged_range.min_row > row_limit:
            continue
        last_row = max(last_row, min(merged_range.max_row, row_limit))
        if merged_range.max_col <= max_col:
            last_col = max(last_col, merged_range.max_col)

    for (row_num, col_num), cell in sheet._cells.items():
        if row_num > row_limit or col_num > max_col:
            continue
        if not _cell_has_print_value(cell):
            continue
        last_row = max(last_row, row_num)
        last_col = max(last_col, col_num)

    # Merge часто тянется в пустые столбцы справа и даёт лишние страницы вширь.
    last_col = _trim_trailing_empty_print_cols(sheet, min(last_row, row_limit), last_col)
    return last_row, last_col


def find_protocol_end_row(sheet) -> int | None:
    """Находит строку с фразой «конец протокола»."""
    phrase = "конец протокола"
    max_col = 100
    for row_num in range(1, sheet.max_row + 1):
        for col_num in range(1, max_col + 1):
            cell = sheet._cells.get((row_num, col_num))
            if cell is None or cell.value is None:
                continue
            if isinstance(cell.value, str) and phrase in cell.value.lower():
                return row_num
    return None


def _unmerge_ranges_below_row(sheet, end_row: int) -> None:
    """Снимает объединения целиком ниже указанной строки."""
    for merged_range in list(sheet.merged_cells.ranges):
        if merged_range.min_row > end_row:
            sheet.unmerge_cells(str(merged_range))


def _delete_rows_below(sheet, end_row: int) -> None:
    """Удаляет строки ниже конца протокола вместе с ячейками и оформлением."""
    if sheet.max_row <= end_row:
        return
    _unmerge_ranges_below_row(sheet, end_row)
    rows_to_delete = sheet.max_row - end_row
    sheet.delete_rows(end_row + 1, rows_to_delete)
    for row_idx in list(sheet.row_dimensions.keys()):
        if row_idx > end_row:
            del sheet.row_dimensions[row_idx]


def prune_column_dimensions_beyond(sheet, max_col: int) -> None:
    """Удаляет ширины столбцов правее границы содержимого."""
    for key in list(sheet.column_dimensions.keys()):
        try:
            col_idx = column_index_from_string(str(key))
        except ValueError:
            continue
        if col_idx > max_col:
            del sheet.column_dimensions[key]


# Размеры бумаги Excel (мм) для оценки числа страниц.
_PAPER_SIZE_MM: dict[int, tuple[float, float]] = {
    1: (215.9, 279.4),  # Letter
    8: (297.0, 420.0),  # A3
    9: (210.0, 297.0),  # A4
    11: (148.0, 210.0),  # A5
    13: (182.0, 257.0),  # B5 JIS / approx
}


def _excel_col_width_to_mm(width: float) -> float:
    """Перевести ширину столбца Excel (символы) в мм (приближение)."""
    # 1 единица ширины ≈ 7 px; 96 dpi → дюймы → мм.
    return (width * 7.0 / 96.0) * 25.4


def _excel_row_height_to_mm(height_pt: float) -> float:
    """Перевести высоту строки Excel (пункты) в мм."""
    return height_pt * 25.4 / 72.0


def _default_col_width(sheet) -> float:
    """Вернуть ширину столбца по умолчанию."""
    if sheet.sheet_format.defaultColWidth is not None:
        return float(sheet.sheet_format.defaultColWidth)
    return 8.43


def _default_row_height(sheet) -> float:
    """Вернуть высоту строки по умолчанию (пункты)."""
    if sheet.sheet_format.defaultRowHeight is not None:
        return float(sheet.sheet_format.defaultRowHeight)
    return 15.0


def _col_width_mm(sheet, col: int) -> float:
    """Ширина столбца в мм (0 если скрыт)."""
    letter = get_column_letter(col)
    dim = sheet.column_dimensions.get(letter)
    if dim is not None and dim.hidden:
        return 0.0
    width = _default_col_width(sheet)
    if dim is not None and dim.width is not None:
        width = float(dim.width)
    return _excel_col_width_to_mm(width)


def _row_height_mm(sheet, row: int) -> float:
    """Высота строки в мм (0 если скрыта)."""
    dim = sheet.row_dimensions.get(row)
    if dim is not None and dim.hidden:
        return 0.0
    height = _default_row_height(sheet)
    if dim is not None and dim.height is not None:
        height = float(dim.height)
    return _excel_row_height_to_mm(height)


def _sheet_content_size_mm(sheet, last_row: int, last_col: int) -> tuple[float, float]:
    """Оценить ширину и высоту области A1:last в мм."""
    width_mm = sum(_col_width_mm(sheet, col) for col in range(1, last_col + 1))
    height_mm = sum(_row_height_mm(sheet, row) for row in range(1, last_row + 1))
    return width_mm, height_mm


def _cumulative_splits_mm(sizes_mm: list[float], page_mm: float, used_scale: float) -> list[int]:
    """Вернуть 1-based границы кусков, где размер после scale уходит на следующую страницу."""
    if not sizes_mm or page_mm <= 0:
        return [len(sizes_mm)]
    limits: list[int] = []
    page_capacity = page_mm * 100.0 / max(used_scale, 1.0)
    acc = 0.0
    for idx, size in enumerate(sizes_mm, start=1):
        if acc > 0 and acc + size > page_capacity + 1e-6:
            limits.append(idx - 1)
            acc = 0.0
        acc += size
    if not limits or limits[-1] != len(sizes_mm):
        limits.append(len(sizes_mm))
    return limits


def _count_print_signals_in_block(
    sheet,
    row_from: int,
    row_to: int,
    col_from: int,
    col_to: int,
) -> tuple[int, int]:
    """Вернуть (ячеек_со_значением, ячеек_с_сигналом_включая_границы)."""
    with_value = 0
    with_signal = 0
    for row in range(row_from, row_to + 1):
        for col in range(col_from, col_to + 1):
            cell = sheet._cells.get((row, col))
            if cell is None:
                continue
            has_value = _cell_has_print_value(cell)
            if has_value:
                with_value += 1
                with_signal += 1
                continue
            if _cell_has_print_signal(cell):
                with_signal += 1
    return with_value, with_signal


def _analyze_print_page_grid_ordered(
    sheet,
    *,
    last_row: int,
    last_col: int,
    page_w_mm: float,
    page_h_mm: float,
    used_scale: float,
    page_order: str | None,
) -> list[dict[str, object]]:
    """Собрать страницы в порядке печати Excel и оценить заполненность."""
    col_widths = [_col_width_mm(sheet, col) for col in range(1, last_col + 1)]
    row_heights = [_row_height_mm(sheet, row) for row in range(1, last_row + 1)]
    col_limits = _cumulative_splits_mm(col_widths, page_w_mm, used_scale)
    row_limits = _cumulative_splits_mm(row_heights, page_h_mm, used_scale)
    if not col_limits:
        col_limits = [last_col]
    if not row_limits:
        row_limits = [last_row]
    col_limits[-1] = last_col
    row_limits[-1] = last_row

    col_bands: list[tuple[int, int]] = []
    prev = 0
    for end in col_limits:
        col_bands.append((prev + 1, end))
        prev = end
    row_bands: list[tuple[int, int]] = []
    prev = 0
    for end in row_limits:
        row_bands.append((prev + 1, end))
        prev = end

    order = (page_order or "downThenOver").lower()
    coords: list[tuple[int, int]] = []
    if order == "overthendown":
        for down_idx in range(len(row_bands)):
            for across_idx in range(len(col_bands)):
                coords.append((across_idx, down_idx))
    else:
        for across_idx in range(len(col_bands)):
            for down_idx in range(len(row_bands)):
                coords.append((across_idx, down_idx))

    pages: list[dict[str, object]] = []
    for page_no, (across_idx, down_idx) in enumerate(coords, start=1):
        col_start, col_end = col_bands[across_idx]
        row_start, row_end = row_bands[down_idx]
        with_value, with_signal = _count_print_signals_in_block(sheet, row_start, row_end, col_start, col_end)
        total_cells = max(1, (row_end - row_start + 1) * (col_end - col_start + 1))
        fill_pct = 100.0 * with_signal / total_cells
        pages.append(
            {
                "no": page_no,
                "across": across_idx + 1,
                "down": down_idx + 1,
                "rows": f"{row_start}-{row_end}",
                "cols": f"{get_column_letter(col_start)}-{get_column_letter(col_end)}",
                "values": with_value,
                "signals": with_signal,
                "fill_pct": fill_pct,
                "sparse": with_value == 0 or fill_pct < 2.0,
            }
        )
    return pages


def _find_width_overflow_column(
    sheet,
    last_col: int,
    page_w_mm: float,
    used_scale: float,
) -> tuple[int | None, float]:
    """Найти столбец, с которого контент не влезает в первую страницу по ширине."""
    capacity = page_w_mm * 100.0 / max(used_scale, 1.0)
    acc = 0.0
    for col in range(1, last_col + 1):
        w = _col_width_mm(sheet, col)
        if acc > 0 and acc + w > capacity + 1e-6:
            return col, acc
        acc += w
    return None, acc


def _printable_page_size_mm(sheet) -> tuple[float, float, str]:
    """Вернуть (ширина, высота) печатной области страницы в мм и подпись формата."""
    ps = sheet.page_setup
    paper_size = ps.paperSize if ps.paperSize is not None else 9
    paper_w, paper_h = _PAPER_SIZE_MM.get(int(paper_size), (210.0, 297.0))
    orientation = (ps.orientation or "portrait").lower()
    if orientation == "landscape":
        paper_w, paper_h = paper_h, paper_w

    margins = sheet.page_margins
    left = float(margins.left or 0) * 25.4
    right = float(margins.right or 0) * 25.4
    top = float(margins.top or 0) * 25.4
    bottom = float(margins.bottom or 0) * 25.4
    header = float(margins.header or 0) * 25.4
    footer = float(margins.footer or 0) * 25.4

    # Поля header/footer уже частично входят в top/bottom у Excel; берём max.
    usable_w = max(1.0, paper_w - left - right)
    usable_h = max(1.0, paper_h - max(top, header) - max(bottom, footer))
    paper_label = {1: "Letter", 8: "A3", 9: "A4", 11: "A5"}.get(int(paper_size), f"paperSize={paper_size}")
    return usable_w, usable_h, f"{paper_label}/{orientation}"


def _estimate_print_page_counts(
    content_w_mm: float,
    content_h_mm: float,
    page_w_mm: float,
    page_h_mm: float,
    *,
    scale: float | None,
    fit_to_width: int | None,
    fit_to_height: int | None,
    fit_to_page: bool,
) -> tuple[int, int, float, str]:
    """
    Оценить число страниц по ширине/высоте и итоговый scale %.

    Возвращает (pages_across, pages_down, used_scale_percent, mode_label).
    """
    if fit_to_page and (fit_to_width is not None or fit_to_height is not None):
        fw = int(fit_to_width) if fit_to_width is not None else 0
        fh = int(fit_to_height) if fit_to_height is not None else 0
        # 0 в Excel = «авто» (не ограничивать эту ось).
        scale_w = (page_w_mm * max(fw, 1) / content_w_mm * 100.0) if fw > 0 and content_w_mm > 0 else None
        scale_h = (page_h_mm * max(fh, 1) / content_h_mm * 100.0) if fh > 0 and content_h_mm > 0 else None
        if scale_w is not None and scale_h is not None:
            used_scale = min(scale_w, scale_h)
        elif scale_w is not None:
            used_scale = scale_w
        elif scale_h is not None:
            used_scale = scale_h
        else:
            used_scale = float(scale or 100)
        used_scale = max(10.0, min(used_scale, 400.0))
        scaled_w = content_w_mm * used_scale / 100.0
        scaled_h = content_h_mm * used_scale / 100.0
        pages_across = max(1, ceil(scaled_w / page_w_mm - 1e-6)) if fw <= 0 else max(1, fw)
        pages_down = max(1, ceil(scaled_h / page_h_mm - 1e-6)) if fh <= 0 else max(1, fh)
        # При fitToWidth=1 Excel сжимает ширину в 1 страницу.
        if fw == 1:
            pages_across = 1
            pages_down = max(1, ceil(scaled_h / page_h_mm - 1e-6))
        mode = f"fitToPage(w={fw or 'авто'}, h={fh or 'авто'})"
        return pages_across, pages_down, used_scale, mode

    used_scale = float(scale or 100)
    scaled_w = content_w_mm * used_scale / 100.0
    scaled_h = content_h_mm * used_scale / 100.0
    pages_across = max(1, ceil(scaled_w / page_w_mm - 1e-6))
    pages_down = max(1, ceil(scaled_h / page_h_mm - 1e-6))
    return pages_across, pages_down, used_scale, f"scale={used_scale:g}%"


def log_protocol_print_preview(sheet, *, last_row: int, last_col: int, end_row: int | None) -> None:
    """Залогировать оценку печати протокола: страницы, fit/scale, замечания."""
    print_area = sheet.print_area or "—"
    page_w, page_h, paper_label = _printable_page_size_mm(sheet)
    content_w, content_h = _sheet_content_size_mm(sheet, last_row, last_col)

    ps = sheet.page_setup
    fit_to_page = bool(getattr(getattr(sheet.sheet_properties, "pageSetUpPr", None), "fitToPage", False))
    pages_across, pages_down, used_scale, mode = _estimate_print_page_counts(
        content_w,
        content_h,
        page_w,
        page_h,
        scale=ps.scale,
        fit_to_width=ps.fitToWidth,
        fit_to_height=ps.fitToHeight,
        fit_to_page=fit_to_page,
    )
    total_pages = pages_across * pages_down
    page_order = ps.pageOrder or "downThenOver"

    overflow_col, width_before_mm = _find_width_overflow_column(sheet, last_col, page_w, used_scale)
    pages = _analyze_print_page_grid_ordered(
        sheet,
        last_row=last_row,
        last_col=last_col,
        page_w_mm=page_w,
        page_h_mm=page_h,
        used_scale=used_scale,
        page_order=page_order,
    )
    sparse_pages = [p for p in pages if p["sparse"]]

    issues: list[str] = []
    if end_row is None:
        issues.append("не найдена фраза «конец протокола»")
    if pages_across > 1:
        if overflow_col is not None:
            issues.append(
                f"по ширине {pages_across} стр. — контент шире страницы с столбца "
                f"{get_column_letter(overflow_col)} "
                f"(влезло ≈{width_before_mm:.0f} мм из {content_w:.0f} мм при scale≈{used_scale:.0f}%)"
            )
        else:
            issues.append(f"по ширине {pages_across} стр. — протокол может обрезаться/растягиваться вправо")
        if not fit_to_page or int(ps.fitToWidth or 0) != 1:
            issues.append("совет: fitToWidth=1 (вширь на 1 стр.) уберёт правый столбец пустых страниц")
    if sparse_pages:
        sparse_nos = ", ".join(str(p["no"]) for p in sparse_pages)
        issues.append(
            f"почти пустые страницы: {sparse_nos} (обычно правый/нижний квадрант из-за переполнения по ширине)"
        )
    if used_scale < 60:
        issues.append(f"сильное сжатие scale≈{used_scale:.0f}% — текст на печати может быть мелким")
    if content_w <= 1 or content_h <= 1:
        issues.append("почти пустая область печати")
    if last_col > 60 and sheet.max_column <= 60:
        issues.append(f"last_col={last_col}, но sheet.max_column={sheet.max_column} — возможна потеря правых столбцов")

    row_breaks = []
    try:
        row_breaks = sorted(int(b.id) for b in (sheet.row_breaks.brk or []) if b.id is not None)
    except Exception:  # noqa: BLE001
        row_breaks = []
    col_breaks = []
    try:
        col_breaks = sorted(int(b.id) for b in (sheet.col_breaks.brk or []) if b.id is not None)
    except Exception:  # noqa: BLE001
        col_breaks = []

    status = "OK" if not issues else "ЗАМЕЧАНИЯ"
    logger.info(
        f"[print] {status}: область={print_area}; бумага={paper_label}; "
        f"режим={mode}; scale≈{used_scale:.0f}%; pageOrder={page_order}; "
        f"контент≈{content_w:.0f}×{content_h:.0f} мм; страница≈{page_w:.0f}×{page_h:.0f} мм; "
        f"страниц≈{total_pages} (ширина×высота = {pages_across}×{pages_down}); "
        f"конец_протокола={'строка ' + str(end_row) if end_row else 'нет'}; "
        f"разрыв_строк={row_breaks or 'нет'}; разрыв_столбцов={col_breaks or 'нет'}"
    )
    if overflow_col is not None and pages_across > 1:
        logger.info(
            f"[print] переполнение_ширины: с_столбца={get_column_letter(overflow_col)}; "
            f"влезло_мм≈{width_before_mm:.0f}; всего_мм≈{content_w:.0f}; "
            f"ёмкость_стр≈{page_w * 100.0 / max(used_scale, 1.0):.0f} мм"
        )
    for page in pages:
        mark = "ПУСТАЯ/РЕДКАЯ" if page["sparse"] else "ок"
        logger.info(
            f"[print] стр.{page['no']}: сетка={page['across']}×{page['down']} "
            f"(across×down); строки={page['rows']}; столбцы={page['cols']}; "
            f"значений={page['values']}; сигналов={page['signals']}; "
            f"заполнение≈{page['fill_pct']:.1f}%; {mark}"
        )
    for issue in issues:
        logger.warning(f"[print] ⚠ {issue}")


def finalize_protocol_sheet(
    sheet,
    col_limit: int = 100,
) -> None:
    """Обрезает лист после «конец протокола» и задаёт область печати."""
    end_row = find_protocol_end_row(sheet)
    if end_row is not None:
        _delete_rows_below(sheet, end_row)
        last_row, last_col = get_sheet_print_bounds(sheet, col_limit, max_row=end_row)
        last_row = min(last_row, end_row)
    else:
        last_row, last_col = get_sheet_print_bounds(sheet, col_limit)

    if last_row < 1 or last_col < 1:
        logger.warning("[print] пустой лист — область печати не задана")
        return
    purge_sheet_cells_beyond(sheet, last_row, last_col)
    prune_column_dimensions_beyond(sheet, last_col)
    sheet.print_area = f"A1:{get_column_letter(last_col)}{last_row}"
    log_protocol_print_preview(sheet, last_row=last_row, last_col=last_col, end_row=end_row)


def apply_sheet_print_area(
    sheet,
    col_limit: int = 100,
) -> None:
    """Ограничивает область печати реальным содержимым листа."""
    finalize_protocol_sheet(sheet, col_limit)


def template_contains_marker(sheet, marker: str) -> bool:
    """Проверяет, есть ли метка в любом месте листа шаблона."""
    marker = marker.strip()
    last_row, last_col = get_template_content_bounds(sheet)
    for row_num in range(1, last_row + 1):
        for col_num in range(1, last_col + 1):
            cell_value = sheet.cell(row=row_num, column=col_num).value
            if cell_value and isinstance(cell_value, str) and marker in cell_value:
                return True
    return False


def copy_cell_block(
    source_sheet,
    target_sheet,
    source_col_start: int,
    source_col_end: int,
    source_row_start: int,
    source_row_end: int,
    target_col_start: int,
    target_row_start: int,
    merged_cells_map=None,
) -> None:
    """Копирует прямоугольный блок ячеек с сохранением стилей и объединений."""
    block_width = source_col_end - source_col_start + 1
    block_height = source_row_end - source_row_start + 1
    col_shift = target_col_start - source_col_start
    row_shift = target_row_start - source_row_start

    for row_offset in range(block_height):
        src_row = source_row_start + row_offset
        tgt_row = target_row_start + row_offset
        # Копируем только height/hidden, не весь RowDimension (ломает файл Excel).
        if src_row in source_sheet.row_dimensions:
            src_dim = source_sheet.row_dimensions[src_row]
            tgt_dim = target_sheet.row_dimensions[tgt_row]
            if src_dim.height is not None:
                tgt_dim.height = src_dim.height
            tgt_dim.hidden = bool(src_dim.hidden)
        for col_offset in range(block_width):
            src_col = source_col_start + col_offset
            tgt_col = target_col_start + col_offset
            src_cell = source_sheet.cell(row=src_row, column=src_col)
            tgt_cell = target_sheet.cell(row=tgt_row, column=tgt_col)
            tgt_cell.value = src_cell.value
            copy_cell_style(src_cell, tgt_cell)

    if merged_cells_map is None:
        return

    for merged_range in source_sheet.merged_cells.ranges:
        if (
            merged_range.min_col >= source_col_start
            and merged_range.max_col <= source_col_end
            and merged_range.min_row >= source_row_start
            and merged_range.max_row <= source_row_end
        ):
            new_range = CellRange(
                min_col=merged_range.min_col + col_shift,
                min_row=merged_range.min_row + row_shift,
                max_col=merged_range.max_col + col_shift,
                max_row=merged_range.max_row + row_shift,
            )
            merged_cells_map.add(new_range)


def copy_column_dimensions_range(
    source_sheet,
    target_sheet,
    source_col_start: int,
    source_col_end: int,
    target_col_start: int,
) -> None:
    """Копирует ширину столбцов из диапазона в смещённый диапазон."""
    block_width = source_col_end - source_col_start + 1
    block_default_letter = get_column_letter(source_col_start)
    block_default_width = None
    if block_default_letter in source_sheet.column_dimensions:
        block_default_width = source_sheet.column_dimensions[block_default_letter].width

    for offset in range(block_width):
        src_col = source_col_start + offset
        tgt_col = target_col_start + offset
        src_letter = get_column_letter(src_col)
        tgt_letter = get_column_letter(tgt_col)
        width = block_default_width
        if src_letter in source_sheet.column_dimensions:
            src_dim = source_sheet.column_dimensions[src_letter]
            if src_dim.width is not None:
                width = src_dim.width
        if width is None:
            continue
        target_sheet.column_dimensions[tgt_letter].width = width
        if src_letter in source_sheet.column_dimensions:
            target_sheet.column_dimensions[tgt_letter].hidden = source_sheet.column_dimensions[src_letter].hidden


def copy_column_dimensions(
    source_sheet,
    target_sheet,
    max_col: int | None = None,
):
    """
    Копирует размеры столбцов из исходного листа в целевой.

    Столбцы правее реального содержимого шаблона (случайные EN и т.п.)
    не копируются — иначе лист становится шире шаблона.
    """
    try:
        if max_col is None:
            _, content_col = get_template_content_bounds(source_sheet)
            max_col = max(content_col + 5, 40)
        for key, value in source_sheet.column_dimensions.items():
            try:
                col_idx = column_index_from_string(str(key))
            except ValueError:
                continue
            if col_idx > max_col:
                continue
            target_sheet.column_dimensions[key].width = value.width
            target_sheet.column_dimensions[key].hidden = value.hidden
    except Exception as e:  # noqa: BLE001
        logger.error(f"Ошибка при копировании размеров столбцов: {e!s}")


def copy_sheet_page_settings(source_sheet, target_sheet) -> None:
    """Копирует ориентацию, поля и прочие параметры печати из шаблона."""
    src_ps = source_sheet.page_setup
    tgt_ps = target_sheet.page_setup
    # Поля пишем в существующий page_setup листа, не подменяем объект целиком:
    # иначе openpyxl может потерять связь и ориентацию при сохранении.
    if src_ps.orientation:
        tgt_ps.orientation = src_ps.orientation
    if src_ps.paperSize is not None:
        tgt_ps.paperSize = src_ps.paperSize
    if src_ps.scale is not None:
        tgt_ps.scale = src_ps.scale
    if src_ps.fitToWidth is not None:
        tgt_ps.fitToWidth = src_ps.fitToWidth
    if src_ps.fitToHeight is not None:
        tgt_ps.fitToHeight = src_ps.fitToHeight
    if src_ps.pageOrder is not None:
        tgt_ps.pageOrder = src_ps.pageOrder
    if src_ps.firstPageNumber is not None:
        tgt_ps.firstPageNumber = src_ps.firstPageNumber
    if src_ps.useFirstPageNumber is not None:
        tgt_ps.useFirstPageNumber = src_ps.useFirstPageNumber
    if src_ps.horizontalDpi is not None:
        tgt_ps.horizontalDpi = src_ps.horizontalDpi
    if src_ps.verticalDpi is not None:
        tgt_ps.verticalDpi = src_ps.verticalDpi
    if src_ps.copies is not None:
        tgt_ps.copies = src_ps.copies
    if src_ps.blackAndWhite is not None:
        tgt_ps.blackAndWhite = src_ps.blackAndWhite
    if src_ps.draft is not None:
        tgt_ps.draft = src_ps.draft
    if src_ps.cellComments is not None:
        tgt_ps.cellComments = src_ps.cellComments

    target_sheet.page_margins = copy(source_sheet.page_margins)
    target_sheet.print_options = copy(source_sheet.print_options)

    src_fmt = source_sheet.sheet_format
    tgt_fmt = target_sheet.sheet_format
    if src_fmt.defaultColWidth is not None:
        tgt_fmt.defaultColWidth = src_fmt.defaultColWidth
    if src_fmt.defaultRowHeight is not None:
        tgt_fmt.defaultRowHeight = src_fmt.defaultRowHeight
    if src_fmt.customHeight is not None:
        tgt_fmt.customHeight = src_fmt.customHeight
    if src_fmt.zeroHeight is not None:
        tgt_fmt.zeroHeight = src_fmt.zeroHeight

    src_props = source_sheet.sheet_properties
    tgt_props = target_sheet.sheet_properties
    if src_props.filterMode is not None:
        tgt_props.filterMode = src_props.filterMode
    if src_props.pageSetUpPr is not None:
        tgt_props.pageSetUpPr = copy(src_props.pageSetUpPr)


def get_cell_width(sheet, row, col):
    """Получает ширину ячейки в пикселях, учитывая объединенные ячейки."""
    try:
        # Проверяем, является ли ячейка частью объединенной ячейки
        for merged_range in sheet.merged_cells.ranges:
            if (
                merged_range.min_row <= row <= merged_range.max_row
                and merged_range.min_col <= col <= merged_range.max_col
            ):
                # Вычисляем общую ширину объединенной ячейки
                total_width = 0
                for col_idx in range(merged_range.min_col, merged_range.max_col + 1):
                    if col_idx in sheet.column_dimensions:
                        col_width = sheet.column_dimensions[col_idx].width
                        if col_width:
                            # Переводим ширину столбца из единиц Excel в пиксели
                            # Примерно 7 пикселей на единицу ширины Excel
                            total_width += col_width * 7
                        else:
                            total_width += 64  # Стандартная ширина столбца
                    else:
                        total_width += 64
                return total_width

        # Если ячейка не объединена, возвращаем ширину столбца
        if col in sheet.column_dimensions:
            col_width = sheet.column_dimensions[col].width
            if col_width:
                return col_width * 7  # Переводим в пиксели
            else:
                return 64  # Стандартная ширина столбца
        else:
            return 64

    except Exception as e:  # noqa: BLE001
        logger.error(f"Ошибка при получении ширины ячейки [{row}, {col}]: {e!s}")
        return 64  # Возвращаем стандартную ширину в случае ошибки


def calculate_text_height(text, cell_width_pixels, font_size_pixels=FONT_SIZE_PIXELS):
    """Рассчитывает высоту текста в пикселях с учётом переноса строк."""
    if not text or not isinstance(text, str):
        return LINE_HEIGHT_PIXELS

    try:
        line_height = LINE_HEIGHT_PIXELS * (font_size_pixels / FONT_SIZE_PIXELS)

        # Примерная ширина символа в пикселях (учитываем, что русские буквы могут быть шире)
        char_width = CHAR_WIDTH_PIXELS

        # Количество символов, которые помещаются в одну строку
        chars_per_line = max(1, int(cell_width_pixels / char_width))

        # Если текст помещается в одну строку, возвращаем стандартную высоту
        if len(text) <= chars_per_line:
            return line_height

        # Разбиваем текст на строки
        lines = []
        current_line = ""

        for char in text:
            if len(current_line) >= chars_per_line:
                lines.append(current_line)
                current_line = char
            else:
                current_line += char

        if current_line:
            lines.append(current_line)

        # Высота текста = количество строк * высота строки
        text_height = len(lines) * line_height

        # Добавляем небольшой отступ только для многострочного текста
        if len(lines) > 1:
            text_height += 4

        return text_height

    except Exception as e:  # noqa: BLE001
        logger.error(f"Ошибка при расчёте высоты текста: {e!s}")
        return LINE_HEIGHT_PIXELS


def adjust_cell_height_if_needed(sheet, row, col, text, min_height_pixels=35):
    """
    Увеличивает высоту ячейки, если текст не помещается.
    Возвращает True, если высота была изменена.
    """
    try:
        if not text or not isinstance(text, str):
            return False

        # Получаем текущую высоту строки
        current_height = DEFAULT_ROW_HEIGHT
        if row in sheet.row_dimensions:
            current_height = sheet.row_dimensions[row].height or DEFAULT_ROW_HEIGHT

        # Переводим высоту из точек в пиксели
        current_height_pixels = current_height / PIXELS_TO_POINTS

        # Получаем ширину ячейки
        cell_width_pixels = get_cell_width(sheet, row, col)

        # Рассчитываем необходимую высоту для текста
        required_height_pixels = calculate_text_height(text, cell_width_pixels)

        # Проверяем, нужно ли увеличить высоту
        if required_height_pixels > current_height_pixels:
            new_height_points = min_height_pixels * PIXELS_TO_POINTS

            # Устанавливаем высоту строки
            if row not in sheet.row_dimensions:
                sheet.row_dimensions[row] = RowDimension(sheet, row)
            sheet.row_dimensions[row].height = new_height_points
            return True

        return False

    except Exception as e:  # noqa: BLE001
        logger.error(f"Ошибка при настройке высоты ячейки [{row}, {col}]: {e!s}")
        return False
