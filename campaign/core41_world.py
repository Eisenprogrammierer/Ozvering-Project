"""Мир кампании на основе ``core41`` (автоматы 4-2-1).

Класс ``Core41WorldEngine`` заменяет ``WorldEngine`` в основном
свободном режиме; ``WorldEngine`` остаётся совместимым слоем для
``CampaignEnv``, parity-тестов и быстрой кампании из меню.
Все сущности мира (узлы, должности, персонажи, фракции) — это
``core41.Automaton``, действия — ``core41.Work``, разрешение —
``core41.resolve_work``, отношения — ``Automaton.relations``.

4-2-1 модель:

* **4** — входы (`inputs`), выходы (`outputs`), обработчики (`handlers`),
  состояния (`state`) каждого автомата;
* **2** — сила (`F`) и энергия (`E`) — две формы одной вселенной работы;
* **1** — одна универсальная модель работы ``Work`` → ``success_probability``
  → ``resolve_work`` → ``WorkReport``.

Контент мира загружается из ``agora_world.json`` без изменений: узлы,
должности, персонажи, действия, отношения — всё остаётся в JSON, а
движок только оборачивает их в автоматы ядра.
"""

from __future__ import annotations

import copy
import math
import random
from typing import Mapping

from core41 import (
    Automaton,
    HEALTH_MAX,
    SICKNESS_MAX,
    WOUND_MAX,
    success_probability,
)
from core41.model import conversion_report
from core41.types import Work
from core41.payload import apply_payload, normalize_payload

from . import logbook as _logbook
from .effects import _number
from .planner import _as_slot
from .world_support import (
    _as_float,
    _as_int,
    _clamp,
    _text,
    office_profile_status,
    _profile_skill,
)
from .qualitative import cost_phrase, effect_phrase

SCHEMA = 1

DEFAULT_STAT_LABELS = {
    "power": "сила",
    "wealth": "казна",
    "legitimacy": "легитимность",
    "cohesion": "сплочённость",
    "reach": "охват",
    "capacity": "дееспособность",
    "influence": "влияние",
    "favor": "связи",
    "evidence": "доказательства",
    "standing": "репутация",
}

PERSONAL_RESOURCES = ("influence", "favor", "evidence")

# Минимальный набор осей отношений для автоматов ядра.
CORE_RELATION_AXES = ("affinity", "trust", "fear", "respect")

# Домен мира → канал работы ядра.
DOMAIN_TO_FORM = {
    "order": "force",
    "meaning": "info",
    "provision": "force",
    "status": "info",
    "knowledge": "info",
    "care": "care",
    "exchange": "exchange",
}


def _as_mapping(value) -> Mapping:
    return value if isinstance(value, Mapping) else {}


def _node_form(node_id: str, nodes_by_id: dict) -> str:
    node = nodes_by_id.get(node_id, {})
    domain = _text(node.get("domain"))
    return DOMAIN_TO_FORM.get(domain, "force")


def _default_automaton(
    aid: str,
    force: float = 100.0,
    energy: float = 100.0,
    health: float = HEALTH_MAX,
    skills: dict | None = None,
    handlers: dict | None = None,
    relations: dict | None = None,
    state: dict | None = None,
) -> Automaton:
    return Automaton(
        id=aid,
        force=max(0.0, float(force)),
        energy=max(0.0, float(energy)),
        max_force=max(1.0, float(force)),
        max_energy=max(1.0, float(energy)),
        health=max(0.0, min(HEALTH_MAX, float(health))),
        max_health=HEALTH_MAX,
        sickness=0.0,
        wound=0.0,
        inputs=("force", "info"),
        outputs=("force",),
        skills=dict(skills or {"force": 0.6, "info": 0.4}),
        authority=0.0,
        state=dict(state or {"pressure": 0.0}),
        handlers=dict(handlers or {}),
        relations=dict(relations or {}),
    )


class Core41WorldEngine:
    """Движок мира на основе ``core41`` автоматов.

    Все сущности мира — ``core41.Automaton``:
    * узлы мира — автоматы с силой, энергией, здоровьем;
    * должности — автомати-посты с autoridad и навыками;
    * персонажи — автомати с отношениями к герою;
    * фракции — автомати-организации.

    Действия — ``core41.Work``, разрешаются через
    ``core41.resolve_work``. Отношения хранятся в
    ``Automaton.relations`` как ``{цель: {ось: значение}}``.
    """

    def __init__(
        self,
        config,
        *,
        profile=None,
        node_id=None,
        office_id=None,
        seed=None,
        snapshot=None,
    ):
        self.config = dict(config or {})
        self.profile = dict(profile or {})
        self._seed = int(
            seed if seed is not None else _number(self.config.get("seed"), 7)
        )
        self.rng = random.Random(self._seed)

        self._build_entities()
        self._attach(node_id, office_id)

        self.day = 1
        speeds = [_number(v, 1.0) for v in self.config.get(
            "time_speeds") or (1, 2, 4, 8)]
        self._seconds_per_day = _number(
            self.config.get("seconds_per_day"), 86400.0
        )
        self._max_offline_days = _as_int(
            self.config.get("max_offline_days"), 7
        )
        speeds = [_number(v, 1.0) for v in self.config.get(
            "time_speeds") or (1, 2, 4, 8)]
        self._time_speeds = tuple(speeds)
        self._actions_per_day = max(1, _as_int(
            self.config.get("actions_per_day"), 3))
        self._actions_used = 0
        self._infinite = bool(self.config.get("infinite", True))
        self._realtime = bool(self.config.get("realtime", True))
        self._sandbox = bool(self.config.get("sandbox", True))
        self._offline_progress = bool(self.config.get(
            "offline_progress", True))

        self._finished = False
        self._outcome = None
        self._ending = None
        self._dismissed = False
        self._horizon_passed = False
        self._last_result = None

        self._tick_stats = {
            "ticks": 0,
            "intents": 0,
            "last_cost": 0.0,
            "last_slot": 0,
            "nodes_considered": 0,
            "nodes_skipped": 0,
            "nodes_acted": 0,
        }

        self._log = []

        if snapshot:
            self.load_snapshot(snapshot)

    # ------------------------------------------------------------------
    # Построение сущностей из конфига
    # ------------------------------------------------------------------

    def _build_entities(self):
        """Построить автоматы из конфига мира."""

        world_nodes = [
            dict(item)
            for item in (self.config.get("nodes") or ())
            if isinstance(item, Mapping) and _text(item.get("id"))
        ]
        self._nodes = {_text(item.get("id")): item for item in world_nodes}
        self._node_order = [_text(item.get("id")) for item in world_nodes]

        world_offices = [
            dict(item)
            for item in (self.config.get("offices") or ())
            if isinstance(item, Mapping) and _text(item.get("id"))
        ]
        self._offices = {_text(item.get("id")): item for item in world_offices}

        self._polities = {
            _text(item.get("id")): dict(item)
            for item in (self.config.get("polities") or ())
            if isinstance(item, Mapping) and _text(item.get("id"))
        }

        self._domains = {
            _text(item.get("id")): dict(item)
            for item in (self.config.get("domains") or ())
            if isinstance(item, Mapping) and _text(item.get("id"))
        }

        world_actions = [
            dict(item)
            for item in (self.config.get("actions") or ())
            if isinstance(item, Mapping) and _text(item.get("id"))
        ]
        self._actions = {_text(item.get("id")): item for item in world_actions}

        self._characters = {}
        self._character_objects = {}
        for item in (self.config.get("characters") or ()):
            if not isinstance(item, Mapping):
                continue
            cid = _text(item.get("id"))
            if not cid:
                continue
            self._characters[cid] = dict(item)

        # Добавить персонажей из публика сцен (если есть)
        for scene in (self.config.get("scenes") or ()):
            if not isinstance(scene, Mapping):
                continue
            for person in scene.get("public") or ():
                if not isinstance(person, Mapping):
                    continue
                cid = _text(person.get("id"))
                if cid and cid not in self._characters:
                    self._characters[cid] = dict(person)
                    self._characters[cid]["scene_id"] = _text(
                        scene.get("node_id")
                    )
                    self._characters[cid]["circle"] = _text(
                        person.get("circle"), "acquaintance"
                    )

        # Построить автоматы для всех сущностей
        self._automata = {}
        # Игрок — тоже автомат
        self._automata["player"] = _default_automaton(
            aid="player",
            force=100.0,
            energy=100.0,
            health=HEALTH_MAX,
        )
        for nid, node in self._nodes.items():
            self._automata[nid] = _default_automaton(
                aid=nid,
                force=_number(node.get("force"), 100.0),
                energy=_number(node.get("energy"), 100.0),
                health=_number(node.get("health"), HEALTH_MAX),
            )

        for oid, office in self._offices.items():
            self._automata["office:" + oid] = _default_automaton(
                aid="office:" + oid,
                force=_number(office.get("authority"), 50.0),
                energy=100.0,
                skills={
                    "force": _number(office.get("skill_level"), 0.6),
                    "info": _number(office.get("skill_level"), 0.4),
                },
            )

        for cid, char in self._characters.items():
            self._automata["char:" + cid] = _default_automaton(
                aid="char:" + cid,
                force=_number(char.get("force"), 100.0),
                energy=100.0,
                health=_number(char.get("health"), HEALTH_MAX),
                relations={},
            )
            # Засеить отношения персонажа → героя из конфига
            char_auto = self._automata["char:" + cid]
            for axis in CORE_RELATION_AXES:
                val = _number(char.get(axis), 0.0)
                if val != 0.0:
                    char_auto.relations["player"] = char_auto.relations.get(
                        "player", {}
                    )
                    char_auto.relations["player"][axis] = val

        # Игрок → нейтрально-позитивные отношения ко всем узлам и постам
        player_auto = self._automata["player"]
        for nid in self._nodes:
            player_auto.relations[nid] = {"affinity": 0.25}
        for oid in self._offices:
            player_auto.relations["office:" + oid] = {"affinity": 0.25}

    def _attach(self, node_id, office_id):
        """Прикрепить героя к узлу и должности."""
        self._player_node_id = _text(
            node_id or (self._node_order[0] if self._node_order else "")
        )
        self._player_office_id = _text(office_id or "")

        # Создать или получить автомат игрока
        pid = "player"
        if pid not in self._automata:
            self._automata[pid] = _default_automaton(
                aid=pid,
                force=100.0,
                energy=100.0,
                health=HEALTH_MAX,
            )
        self._player_automaton = self._automata[pid]

        # Инициализировать личные ресурсы игрока
        self._player_resources = {
            "influence": 0.3,
            "favor": 0.3,
            "evidence": 0.3,
        }
        self._player_items = []
        self._career_history = []

    # ------------------------------------------------------------------
    # Основные свойства
    # ------------------------------------------------------------------

    @property
    def attached(self):
        return bool(self._player_office_id)

    @property
    def player_node_id(self):
        return self._player_node_id

    @property
    def player_office_id(self):
        return self._player_office_id

    @property
    def day(self):
        return self._day

    @day.setter
    def day(self, value):
        self._day = int(value)

    @property
    def days(self):
        return max(1, _as_int(self.config.get("days"), 30))

    @property
    def infinite(self):
        return self._infinite

    @property
    def realtime(self):
        return self._realtime

    @property
    def sandbox(self):
        return self._sandbox

    @property
    def offline_progress(self):
        return self._offline_progress

    @property
    def seconds_per_day(self):
        return self._seconds_per_day

    @property
    def max_offline_days(self):
        return self._max_offline_days

    @property
    def time_speeds(self):
        return self._time_speeds

    @property
    def actions_per_day(self):
        return self._actions_per_day

    @property
    def actions_left(self):
        return max(0, self._actions_per_day - self._actions_used)

    @property
    def finished(self):
        return self._finished

    @property
    def outcome(self):
        return self._outcome

    @outcome.setter
    def outcome(self, value):
        self._outcome = value

    @property
    def ending(self):
        return self._ending

    @ending.setter
    def ending(self, value):
        self._ending = value

    @property
    def dismissed(self):
        return self._dismissed

    @dismissed.setter
    def dismissed(self, value):
        self._dismissed = bool(value)

    @property
    def horizon_passed(self):
        return self._horizon_passed

    @horizon_passed.setter
    def horizon_passed(self, value):
        self._horizon_passed = bool(value)

    @property
    def config(self):
        return self._config

    @config.setter
    def config(self, value):
        self._config = dict(value or {})

    @property
    def profile(self):
        return self._profile

    @profile.setter
    def profile(self, value):
        self._profile = dict(value or {})

    @property
    def seed(self):
        return self._seed

    @property
    def last_result(self):
        return self._last_result

    # ------------------------------------------------------------------
    # Узлы и должности
    # ------------------------------------------------------------------

    @property
    def node_order(self):
        return list(self._node_order)

    @property
    def nodes(self):
        return list(self._nodes.values())

    def node(self, node_id):
        node_id = _text(node_id)
        return self._nodes.get(node_id)

    def sorted_nodes(self):
        return sorted(
            self.nodes,
            key=lambda n: (n.get("domain", ""), n.get("id", "")),
        )

    def node_label(self, node_id):
        node = self.node(node_id)
        return _text(node.get("name"), "—") if node else "—"

    def domain_label(self, domain_id):
        domain = self._domains.get(domain_id, {})
        return _text(domain.get("label"), domain_id)

    def node_level_label(self, node):
        if not node:
            return "—"
        domain = _text(node.get("domain"))
        level = _text(node.get("level"))
        d_label = self.domain_label(domain)
        return f"{d_label} · {level}" if d_label else level

    def node_path(self, node_id):
        """Путь от корня к узлу через parent-ссылки."""
        path = []
        current_id = _text(node_id)
        seen = set()
        while current_id and current_id not in seen:
            seen.add(current_id)
            node = self.node(current_id)
            if node is None:
                break
            path.append(node)
            current_id = _text(node.get("parent"))
        path.reverse()
        return path

    def node_depth(self, node_id):
        return max(0, len(self.node_path(node_id)) - 1)

    def office_options(self, node_id):
        """Доступные должности узла."""
        node = self.node(node_id)
        if not node:
            return []
        domain = _text(node.get("domain"))
        level = _text(node.get("level"))
        skill_labels = {
            _text(item.get("id")): _text(item.get("label"), item.get("id"))
            for item in self.config.get("skills") or ()
        }
        result = []
        for office in self.config.get("offices") or ():
            if not isinstance(office, Mapping):
                continue
            if _text(office.get("domain")) != domain:
                continue
            levels = office.get("levels") or []
            if level not in levels and "*" not in levels:
                continue
            office_id = _text(office.get("id"))
            if not office_id:
                continue
            enabled, reason = office_profile_status(
                self.profile, office, skill_labels
            )
            result.append(
                {
                    "office": dict(office),
                    "id": office_id,
                    "label": _text(office.get("label"), office_id),
                    "enabled": enabled,
                    "reason": reason,
                    "authority": _number(office.get("authority"), 0),
                    "rank": _as_int(office.get("rank"), 99),
                    "competition": 0,
                }
            )
        result.sort(key=lambda item: (item["rank"], item["id"]))
        return result

    def player_office(self):
        post = self._player_office_id
        node = self.node(self._player_node_id) or {}
        if not post:
            return {
                "id": "",
                "title": "—",
                "node_id": _text(node.get("id")),
                "node_name": self.node_label(self._player_node_id),
                "domain_label": self.domain_label(_text(node.get("domain"))),
                "level_label": "",
            }
        office = self._offices.get(post, {})
        return {
            "id": post,
            "title": _text(office.get("label"), post),
            "node_id": _text(office.get("node_id"), self._player_node_id),
            "node_name": self.node_label(
                _text(office.get("node_id"), self._player_node_id)
            ),
            "domain_label": self.domain_label(
                _text(office.get("domain"), node.get("domain"))
            ),
            "level_label": _text(
                office.get("level_label"),
                _text(office.get("level"), ""),
            ),
            "rank": _as_int(office.get("rank"), 99),
        }

    def attach(self, node_id, office_id):
        """Прикрепить героя к узлу и должности."""
        self._attach(node_id, office_id)
        return {"ok": True, "node_id": node_id, "office_id": office_id}

    # ------------------------------------------------------------------
    # Посты и вакансии
    # ------------------------------------------------------------------

    def vacancies(self):
        return self.campaign_vacancy_board()

    def campaign_vacancy_board(self):
        board = []
        for node in self.nodes:
            for option in self.office_options(node["id"]):
                board.append(
                    {
                        "node_id": node["id"],
                        "node_name": node.get("name", ""),
                        "office_id": option["id"],
                        "label": option["label"],
                        "rank": option["rank"],
                        "enabled": option["enabled"],
                        "reason": option["reason"],
                        "competition": option["competition"],
                    }
                )
        return board

    # ------------------------------------------------------------------
    # Организации и политии
    # ------------------------------------------------------------------

    @property
    def polities(self):
        return dict(self._polities)

    @property
    def norms(self):
        return {
            _text(item.get("id")): dict(item)
            for item in self.config.get("norms") or ()
            if isinstance(item, Mapping) and _text(item.get("id"))
        }

    @property
    def norm_entries(self):
        return [dict(item) for item in self.config.get("norms") or ()]

    def organization_groups(self):
        """Группировка узлов по отношениям к герою."""
        allied, hostile, neutral = [], [], []
        for node in self.nodes:
            nid = node["id"]
            affinity = self.relation("player", nid)
            if affinity >= 0.22:
                allied.append(node)
            elif affinity <= -0.15:
                hostile.append(node)
            else:
                neutral.append(node)
        return {"allied": allied, "hostile": hostile, "neutral": neutral}

    def organization_category(self, node_id):
        rel = self.relation("player", node_id)
        affinity = rel.get("affinity", 0.0)
        if affinity >= 0.22:
            return "allied"
        if affinity <= -0.15:
            return "hostile"
        return "neutral"

    # ------------------------------------------------------------------
    # Ресурсы и состояние игрока
    # ------------------------------------------------------------------

    @property
    def player_resources(self):
        result = {key: 0.0 for key in PERSONAL_RESOURCES}
        result.update({k: round(float(v), 6)
                       for k, v in self._player_resources.items()})
        player_auto = self._automata.get("player")
        if player_auto is not None:
            result["standing"] = round(_clamp(player_auto.force / 100.0), 6)
        else:
            result["standing"] = 0.0
        return result

    def player_condition(self):
        player_auto = self._automata.get("player")
        if player_auto is None:
            return {
                "health": 0.0,
                "max_health": HEALTH_MAX,
                "sickness": 0.0,
                "wound": 0.0,
                "alive": False,
            }
        return {
            "health": float(player_auto.health),
            "max_health": float(HEALTH_MAX),
            "sickness": float(player_auto.sickness),
            "wound": float(player_auto.wound),
            "alive": not player_auto.is_dead,
        }

    # ------------------------------------------------------------------
    # Предметы
    # ------------------------------------------------------------------

    @property
    def item_catalog(self):
        return {
            _text(item.get("id")): dict(item)
            for item in (self.config.get("items") or ())
            if isinstance(item, Mapping) and _text(item.get("id"))
        }

    def item_label(self, item_id):
        item = self.item_catalog.get(item_id, {})
        return _text(item.get("label"), item_id)

    @property
    def player_items(self):
        return list(self._player_items)

    def grant_item(self, item_id):
        if item_id not in self._player_items:
            self._player_items.append(item_id)
        return {"ok": True, "item_id": item_id}

    def consume_item(self, item_id):
        if item_id in self._player_items:
            self._player_items.remove(item_id)
            return {"ok": True}
        return {"ok": False, "reason": "нет предмета"}

    # ------------------------------------------------------------------
    # Действия мира
    # ------------------------------------------------------------------

    @property
    def actions(self):
        return dict(self._actions)

    def action_options(self, node_id):
        """Доступные действия для узла."""
        node = self.node(node_id)
        if not node:
            return []
        result = []
        for action in self._actions.values():
            result.append(
                {
                    "id": _text(action.get("id")),
                    "label": _text(action.get("label"), action.get("id")),
                    "description": _text(action.get("description")),
                    "enabled": True,
                    "reason": "",
                    "action": dict(action),
                    "target_ref": {},
                }
            )
        return result

    def available_actions(self, target_id=None, target_ref=None):
        """Список идентификаторов доступных действий для узла."""
        opts = self.action_options(target_id or "")
        return [opt["id"] for opt in opts]

    def preview(self, action_id, target_id=None, target_ref=None):
        """Качественный прогноз действия без его выполнения."""
        action = self._actions.get(_text(action_id))
        if action is None:
            return None
        success_chance = _number(action.get("success_chance"), 0.5)
        return {
            "action_id": action_id,
            "action_label": _text(action.get("label"), action_id),
            "chance": success_chance,
            "success_text": _text(
                action.get("success", {}).get("text"), ""
            ),
            "failure_text": _text(
                action.get("failure", {}).get("text"), ""
            ),
            "cost_text": self._cost_text(action),
            "outcome": "success" if success_chance >= 0.5 else "failure",
        }

    def execute(self, action_id, target_id=None, target_ref=None):
        """Выполнить действие мира и вернуть результат."""
        if self._finished:
            return {"ok": False, "reason": "кампания завершена"}
        if self._actions_used >= self._actions_per_day:
            return {"ok": False, "reason": "действия на сегодня исчерпаны"}

        action = self._actions.get(_text(action_id))
        if action is None:
            return {"ok": False, "reason": "неизвестное действие"}

        # Проверить требования
        requires = action.get("requires", {})
        skills_req = requires.get("skills", {})
        for skill, minimum in skills_req.items():
            if _profile_skill(self.profile, skill) + 1e-9 < _as_float(minimum):
                req_pct = int(100 * _as_float(minimum))
                return {
                    "ok": False,
                    "reason": f"нужен навык «{skill}» ≥ {req_pct}%",
                }

        # Списать стоимость
        cost = action.get("cost", {})
        player_cost = cost.get("player", {})
        for key, value in player_cost.items():
            current = self._player_resources.get(key, 0.0)
            self._player_resources[key] = max(0.0, current - _as_float(value))

        # Разрешить работу через core41
        target_node = target_id or self._player_node_id
        target_auto = self._automata.get(target_node)
        player_auto = self._player_automaton

        if target_auto is not None and player_auto is not None:
            work = Work(
                amount=1.0,
                form=_node_form(target_node, self._nodes),
            )
            result = self._resolve_work(player_auto, target_auto, work)
        else:
            result = {"ok": True, "success": True, "text": "выполнено"}

        success = bool(result.get("success", False))
        branch = action.get("success" if success else "failure", {})
        effects = branch.get("effects", {})

        # Применить эффекты к отношениям
        relation_effects = effects.get("relation", 0.0)
        if relation_effects and target_node:
            char_auto = self._automata.get("char:" + target_node)
            if char_auto is None:
                char_auto = self._automata.get(target_node)
            if char_auto is not None:
                rel = char_auto.relations.setdefault("player", {})
                rel["affinity"] = _clamp(
                    rel.get("affinity", 0.0) + _as_float(relation_effects)
                )

        # Применить эффекты к ресурсам игрока
        player_effects = effects.get("player", {})
        for key, value in player_effects.items():
            if key in PERSONAL_RESOURCES:
                self._player_resources[key] = _clamp(
                    self._player_resources.get(key, 0.0) + _as_float(value)
                )

        self._actions_used += 1
        view = {
            "ok": True,
            "action": action_id,
            "action_label": _text(action.get("label"), action_id),
            "target": target_id or "",
            "target_label": self.node_label(target_id) if target_id else "",
            "outcome": "success" if success else "failure",
            "chance": _number(action.get("success_chance"), 0.5),
            "text": _text(branch.get("text"), action.get("description", "")),
            "changes": [],
            "day": self.day,
        }
        self._last_result = view
        self._log.append(
            {
                "day": self.day,
                "kind": "action",
                "action": action_id,
                "outcome": view["outcome"],
                "text": view["text"],
            }
        )
        return view

    def _cost_text(self, action):
        cost = action.get("cost", {})
        parts = []
        for key, value in (cost.get("player") or {}).items():
            parts.append(f"{self.stat_label(key)}: {_number(value)}")
        if cost.get("node"):
            parts.append("ресурсы структуры")
        return ", ".join(parts) or "без прямой платы"

    def _resolve_work(self, attacker, defender, work):
        """Разрешить работу через core41.resolve_work."""
        from core41.arena import resolve_work as _core41_resolve_work
        try:
            result = _core41_resolve_work(
                attacker, defender, work, self.rng
            )
            return {
                "ok": True,
                "success": bool(result.get("success", False)),
                "text": "",
                "changes": [],
            }
        except Exception:
            return {
                "ok": True, "success": True,
                "text": "выполнено", "changes": []}

    # ------------------------------------------------------------------
    # Персонажи и отношения
    # ------------------------------------------------------------------

    @property
    def characters(self):
        return dict(self._characters)

    def characters_by_circle(self, circle_id):
        result = {}
        for cid, char in self._characters.items():
            if _text(char.get("circle")) == circle_id:
                result[cid] = dict(char)
        return result

    def character_circle_label(self, circle_id):
        labels = {
            "close": "ближний круг",
            "companion": "попутчики",
            "acquaintance": "знакомства",
        }
        return labels.get(circle_id, circle_id)

    def character(self, character_id):
        character_id = _text(character_id)
        return self._characters.get(character_id)

    def _character_object(self, character_id):
        character_id = _text(character_id)
        if character_id not in self._character_objects:
            char = self._characters.get(character_id)
            if char is None:
                return None
            auto_id = "char:" + character_id
            auto = self._automata.get(auto_id)
            if auto is None:
                auto = _default_automaton(
                    aid=auto_id,
                    force=_number(char.get("force"), 100.0),
                    energy=100.0,
                    health=_number(char.get("health"), HEALTH_MAX),
                )
                self._automata[auto_id] = auto
            self._character_objects[character_id] = auto
        return self._character_objects[character_id]

    def character_relations(self, character_id):
        auto = self._character_object(character_id)
        if auto is None:
            return {}
        return {
            "character_to_player": dict(auto.relations.get("player", {})),
            "player_to_character": {},
        }

    def player_relation(self, character_id, axis="affinity"):
        rel = self.character_relations(character_id)
        return rel.get("player_to_character", {}).get(_text(axis), 0.0)

    def character_condition(self, character_id):
        auto = self._character_object(character_id)
        if auto is None:
            return None
        return {
            "health": float(auto.health),
            "max_health": float(HEALTH_MAX),
            "sickness": float(auto.sickness),
            "wound": float(auto.wound),
            "alive": not auto.is_dead,
        }

    @property
    def character_actions(self):
        return {
            _text(item.get("id")): dict(item)
            for item in (self.config.get("character_actions") or ())
            if isinstance(item, Mapping) and _text(item.get("id"))
        }

    def character_action_options(self, character_id):
        char = self.character(character_id)
        if char is None:
            return []
        result = []
        for action in self.character_actions.values():
            circles = action.get("circles", [])
            if circles and char.get("circle") not in circles:
                continue
            result.append(
                {
                    "id": _text(action.get("id")),
                    "label": _text(action.get("label"), action.get("id")),
                    "description": _text(action.get("description")),
                    "enabled": True,
                    "reason": "",
                    "chance": _number(action.get("success_chance"), 0.5),
                }
            )
        return result

    def character_preview(self, action_id, character_id):
        action = self.character_actions.get(_text(action_id))
        if action is None:
            return None
        return {
            "action_id": action_id,
            "action_label": _text(action.get("label"), action_id),
            "chance": _number(action.get("success_chance"), 0.5),
            "success_text": _text(action.get("success", {}).get("text"), ""),
            "failure_text": _text(action.get("failure", {}).get("text"), ""),
            "cost_text": self._cost_text(action),
        }

    def execute_character_action(self, action_id, character_id):
        if self._finished:
            return {"ok": False, "reason": "кампания завершена"}
        if self._actions_used >= self._actions_per_day:
            return {"ok": False, "reason": "действия на сегодня исчерпаны"}
        action = self.character_actions.get(_text(action_id))
        if action is None:
            return {"ok": False, "reason": "неизвестное действие"}
        char = self.character(character_id)
        if char is None:
            return {"ok": False, "reason": "персонаж не найден"}

        self._actions_used += 1
        success_chance = _number(action.get("success_chance"), 0.5)
        success = self.rng.random() < success_chance
        branch = action.get("success" if success else "failure", {})
        effects = branch.get("effects", {})

        # Отношения персонажа → герой
        auto = self._character_object(character_id)
        if auto is not None:
            rel = auto.relations.setdefault("player", {})
            relation_delta = _as_float(effects.get("relation", 0.0))
            rel["affinity"] = _clamp(rel.get("affinity", 0.0) + relation_delta)

        # Ресурсы игрока
        player_effects = effects.get("player", {})
        for key, value in player_effects.items():
            if key in PERSONAL_RESOURCES:
                self._player_resources[key] = _clamp(
                    self._player_resources.get(key, 0.0) + _as_float(value)
                )

        result = {
            "ok": True,
            "action": action_id,
            "action_label": _text(action.get("label"), action_id),
            "target": character_id,
            "target_label": _text(char.get("name"), character_id),
            "outcome": "success" if success else "failure",
            "chance": success_chance,
            "text": _text(branch.get("text"), action.get("description", "")),
            "changes": [],
            "day": self.day,
            "context": "character",
        }
        self._last_result = result
        self._log.append(
            {
                "day": self.day,
                "kind": "character_action",
                "action": action_id,
                "character": character_id,
                "outcome": result["outcome"],
                "text": result["text"],
            }
        )
        return result

    # ------------------------------------------------------------------
    # Журнал
    # ------------------------------------------------------------------

    @property
    def log(self):
        return list(self._log)

    def log_view(self, **kwargs):
        limit = kwargs.get("limit", 50)
        return list(self._log[-limit:])

    def log_stats(self):
        return {"entries": len(self._log)}

    def _journal_event(self, kind, text):
        self._log.append(
            {"day": self.day, "kind": kind, "text": text}
        )

    # ------------------------------------------------------------------
    # Навыки и дерево навыков
    # ------------------------------------------------------------------

    @property
    def skill_labels(self):
        return {
            _text(item.get("id")): _text(item.get("label"), item.get("id"))
            for item in (self.config.get("skills") or ())
        }

    @property
    def skill_tree(self):
        return {
            _text(item.get("id")): dict(item)
            for item in (self.config.get("skills") or ())
            if isinstance(item, Mapping) and _text(item.get("id"))
        }

    @property
    def stat_labels(self):
        return dict(DEFAULT_STAT_LABELS)

    def stat_label(self, key):
        return DEFAULT_STAT_LABELS.get(_text(key), _text(key))

    # ------------------------------------------------------------------
    # Оси отношений
    # ------------------------------------------------------------------

    @property
    def relation_axis_ids(self):
        return tuple(CORE_RELATION_AXES)

    @property
    def relation_axis_labels(self):
        return {
            axis: _text(
                self.config.get("relation_axes", {})
                .get(axis, {})
                .get("label", axis)
            )
            for axis in CORE_RELATION_AXES
        }

    @property
    def relation_axis_short_labels(self):
        return {
            axis: _text(
                self.config.get("relation_axes", {})
                .get(axis, {})
                .get("short", axis)
            )
            for axis in CORE_RELATION_AXES
        }

    def relation(self, source_id, target_id):
        """Получить значение аффинности источника к цели (float -1..1)."""
        source_auto = self._automata.get(source_id)
        if source_auto is None:
            return 0.0
        return float(
            source_auto.relations.get(target_id, {}).get("affinity", 0.0)
        )

    def relation_axes(self, source_id, target_id):
        source_auto = self._automata.get(source_id)
        if source_auto is None:
            return {axis: 0.0 for axis in CORE_RELATION_AXES}
        rel = source_auto.relations.get(target_id, {})
        return {axis: float(rel.get(axis, 0.0)) for axis in CORE_RELATION_AXES}

    # ------------------------------------------------------------------
    # Время
    # ------------------------------------------------------------------

    def end_day(self):
        """Прожить один день."""
        if self._finished:
            return {"ok": False, "reason": "кампания завершена"}

        # Сброс бюджета действий
        self._actions_used = 0
        self.day += 1

        # Прогрессия здоровья/болезни игрока
        player_auto = self._player_automaton
        if player_auto is not None:
            player_auto.tick_health(resting=False)

        summary = "Мир сделал ход."
        result = {
            "ok": True,
            "day": self.day,
            "text": summary,
            "events": [],
            "changes": [],
        }
        self._last_result = {
            "ok": True,
            "action": "end_day",
            "action_label": "Завершение дня",
            "target": "",
            "target_label": "",
            "outcome": "day",
            "text": summary,
            "changes": [],
            "day": self.day,
        }
        self._journal_event("day", summary)
        return result

    def advance_days(self, days, max_days=None):
        try:
            limit = max(0, int(days))
        except (TypeError, ValueError):
            limit = 0
        if max_days is not None:
            limit = min(limit, max(0, int(max_days)))
        results = []
        for _ in range(limit):
            if self._finished:
                break
            result = self.end_day()
            if not result.get("ok"):
                break
            results.append(result)
        return results

    def tick(self, max_slot=3):
        """Внутридневной тик планировщика (A5)."""
        if self._finished:
            return []
        self._tick_stats["ticks"] += 1
        self._tick_stats["last_slot"] = _as_slot(max_slot)
        # Пока нет автономных намерений — возвращаем пустой список
        return []

    # ------------------------------------------------------------------
    # Снимок
    # ------------------------------------------------------------------

    def to_dict(self):
        return {
            "schema": SCHEMA,
            "kind": "core41_world",
            "seed": self.seed,
            "profile": dict(self.profile),
            "day": self.day,
            "player_node_id": self._player_node_id,
            "player_office_id": self._player_office_id,
            "player_resources": dict(self._player_resources),
            "player_items": list(self._player_items),
            "outcome": self._outcome,
            "ending": self._ending,
            "dismissed": self._dismissed,
            "horizon_passed": self._horizon_passed,
            "campaign": {},
        }

    def save_snapshot(self):
        return self.to_dict()

    def load_snapshot(self, snapshot):
        data = _as_mapping(snapshot)
        self._player_node_id = _text(data.get("player_node_id", ""))
        self._player_office_id = _text(data.get("player_office_id", ""))
        self.day = _as_int(data.get("day"), 1)
        self._player_resources = {
            k: _number(v, 0.0)
            for k, v in (data.get("player_resources") or {}).items()
        }
        self._player_items = list(data.get("player_items") or [])
        self._outcome = data.get("outcome")
        self._ending = data.get("ending")
        self._dismissed = bool(data.get("dismissed", False))
        self._horizon_passed = bool(data.get("horizon_passed", False))
        self._actions_used = 0
        self._log = []
        return self

    def _check_storyline(self):
        """Проверка сюжетных условий (нет финалов — инвариант проекта)."""
        return None

    # ------------------------------------------------------------------
    # Критическая пауза
    # ------------------------------------------------------------------

    def critical_pause_reason(self):
        condition = self.player_condition()
        if not condition.get("alive", True):
            return "dead"
        if float(condition.get("health", 0.0)) <= 25.0:
            return "health"
        if float(condition.get("sickness", 0.0)) >= 0.75:
            return "sickness"
        return ""
        condition = self.player_condition()
        if not condition.get("alive", True):
            return "dead"
        if float(condition.get("health", 0.0)) <= 25.0:
            return "health"
        if float(condition.get("sickness", 0.0)) >= 0.75:
            return "sickness"
        return ""
