"""Внутридневное время и очередь намерений для свободного режима.

Слой вынесен из ``free_facade``: ``IntentQueue``, слоты узлов,
автономные ходы и ``tick`` (A5) — это отдельная механика поверх
``AutomataCampaign``. Фасад подмешивает миксин и остаётся тонким.

Очередь намерений хранит отложенные действия игрока/NPC (сообщения,
контакты, отложенные действия) и исполняет их в начале соответствующего
дня. Автономные ходы узлов распределяются по детерминированным
внутридневным слотам, чтобы фон не «включался» одной пачкой в
``end_day()``.
"""

from __future__ import annotations

import time
from typing import Mapping

from .clock import SLOTS_PER_DAY
from .planner import (
    SLOTS_MAX,
    SLOT_DAY_EDGE,
    Intent,
    IntentQueue,
    _as_slot,
    condition_holds,
)
from .world_campaign import FREE_SIDE


def _as_mapping(value) -> Mapping:
    return value if isinstance(value, Mapping) else {}


def _text(value, default=""):
    if value is None:
        return str(default)
    text = str(value).strip()
    return text or str(default)


def _number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


class FreeTimeMixin:
    """Очередь намерений и внутридневные слоты для ``FreeWorldFacade``."""

    # ------------------------------------------------------------------
    # Внутридневные слоты
    # ------------------------------------------------------------------

    def _node_slot(self, node_id):
        """Внутридневной слот автономного узла (детерминированный).

        Слот зависит от дня и id узла, поэтому повторный запуск мира
        воспроизводит тот же порядок, а сохранение не требует хранить
        расписание.
        """
        if SLOTS_MAX <= 0:
            return SLOT_DAY_EDGE
        token = "node-slot:%s:%s" % (self.day, node_id)
        return min(
            SLOTS_MAX,
            int(self._roll(token) * (SLOTS_MAX + 1)),
        )

    # ------------------------------------------------------------------
    # Очередь намерений
    # ------------------------------------------------------------------

    def _run_overdue(self):
        """Исполнить просроченные намерения (due_day < self.day).

        Долг уже опоздал — день исполнения не выбирается «виртуально»,
        событие стоит в журнале под текущим днём. Порядок внутри долгов
        сохраняется по слотам (сначала слот 0, потом по приоритету).
        """
        ready = [
            item for item in self.intents.items if item.due_day < self.day
        ]
        if not ready:
            return []
        ready_ids = {id(item) for item in ready}
        self.intents.items = [
            item for item in self.intents.items
            if id(item) not in ready_ids
        ]
        events = []
        for intent in sorted(
            ready, key=lambda item: (_as_slot(item.due_slot), -item.priority)
        ):
            events.extend(self._fire_intent(intent))
        return events

    def _run_intents(self, max_slot=SLOTS_MAX):
        """Исполнить намерения, срок которых наступил в текущий день.

        `max_slot` ограничивает исполнение слотами внутри дня:
        при `max_slot=0` возвращаются только «граничные» намерения (слот 0),
        при `max_slot=SLOTS_MAX` — весь день. Просроченные намерения
        всегда исполняются первыми.
        """
        events = []
        window = _as_slot(max_slot)
        overdue = [
            item for item in self.intents.items if item.due_day < self.day
        ]
        due_today = [
            item
            for item in self.intents.items
            if item.due_day == self.day
            and (
                _as_slot(item.due_slot) <= window
                or window >= SLOTS_MAX
            )
        ]
        if window >= SLOTS_MAX:
            ready = overdue + due_today
        else:
            ready = [
                item
                for item in overdue
                if _as_slot(item.due_slot) <= window
            ]
            ready += due_today
        if not ready:
            return events
        ready_ids = {id(item) for item in ready}
        self.intents.items = [
            item for item in self.intents.items
            if id(item) not in ready_ids
        ]
        for intent in sorted(
            ready,
            key=lambda item: (-item.priority, _as_slot(item.due_slot)),
        ):
            events.extend(self._fire_intent(intent))
        return events

    def _fire_intent(self, intent):
        """Отмена по условию + исполнение одного намерения."""
        if intent.cancel_when:
            character = (
                self.character(intent.actor) if intent.actor else None
            )
            if condition_holds(intent.cancel_when, character):
                self.campaign.log.append(
                    {
                        "day": self.day,
                        "kind": "intent_cancelled",
                        "text": "Намерение отменено: условие не выполнено.",
                    }
                )
                return [
                    {
                        "kind": "intent_cancelled",
                        "day": self.day,
                        "source": intent.source,
                        "target": intent.actor,
                        "text": "намерение снято по условию",
                        "changes": [],
                    }
                ]
        return self._apply_intent(intent)

    def _apply_intent(self, intent):
        """Исполнить одно намерение в зависимости от вида."""
        if intent.kind == "message":
            text = _text(
                intent.payload.get("text"),
                "Событие мира без последствий.",
            )
            self.campaign.log.append(
                {"day": self.day, "kind": "intent", "text": text}
            )
            return [
                {
                    "kind": "intent",
                    "day": self.day,
                    "source": intent.source,
                    "target": "",
                    "text": text,
                    "changes": [],
                }
            ]
        if intent.kind == "contact":
            character = self._character_object(intent.actor)
            if character is None:
                return []
            view = self._character_view(character)
            effects = intent.payload.get("effects") or {}
            changed = self._apply_character_effects(effects, view, character)
            text = _text(
                intent.payload.get("text"),
                "%s сам(а) выходит на связь." % view["name"],
            )
            result = {
                "kind": "contact",
                "day": self.day,
                "source": intent.source,
                "target": intent.actor,
                "text": text,
                "changes": changed,
            }
            self.last_result = result
            return [result]
        if intent.kind == "action":
            action_id = intent.payload.get("action")
            target_id = intent.payload.get("target")
            if not action_id:
                return []
            action = self.actions.get(_text(action_id))
            if action is None:
                return []
            result = self.campaign.perform(
                FREE_SIDE,
                action["id"],
                target=self._target_param(action, target_id, None),
            )
            if not result.get("ok"):
                return result
            view = self._result_view(result, action)
            self.last_result = view
            return [view]
        return []

    # ------------------------------------------------------------------
    # Автономные ходы узлов
    # ------------------------------------------------------------------

    def _run_node_actions(self, max_slot=None):
        """Ходы автономных узлов: не более одного раза за сутки.

        `max_slot` ограничивает выборку слотами внутри дня; `None`
        означает «доиграть остаток дня» и используется `end_day()`.
        Факт хода фиксируется до вызова `_ai_action()`, поэтому узел без
        доступного действия не будет повторно опрошен в тот же день.
        """
        limit = SLOTS_MAX if max_slot is None else _as_slot(max_slot)
        events = []
        for node_id in self.node_order:
            if self.node_action_day.get(node_id) == self.day:
                continue
            if max_slot is not None and self._node_slot(node_id) > limit:
                continue
            self.tick_stats["nodes_considered"] += 1
            self.node_action_day[node_id] = self.day
            entry = self._ai_action(node_id)
            if entry is not None:
                self.tick_stats["nodes_acted"] += 1
                events.append(entry)
        return events

    def _ai_action(self, node_id):
        """Автономный ход узла: выбрать и выполнить лучшее действие.

        Перебирает все действия с ``ai: true``, проверяет варианты
        через ``action_options`` и выполняет доступный с наибольшим
        шансом успеха. Возвращает описание события или ``None``.
        """
        node = self.node(node_id)
        if node is None:
            return None
        best = None
        for action_id in self.actions:
            action = self.actions[action_id]
            if not action.get("ai", True):
                continue
            for option in self.action_options(action_id):
                if not option.get("enabled"):
                    continue
                target_ref = option.get("target_ref") or {}
                if target_ref.get("side") != node_id and (
                    target_ref.get("faction_id") or ""
                ) != node_id:
                    continue
                score = float(option.get("chance", 0.0))
                if best is None or score > best[0]:
                    best = (score, action_id, option)
        if best is None:
            return None
        _score, action_id, option = best
        action = self.actions.get(_text(action_id))
        target_id = option.get("target_id") or ""
        result = self.campaign.perform(
            FREE_SIDE,
            action["id"],
            target=self._target_param(
                action, target_id, option.get("target_ref") or {}
            ),
        )
        if not result.get("ok"):
            return None
        view = self._result_view(result, action)
        self.last_result = view
        return {
            "kind": "node_action",
            "day": self.day,
            "node": node_id,
            "action": action_id,
            "target": target_id,
            "outcome": view.get("outcome"),
            "text": view.get("text", ""),
            "changes": view.get("changes", []),
        }

    # ------------------------------------------------------------------
    # Внутридневной тик (A5)
    # ------------------------------------------------------------------

    def tick(self, max_slot=SLOTS_MAX):
        """Внутридневной тик планировщика (A5) для свободного режима.

        Продвигает кампанию на один внутридневной слот (доля суток),
        исполняет намерения игрока/NPC плюс автономные ходы узлов за этот
        период. Не двигает сутки — полный цикл дня делает
        ``end_day()``. Возвращает список событий за слот, чтобы
        ``WorldScreen`` мог отразить их в сообщении «Внутри дня».

        Статистика ``tick_stats`` дублирует contract ``WorldEngine.tick``
        для наблюдаемости UI: ``ticks``, ``intents``, ``last_cost``,
        ``last_slot``, ``nodes_considered``, ``nodes_skipped``,
        ``nodes_acted``.
        """
        if self.finished:
            return []
        started = time.perf_counter()
        self.tick_stats["ticks"] += 1
        self.tick_stats["last_slot"] = _as_slot(max_slot)

        # 1. Просроченные намерения (долг) — исполняются первыми.
        events = self._run_overdue()

        # 2. Намерения, срок которых наступил в текущий день.
        events.extend(self._run_intents(max_slot=max_slot))

        # 3. Автономные ходы узлов за этот слот.
        events.extend(self._run_node_actions(max_slot=max_slot))

        # 4. Такт кампании (организации, ИИ фракций, события, процессы).
        slot_seconds = self.seconds_per_day / max(SLOTS_PER_DAY, 1)
        before = len(self.campaign.events)
        self.campaign.advance_simulation(slot_seconds, tick=True)
        events.extend(list(self.campaign.events[before:]))

        self.tick_stats["intents"] += len(events)
        self.tick_stats["last_cost"] = time.perf_counter() - started
        return events


__all__ = ["FreeTimeMixin"]
