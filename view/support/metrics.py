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
    "need_band",
    "need_icon_name",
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


def need_phrase(key, value):
    """``голод: остро`` вместо ``голод: высокий``."""

    label = _BDI_CONFIG.need(str(key))
    text = label.label if label is not None else str(key)
    return "%s: %s" % (text, need_band(key, value)["label"])
