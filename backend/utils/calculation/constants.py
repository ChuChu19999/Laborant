from __future__ import annotations

METHOD_FRACTIONAL_CONDENSATE = "Фракционный состав (конденсат)"
METHOD_FRACTIONAL_OIL = "Фракционный состав (нефть)"
METHOD_FRACTIONAL_DGKL = "Фракционный состав (ДГКЛ)"
METHOD_FRACTIONAL_GASOLINE = "Фракционный состав (бензин)"
METHOD_FRACTIONAL_DIESEL = "Фракционный состав (ДТ)"
METHOD_FRACTIONAL_KGS = "Фракционный состав (КГС)"
INPUT_FIELD_COLOR = "Цвет"


def is_fractional_composition_method(method_name: str | None) -> bool:
    """Проверить, что методика — фракционный состав."""
    if not method_name:
        return False
    return "фракционный состав" in method_name.lower()
