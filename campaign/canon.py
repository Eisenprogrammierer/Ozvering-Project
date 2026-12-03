"""Неизменяемый канон перечислений кампании.

Здесь собраны значения, которые задают форму мира и не должны
расширяться данными на ходу: вид сущности, социальный слой и разделы
личности. Расширяемый контент (конкретные роли, архетипы, действия)
живёт в JSON и проверяется линтером против этих множеств. Если канон
действительно нужно расширить, это осознанная правка кода и тестов,
а не молчаливое добавление строки в конфиг.
"""

from __future__ import annotations

ENTITY_KINDS = (
    "character",
    "organization",
    "item",
    "place",
)

SOCIAL_LAYERS = (
    "street",
    "school",
    "temple",
    "court",
    "market",
    "army",
    "guild",
    "free",
)

IDENTITY_SECTIONS = (
    "genders",
    "origins",
    "vocations",
    "values",
    "flaws",
    "traits",
)

__all__ = [
    "ENTITY_KINDS",
    "IDENTITY_SECTIONS",
    "SOCIAL_LAYERS",
]
