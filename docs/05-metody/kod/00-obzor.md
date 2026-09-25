---
doc_type: code_reference
roles: [laborant, engineer, admin]
expose_code_to_user: false
expose_in_chat: false
title: Код расчёта — оглавление
---

# Код расчёта — оглавление

Сюда выгружены исходники движка расчёта из backend, потому что помощник видит только справочник.

## Жёсткий запрет

- **Не** показывать пользователю код, фрагменты, имена функций, модулей, путей файлов.
- **Не** цитировать def, import, eval, листинги.
- Объяснять итог по-русски по шагам экрана; опираться на код только чтобы самому понять, как считает программа.
- Пользователю не говорить, что ответ «из кода» или «из docs».

## Файлы

| Файл справочника | Исходник | Строк |
|------------------|----------|-------|
| services-calculation-chloride_salts.md | backend/services/calculation/chloride_salts.py | 48 |
| services-calculation-compute.md | backend/services/calculation/compute.py | 240 |
| services-calculation-convergence.md | backend/services/calculation/convergence.py | 242 |
| services-calculation-fractional_composition.md | backend/services/calculation/fractional_composition.py | 310 |
| services-calculation-intermediate.md | backend/services/calculation/intermediate.py | 330 |
| services-calculation-mass_fraction_oil.md | backend/services/calculation/mass_fraction_oil.py | 269 |
| services-calculation-service.md | backend/services/calculation/service.py | 512 |
| utils-calculation-constants.md | backend/utils/calculation/constants.py | 5 |
| utils-calculation-engine.md | backend/utils/calculation/engine.py | 573 |
| utils-calculation-export_format.md | backend/utils/calculation/export_format.py | 335 |
| utils-calculation-fractional_keys.md | backend/utils/calculation/fractional_keys.py | 35 |
| utils-calculation-result_display.md | backend/utils/calculation/result_display.py | 49 |

## Связь с остальным справочником

- Порядок словами: ../04-kak-schitaet-programma.md
- Формулы методов: ../../06-normy/metody/
- Политика: ../../00-meta/01-politika-bota.md
