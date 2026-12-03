"""Качественные описания игровых метрик для интерфейса.

Точные значения остаются в снимках, журнале кампании и debug-логах.
Игрок видит словесный уровень: это не скрывает механику, но убирает
ощущение лабораторной шкалы из политического и личного контекста.

Общие шкалы и пороги живут в :mod:`campaign.qualitative`, чтобы
интерфейс и диалоговый синтез говорили одинаково.
"""

from __future__ import annotations

import bdi

from campaign.qualitative import (
    amount_phrase,
    chance_phrase,
    cost_phrase,
    delta_phrase,
    effect_phrase,
    efficiency_phrase,
    level_word,
    metric_lines,
    metric_phrase,
    metric_word,
    progress_phrase,
    relation_phrase,
    relation_word,
    share_phrase,
)

__all__ = [
    "amount_phrase",
    "chance_phrase",
    "cost_phrase",
    "delta_phrase",
    "effect_phrase",
    "efficiency_phrase",
    "level_word",
    "metric_lines",
    "metric_phrase",
    "metric_word",
    "need_alerts",
    "need_band",
    "need_icon_name",
    "need_label",
    "need_phrase",
    "progress_phrase",
    "relation_phrase",
    "relation_word",
    "share_phrase",
]

_BDI_CONFIG = bdi.load_bdi()


def need_band(key, value):
    """Качественная полоса потребности для интерфейса.

    Источник границ — ``configs/characters/bdi.json::bands``. Числа
    остаются в отчётах и снимках; экран показывает только полосу.
    """

    return _BDI_CONFIG.band_for(str(key), float(value))


def need_icon_name(key, value):
    """Имя процедурной иконки: ``needs/<key>/<band>``."""

    return "needs/%s/%s" % (str(key), need_band(key, value)["key"])


def need_label(key):
    """Короткое имя потребности из ``bdi.json``."""

    definition = _BDI_CONFIG.need(str(key))
    return definition.label if definition is not None else str(key)


def need_phrase(key, value):
    """``голод: остро`` вместо ``голод: высокий``."""

    return "%s: %s" % (need_label(key), need_band(key, value)["label"])


_BAND_RANK = {"critical": 3, "urgent": 2, "strained": 1, "calm": 0}


def need_alerts(values, limit=None):
    """Только потребности, вышедшие из спокойной полосы.

    Главный экран не должен повторять весь список: он показывает
    иконки тех нужд, которые уже требуют внимания. Полный список
    живёт во вкладке потребностей.
    """

    items = []
    for key, value in (values or {}).items():
        band = need_band(key, value)
        if band["key"] == "calm":
            continue
        items.append(
            {
                "key": str(key),
                "value": round(float(value), 6),
                "band": band["key"],
                "label": need_label(key),
                "phrase": need_phrase(key, value),
                "icon": need_icon_name(key, value),
            }
        )
    items.sort(
        key=lambda item: (
            -_BAND_RANK.get(item["band"], 0),
            -item["value"],
            item["key"],
        )
    )
    if limit is not None:
        return items[: max(0, int(limit))]
    return items
