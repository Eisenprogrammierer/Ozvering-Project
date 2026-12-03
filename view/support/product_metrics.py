"""Локальные продуктовые метрики (opt-in).

Метрики нужны для релизных решений, а не для скрытой аналитики: по
умолчанию они выключены. Включаются ``OZVERING_METRICS=1`` и пишутся в
``<data-dir>/metrics.jsonl``. Никакой сети и идентификаторов игрока.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import time

from .paths import data_root, ensure_dir


ENV_ENABLED = "OZVERING_METRICS"
_STARTED_AT = time.monotonic()
_FIRST_DECISION = set()
_DEAD_END_ACTIVE = set()


def enabled():
    raw = os.environ.get(ENV_ENABLED)
    if raw is None:
        return False
    return str(raw).strip().lower() not in (
        "",
        "0",
        "false",
        "no",
        "off",
    )


def metrics_path():
    return data_root() / "metrics.jsonl"


def record(event, **fields):
    """Записать одно событие; вернуть путь или ``None``."""
    if not enabled():
        return None
    name = str(event or "").strip()
    if not name:
        return None
    path = metrics_path()
    try:
        ensure_dir(path.parent)
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": name,
        }
        payload.update(
            {
                str(key): value
                for key, value in fields.items()
                if isinstance(value, (str, int, float, bool, type(None)))
            }
        )
        with path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(payload, ensure_ascii=False, sort_keys=True)
            )
            handle.write("\n")
    except OSError:
        return None
    return path


def session_started(mode="view"):
    return record("session_started", mode=str(mode))


def save_loaded(ok, slot=""):
    return record("save_loaded", ok=bool(ok), slot=str(slot))


def campaign_finished(outcome):
    return record("campaign_finished", outcome=str(outcome))


def first_decision(mode="view"):
    """Отметить первое осмысленное решение игрока один раз за запуск."""
    mode = str(mode)
    if mode in _FIRST_DECISION:
        return None
    _FIRST_DECISION.add(mode)
    return record(
        "first_decision",
        mode=mode,
        elapsed_ms=int((time.monotonic() - _STARTED_AT) * 1000),
    )


def dead_end(mode, active):
    """Учесть эпизод тупика: вход пишется один раз до выхода из него.

    Функцию можно вызывать каждый кадр: пока ``active`` остаётся истинным,
    повторной записи нет. Выход из тупика сбрасывает флаг, поэтому
    следующий эпизод считается отдельно.
    """
    mode = str(mode or "")
    if not mode:
        return None
    if not active:
        _DEAD_END_ACTIVE.discard(mode)
        return None
    if mode in _DEAD_END_ACTIVE:
        return None
    _DEAD_END_ACTIVE.add(mode)
    return record("dead_end", mode=mode)


__all__ = [
    "ENV_ENABLED",
    "campaign_finished",
    "dead_end",
    "enabled",
    "first_decision",
    "metrics_path",
    "record",
    "save_loaded",
    "session_started",
]
