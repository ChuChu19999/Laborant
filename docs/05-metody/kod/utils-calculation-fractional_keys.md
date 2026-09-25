---
doc_type: code_reference
roles: [laborant, engineer, admin]
expose_code_to_user: false
expose_in_chat: false
source: backend/utils/calculation/fractional_keys.py
title: Код расчёта — utils/calculation/fractional_keys.py
---

# Код расчёта — utils/calculation/fractional_keys.py

**ВНУТРЕННЕЕ.** Исходник для сверки логики помощником.

**Запрещено** пользователю: показывать, цитировать, пересказывать построчно, называть функции/модули/пути. Ответ только по-русски: «сначала …, затем …, поэтому на экране …».

Актуальная копия на момент выгрузки в справочник. При расхождении с живой системой приоритет у поведения и карточки метода в системе.

`python
from __future__ import annotations
from typing import Any

VOLUME_DISTILLATE_FIELD = "Объёмная доля отгона"
VOLUME_RESIDUE_FIELD = "Объёмная доля остатка"
VOLUME_LOSSES_FIELD = "Объёмная доля потерь"

_FRACTIONAL_CARD_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    VOLUME_DISTILLATE_FIELD: (VOLUME_DISTILLATE_FIELD, "Объемная доля отгона"),
    VOLUME_RESIDUE_FIELD: (VOLUME_RESIDUE_FIELD, "Объемная доля остатка"),
}


def normalize_fractional_key(key: str) -> str:
    """Привести название показателя фракционного состава к каноническому виду."""
    normalized = key.replace("н,к.", "н.к.")
    return normalized.replace("Объемная", "Объёмная")


def get_fractional_card_value(card: dict[str, Any], field_name: str, default: str = "0") -> Any:
    """Вернуть значение поля карточки фракционного состава с учётом legacy-ключей."""
    aliases = _FRACTIONAL_CARD_FIELD_ALIASES.get(field_name, (field_name,))
    for alias in aliases:
        if alias in card:
            return card[alias]
    return default


__all__ = [
    "VOLUME_DISTILLATE_FIELD",
    "VOLUME_LOSSES_FIELD",
    "VOLUME_RESIDUE_FIELD",
    "get_fractional_card_value",
    "normalize_fractional_key",
]
`
