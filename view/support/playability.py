"""Проверки, есть ли у игрока доступный ход.

Тупик — это не «кончились действия на день» и не ожидание текущей работы,
а состояние, когда действия ещё разрешены, но ни одно не доступно. Слой
только читает движок и не меняет его состояние, поэтому его можно вызывать
из UI для продуктовых метрик.
"""

from __future__ import annotations


def _as_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def world_dead_end(engine):
    """Игрок в мире не может выбрать ни одного действия."""
    if engine is None or getattr(engine, "finished", False):
        return False
    if not getattr(engine, "attached", True):
        return False
    if _as_int(getattr(engine, "actions_left", 0)) <= 0:
        return False
    node_id = getattr(engine, "player_node_id", None)
    if not node_id:
        return False
    return not engine.available_actions(node_id)


def automata_dead_end(campaign):
    """У игрока есть свободный слот, но нет ни одной доступной работы."""
    if campaign is None or getattr(campaign, "finished", False):
        return False
    side = str(getattr(campaign, "player_side", "") or "")
    if not side:
        return False
    slots = campaign.slot_state(side) or {}
    if _as_int(slots.get("free", 0)) <= 0:
        return False
    return not campaign.available_actions(side)


def strategy_dead_end(engine):
    """При оставшихся действиях дня ни одна сущность не даёт хода."""
    if engine is None or getattr(engine, "finished", False):
        return False
    if _as_int(getattr(engine, "actions_left", 0)) <= 0:
        return False
    for entity in engine.sorted_entities() or ():
        entity_id = (
            entity.get("id")
            if isinstance(entity, dict)
            else getattr(entity, "id", None)
        )
        if entity_id and engine.available_actions(entity_id):
            return False
    return True


__all__ = [
    "automata_dead_end",
    "strategy_dead_end",
    "world_dead_end",
]
