from __future__ import annotations


def format_protocol_test_objects(test_objects: list[str | None]) -> str | None:
    """Собрать уникальные объекты испытаний проб протокола через запятую."""
    seen: dict[str, None] = {}
    for raw in test_objects:
        if not raw:
            continue
        name = raw.strip()
        if name and name not in seen:
            seen[name] = None
    if not seen:
        return None
    return ", ".join(seen)
