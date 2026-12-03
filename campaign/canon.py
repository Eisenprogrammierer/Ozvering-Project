"""Неизменяемый канон перечислений кампании.

Здесь собраны значения, которые задают форму мира и не должны
расширяться данными на ходу: вид сущности, социальный слой, разделы
личности, навыки, их доменные связки и круги общения. Расширяемый
контент (конкретные роли, архетипы, действия, подписи) живёт в JSON и
проверяется против этих множеств. Если канон действительно нужно
расширить, это осознанная правка кода и тестов, а не молчаливое
добавление строки в конфиг.

Потребности не входят в канон: их состав, подписи и блага задаёт
конфигурация BDI (`organizations/needs.py`), то есть это данные.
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

CHARACTER_CIRCLES = {
    "close": "ближний круг",
    "companion": "попутчики",
    "acquaintance": "знакомства",
}

SKILL_ORDER = (
    "administration",
    "diplomacy",
    "command",
    "faith",
    "trade",
    "scholarship",
    "care",
    "intrigue",
    "media",
)

DOMAIN_SKILLS = {
    "order": ("administration", "command"),
    "meaning": ("faith", "diplomacy"),
    "provision": ("trade", "administration"),
    "status": ("diplomacy", "intrigue"),
    "knowledge": ("scholarship", "media"),
    "care": ("care", "diplomacy"),
    "exchange": ("trade", "intrigue"),
}

__all__ = [
    "CHARACTER_CIRCLES",
    "DOMAIN_SKILLS",
    "ENTITY_KINDS",
    "IDENTITY_SECTIONS",
    "SKILL_ORDER",
    "SOCIAL_LAYERS",
]
