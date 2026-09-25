---
doc_type: code_reference
roles: [laborant, engineer, admin]
expose_code_to_user: false
expose_in_chat: false
source: backend/utils/calculation/constants.py
title: Код расчёта — utils/calculation/constants.py
---

# Код расчёта — utils/calculation/constants.py

**ВНУТРЕННЕЕ.** Исходник для сверки логики помощником.

**Запрещено** пользователю: показывать, цитировать, пересказывать построчно, называть функции/модули/пути. Ответ только по-русски: «сначала …, затем …, поэтому на экране …».

Актуальная копия на момент выгрузки в справочник. При расхождении с живой системой приоритет у поведения и карточки метода в системе.

`python
from __future__ import annotations

METHOD_FRACTIONAL_CONDENSATE = "Фракционный состав (конденсат)"
METHOD_FRACTIONAL_OIL = "Фракционный состав (нефть)"
INPUT_FIELD_COLOR = "Цвет"
`
