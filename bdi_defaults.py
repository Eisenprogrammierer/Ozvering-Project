"""Запасные значения BDI, если конфиг не задаёт блок целиком.

Числа перенесены из ``bdi.py``, чтобы активный модуль BDI оставался в
бюджете строк. Источник истины — ``configs/characters/bdi.json``; эти
словари нужны только для старых сейвов и неполных конфигов.
"""

from __future__ import annotations

DEFAULT_BANDS = {
    "calm": {
        "threshold_ratio": 0.55,
        "icon": "calm",
        "label": "в норме",
    },
    "strained": {
        "threshold_ratio": 0.85,
        "icon": "strained",
        "label": "напряжено",
    },
    "urgent": {
        "threshold_margin": 0.10,
        "threshold_floor": 0.88,
        "icon": "urgent",
        "label": "остро",
    },
    "critical": {
        "icon": "critical",
        "label": "критично",
    },
}

DEFAULT_NEGLECT_HEALTH = {
    "per_day": {
        "hunger": 0.9,
        "thirst": 1.2,
        "fatigue": 0.35,
        "health": 0.5,
        "fear": 0.15,
        "anxiety": 0.15,
    },
    "critical_multiplier": 2.0,
}


def neglect_health_spec(raw):
    """Слить блок ``neglect_health`` с запасными значениями.

    Частичный конфиг не должен молча отключать урон по остальным
    потребностям, поэтому ``per_day`` дополняется, а не заменяется.
    """

    spec = {
        "per_day": dict(DEFAULT_NEGLECT_HEALTH["per_day"]),
        "critical_multiplier": DEFAULT_NEGLECT_HEALTH[
            "critical_multiplier"
        ],
    }
    raw = raw if isinstance(raw, dict) else {}
    spec.update(
        {key: value for key, value in raw.items() if key != "per_day"}
    )
    per_day = raw.get("per_day")
    if isinstance(per_day, dict):
        spec["per_day"].update(per_day)
    return spec


__all__ = [
    "DEFAULT_BANDS",
    "DEFAULT_NEGLECT_HEALTH",
    "neglect_health_spec",
]
