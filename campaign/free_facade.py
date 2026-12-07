"""Тонкий фасад свободного режима поверх ``AutomataCampaign``.

Экран мира исторически говорил с ``WorldEngine``. Этот фасад повторяет
только то подмножество его API, которое нужно свободной жизни: день,
сцены, посты, работы, дневной бюджет и снимок. Состояние живёт в
кампании, контент берётся из ``agora_world.json``; ``WorldEngine`` здесь
не создаётся.

Фасад намеренно не притворяется всем движком: тяжёлые проекции UI
(коалиции, LOD, сюжетные главы) остаются следующему срезу. Зато всё, что
уже перенесено в кампанию, доступно через привычные имена и не требует
второго источника истины.

Персонажи и разговоры живут в ``free_characters.FreeCharacterMixin``:
фасад подмешивает слой, а контент и чувства читает из мира и общего
``RelationStore``. ``tick`` реализует внутридневной слот A5 с очередью
намерений ``IntentQueue`` и автономными ходами узлов.
"""

from __future__ import annotations

import math
from typing import Mapping

from . import logbook as _logbook
from .clock import SLOTS_PER_DAY
from .planner import IntentQueue, SLOTS_MAX
from .relations import (
    relation_axis_labels_from_config,
    relation_axis_short_labels_from_config,
    relation_axes_from_config,
    relation_effect_limit_from_config,
    relation_effect_weights_from_config,
)
from .roles import _as_int
from .world_support import _profile_skill, office_profile_status
from .free_characters import (
    PERSONAL_RESOURCES,
    FreeCharacterMixin,
)
from .free_time import FreeTimeMixin
from .world_campaign import (
    FREE_SIDE,
    build_world_campaign,
    free_start_entry,
)

SCHEMA = 1

ORGANIZATION_CATEGORIES = {
    "allied": "союзные",
    "hostile": "враждебные",
    "neutral": "нейтральные",
}
RELATION_ALLIED = 0.22
RELATION_HOSTILE = -0.15
ITEM_DEFAULT_SKILL = 0.08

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


def _as_mapping(value) -> Mapping:
    return value if isinstance(value, Mapping) else {}


def _text(value, default="") -> str:
    if value is None:
        return str(default)
    text = str(value).strip()
    return text or str(default)


def _number(value, default=0.0) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return float(default)
    if math.isnan(result) or math.isinf(result):
        return float(default)
    return result


class FreeWorldFacade(FreeCharacterMixin, FreeTimeMixin):
    """Свободная жизнь на общей модели кампании.

    Конструктор принимает уже проверенный конфиг мира (``load_world``),
    профиль героя и стартовые узел/должность. Снимок — свой формат с
    вложенным снимком кампании: так состояние свободного мира можно
    сохранять, не смешивая его с форматом ``WorldEngine``.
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
        campaign=None,
    ):
        self.config = dict(config or {})
        self.profile = dict(profile or {})
        self.seed = int(
            seed
            if seed is not None
            else _number(self.config.get("seed"), 7)
        )
        self.campaign = campaign or build_world_campaign(
            self.config,
            profile=self.profile,
            node_id=node_id,
            office_id=office_id,
            seed=self.seed,
        )
        self.last_result = None
        self._nodes = None
        self._actions = None
        self._characters = None
        self._character_objects = None
        self._character_actions = None
        self._items = None
        self._log_rules = None
        self._outcome = None
        self._ending = None
        self._dismissed = False
        self._horizon_passed = False
        self._day_override = None
        self.tick_stats = {
            "ticks": 0,
            "intents": 0,
            "last_cost": 0.0,
            "last_slot": 0,
            "nodes_considered": 0,
            "nodes_skipped": 0,
            "nodes_acted": 0,
        }
        # Очередь намерений (IntentQueue): отложенные действия игрока/NPC,
        # исполняемые в начале соответствующего дня. Независима от такта
        # организаций AutomataCampaign.
        self.intents = IntentQueue()
        # Узлы, которые уже совершили автономный ход в текущий день,
        # чтобы не опрашивать их повторно в рамках одного дня.
        self.node_action_day: dict = {}
        if snapshot:
            self.load_snapshot(snapshot)

    # ------------------------------------------------------------------
    # Сборка из сюжета
    # ------------------------------------------------------------------
    @classmethod
    def from_storyline(
        cls,
        storyline,
        config,
        *,
        profile=None,
        archetype_id=None,
        seed=None,
        snapshot=None,
    ):
        """Собрать фасад по архетипу из ``free_start`` сюжета."""
        storyline = dict(storyline or {})
        profile = dict(profile or {})
        archetype = (
            _text(archetype_id) or _text(profile.get("archetype_id"))
        )
        entry = free_start_entry(storyline, archetype)
        return cls(
            config,
            profile=profile,
            node_id=entry.get("node_id"),
            office_id=entry.get("office_id"),
            seed=(
                seed
                if seed is not None
                else storyline.get("campaign_seed", 7)
            ),
            snapshot=snapshot,
        )

    # ------------------------------------------------------------------
    # Время и состояние
    # ------------------------------------------------------------------
    @property
    def turn(self):
        return int(self.campaign.turn)

    @property
    def day(self):
        if self._day_override is not None:
            return self._day_override
        # День считается по прожитому времени, а не по ``turn``: первый
        # ход кампании активирует часы и поднимает ``turn`` до 1, но
        # свободный мир при открытии всё ещё находится в первом дне.
        return int(self.campaign.elapsed // self.seconds_per_day) + 1

    @day.setter
    def day(self, value):
        self._day_override = int(value)

    @property
    def days(self):
        return max(1, int(_number(self.config.get("days"), 30)))

    @property
    def infinite(self):
        return bool(self.config.get("infinite", True))

    @property
    def sandbox(self):
        return bool(self.config.get("sandbox", True))

    @property
    def offline_progress(self):
        return bool(self.config.get("offline_progress", True))

    @property
    def realtime(self):
        return bool(self.config.get("realtime", True))

    @property
    def seconds_per_day(self):
        return max(
            1.0, _number(self.config.get("seconds_per_day"), 86400.0)
        )

    @property
    def max_offline_days(self):
        return max(
            1, int(_number(self.config.get("max_offline_days"), 7))
        )

    @property
    def time_speeds(self):
        speeds = []
        for value in self.config.get("time_speeds") or (1, 2, 4, 8):
            speed = _number(value, 0.0)
            if speed >= 1.0 and speed not in speeds:
                speeds.append(speed)
        return tuple(sorted(speeds or [1.0]))

    @property
    def actions_per_day(self):
        actor = getattr(self.campaign, "avatar_actor", None)
        if actor is not None:
            return int(actor.actions_per_day)
        return max(1, int(_number(self.config.get("actions_per_day"), 3)))

    @property
    def actions_left(self):
        value = self.campaign.avatar_actions_left()
        return int(value) if value is not None else self.actions_per_day

    @property
    def finished(self):
        return bool(getattr(self.campaign, "finished", False))

    @property
    def outcome(self):
        return self._outcome if self._outcome is not None else getattr(
            self.campaign, "outcome", None
        )

    @outcome.setter
    def outcome(self, value):
        self._outcome = value

    @property
    def ending(self):
        return self._ending if self._ending is not None else getattr(
            self.campaign, "ending", None
        )

    @ending.setter
    def ending(self, value):
        self._ending = value

    @property
    def dismissed(self):
        return bool(
            self._dismissed or getattr(self.campaign, "dismissed", False)
        )

    @dismissed.setter
    def dismissed(self, value):
        self._dismissed = bool(value)

    @property
    def horizon_passed(self):
        return bool(
            self._horizon_passed
            or getattr(self.campaign, "horizon_passed", False)
        )

    @horizon_passed.setter
    def horizon_passed(self, value):
        self._horizon_passed = bool(value)

    @property
    def attached(self):
        return bool(
            self.campaign.avatar is not None
            and self.campaign.avatar.office_id
        )

    @property
    def player_node_id(self):
        if self.campaign.avatar is None:
            return ""
        return _text(self.campaign.avatar.scene_id)

    @property
    def player_office_id(self):
        if self.campaign.avatar is None:
            return ""
        return _text(self.campaign.avatar.office_id)

    # ------------------------------------------------------------------
    # Сцены и узлы
    # ------------------------------------------------------------------
    def _config_nodes(self):
        return {
            _text(item.get("id")): item
            for item in self.config.get("nodes") or ()
            if isinstance(item, Mapping) and _text(item.get("id"))
        }

    @property
    def nodes(self):
        return {item["id"]: item for item in self._node_catalog()}

    @property
    def node_order(self):
        return [item["id"] for item in self._node_catalog()]

    def sorted_nodes(self):
        return list(self._node_catalog())

    def node(self, node_id):
        node_id = _text(node_id)
        for item in self._node_catalog():
            if item["id"] == node_id:
                return item
        return None

    def node_label(self, node_id):
        node = self.node(node_id)
        return _text(node.get("name"), "—") if node else "—"

    def office_options(self, node_id):
        """Доступные должности узла для экрана выбора automatica.

        Формат совместим с ``WorldEngine.office_options``: ``id``,
        ``label``, ``enabled``, ``reason``, ``rank``. Должность принадлежит
        узлу, если её домен совпадает с доменом узла и уровень узла входит
        в допустимые уровни должности (или у должности ``levels: ["*"]``).
        Доступность проверяется через ``office_profile_status``: для
        свободного режима все подходящие должности считаются доступными,
        если профиль подходит под требования (следующий срез — полная
        проверка квалификаций).
        """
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
                    "label": _text(
                        office.get("label"), office_id
                    ),
                    "enabled": enabled,
                    "reason": reason,
                    "authority": 0,
                    "rank": _as_int(office.get("rank"), 99),
                    "competition": 0,
                }
            )
        result.sort(key=lambda item: (item["rank"], item["id"]))
        return result

    def node_level_label(self, node):
        if not node:
            return "—"
        return self.level_label(node.get("domain"), node.get("level"))

    def current_scene(self):
        return self.node(self.player_node_id)

    def scene_for_node(self, node_id):
        return self.node(node_id)

    def move_to(self, node_id):
        """Перевести героя в другой узел; неизвестный узел не меняет мир."""
        node = self.node(node_id)
        if node is None:
            return None
        result = self.campaign.move_avatar(node["id"])
        self.refresh_items()
        return result

    def attach(self, node_id, office_id):
        """Поставить героя на узел и должность (совместимо с WorldEngine)."""
        self.move_to(node_id)
        result = self.campaign.assign_avatar_office(office_id)
        self.refresh_items()
        return result

    def _node_catalog(self):
        if self._nodes is None:
            raw = self._config_nodes()
            result = []
            for scene in self.campaign.scene_catalog():
                item = dict(scene)
                source = raw.get(item["id"]) or {}
                item["stats"] = dict(source.get("stats") or {})
                item["interests"] = dict(source.get("interests") or {})
                result.append(item)
            self._nodes = result
        return self._nodes

    # ------------------------------------------------------------------
    # Подписи и справочники
    # ------------------------------------------------------------------
    @property
    def stat_labels(self):
        labels = dict(DEFAULT_STAT_LABELS)
        labels.update(
            {
                str(key): _text(value, str(key))
                for key, value in _as_mapping(
                    self.config.get("stat_labels")
                ).items()
            }
        )
        return labels

    def stat_label(self, key):
        key = _text(key)
        return self.stat_labels.get(key, key)

    @property
    def skill_labels(self):
        return {
            str(key): _text(value, str(key))
            for key, value in _as_mapping(
                self.config.get("skill_labels")
            ).items()
        }

    @property
    def skill_tree(self):
        return dict(_as_mapping(self.config.get("skill_tree")))

    @property
    def relation_axis_ids(self):
        return relation_axes_from_config(self.config)

    @property
    def relation_axis_labels(self):
        return relation_axis_labels_from_config(
            self.config, self.relation_axis_ids
        )

    @property
    def relation_axis_short_labels(self):
        return relation_axis_short_labels_from_config(
            self.config, self.relation_axis_ids
        )

    @property
    def _relation_effect_weights(self):
        return relation_effect_weights_from_config(self.config)

    @property
    def _relation_effect_limit(self):
        return relation_effect_limit_from_config(self.config)

    def relation_axes(self, source_id, target_id):
        return self.campaign.relations.axes_for(source_id, target_id)

    def relation(self, source_id, target_id):
        """Скалярная близость узлов (ось ``affinity``)."""
        return round(
            _number(
                self.campaign.relations.value(
                    source_id, target_id, "affinity"
                )
            ),
            6,
        )

    def node_path(self, node_id):
        """Путь от корня до узла; пустой список для неизвестного id."""
        path = []
        seen = set()
        node = self.node(node_id)
        while node is not None and node["id"] not in seen:
            path.append(node)
            seen.add(node["id"])
            node = self.node(node.get("parent"))
        return list(reversed(path))

    def node_depth(self, node_id):
        return max(0, len(self.node_path(node_id)) - 1)

    def is_descendant(self, node_id, ancestor_id):
        node = self.node(node_id)
        while node is not None:
            if node["id"] == ancestor_id:
                return _text(node_id) != _text(ancestor_id)
            node = self.node(node.get("parent"))
        return False

    def organization_category(self, node_id):
        """Категория узла для таба организаций.

        Правила те же, что в ``WorldEngine``: своя структура и потомки
        союзны, близкая связь делает союз, враждебная — врагом, остальное
        нейтрально. Связи читаются из общего ``RelationStore``.
        """
        node = self.node(node_id)
        if node is None:
            return ""
        if not self.attached:
            return "neutral"
        if node["id"] == self.player_node_id:
            return "allied"
        if _text(node.get("kind")) == "asset":
            return ""
        if self.is_descendant(node["id"], self.player_node_id):
            return "allied"
        relation = self.relation(self.player_node_id, node["id"])
        if relation >= RELATION_ALLIED:
            return "allied"
        if relation <= RELATION_HOSTILE:
            return "hostile"
        return "neutral"

    def organization_groups(self):
        groups = {key: [] for key in ORGANIZATION_CATEGORIES}
        for node_id in self.node_order:
            node = self.node(node_id)
            if (
                _text(node.get("kind")) == "asset"
                and node["id"] != self.player_node_id
            ):
                continue
            category = self.organization_category(node["id"])
            if category:
                groups[category].append(node)
        return groups

    def domain_label(self, domain_id):
        domain_id = _text(domain_id)
        for domain in self.config.get("domains") or ():
            if _text(_as_mapping(domain).get("id")) == domain_id:
                return _text(
                    _as_mapping(domain).get("label"), domain_id
                )
        return domain_id

    def level_label(self, domain_id, level_id):
        domain_id = _text(domain_id)
        level_id = _text(level_id)
        for domain in self.config.get("domains") or ():
            domain = _as_mapping(domain)
            if _text(domain.get("id")) != domain_id:
                continue
            for level in domain.get("levels") or ():
                level = _as_mapping(level)
                if _text(level.get("id")) == level_id:
                    return _text(level.get("label"), level_id)
        return level_id

    polities = property(
        lambda self: {
            _text(item.get("id")): dict(item)
            for item in self.config.get("polities") or ()
            if isinstance(item, Mapping) and _text(item.get("id"))
        }
    )

    @property
    def norms(self):
        return {
            _text(_as_mapping(item).get("id")): dict(item)
            for item in self.config.get("norms") or ()
            if isinstance(item, Mapping)
            and _text(item.get("id"))
        }

    @property
    def norm_entries(self):
        return [dict(item) for item in self.config.get("norms") or ()]

    # ------------------------------------------------------------------
    # Посты и персонажи
    # ------------------------------------------------------------------
    def player_post(self):
        return self.campaign.avatar_post()

    def player_office(self):
        post = self.campaign.avatar_post()
        node = self.node(self.player_node_id) or {}
        if post is None:
            return {
                "id": "",
                "title": "—",
                "node_id": _text(node.get("id")),
                "node_name": _text(node.get("name"), "—"),
                "domain": _text(node.get("domain")),
                "domain_label": self.domain_label(node.get("domain")),
                "level": _text(node.get("level")),
                "level_label": self.node_level_label(node),
                "authority": 0.0,
                "rank": 99,
            }
        return {
            "id": _text(post.get("id")),
            "title": _text(post.get("title"), "—"),
            "node_id": _text(post.get("node_id")),
            "node_name": _text(post.get("node_name"), "—"),
            "domain": _text(post.get("domain")),
            "domain_label": self.domain_label(post.get("domain")),
            "level": _text(post.get("level")),
            "level_label": self.level_label(
                post.get("domain"), post.get("level")
            ),
            "authority": round(
                _number(post.get("authority"), 0.0), 6
            ),
            "rank": int(_number(post.get("rank"), 99)),
        }

    def vacancies(self):
        return self.campaign.vacancy_board(FREE_SIDE)

    def _invalidate(self):
        self._nodes = None
        self._characters = None
        self._character_objects = None
        self.last_result = None

    # ------------------------------------------------------------------
    # Ресурсы и состояние героя
    # ------------------------------------------------------------------
    @property
    def player_resources(self):
        """Личные ресурсы мира: влияние, связи, доказательства, репутация."""
        actor = getattr(self.campaign, "avatar_actor", None)
        result = {key: 0.0 for key in PERSONAL_RESOURCES}
        if actor is not None:
            result.update(
                {
                    key: round(
                        float((actor.resources or {}).get(key, 0.0)), 6
                    )
                    for key in PERSONAL_RESOURCES
                }
            )
            result["standing"] = round(float(actor.force), 6)
        else:
            result["standing"] = 0.0
        return result

    def player_condition(self):
        actor = getattr(self.campaign, "avatar_actor", None)
        if actor is None:
            return {
                "health": 0.0,
                "max_health": 100.0,
                "sickness": 0.0,
                "wound": 0.0,
                "alive": False,
                "energy": 0.0,
                "max_energy": 100.0,
                "actions_left": self.actions_left,
                "actions_per_day": self.actions_per_day,
                "force": 0.0,
                "max_force": 1.0,
            }
        return {
            "health": float(actor.health),
            "max_health": float(actor.max_health),
            "sickness": float(actor.sickness),
            "wound": float(actor.wound),
            "alive": bool(actor.alive),
            "energy": float(actor.energy),
            "max_energy": float(actor.max_energy),
            "actions_left": int(self.actions_left),
            "actions_per_day": int(self.actions_per_day),
            "force": float(actor.force),
            "max_force": float(actor.max_force),
        }

    # ------------------------------------------------------------------
    # Предметы
    # ------------------------------------------------------------------
    @property
    def item_catalog(self):
        """Каталог предметов кампании, собранный из контента мира."""
        if self._items is None:
            raw = self.campaign.data.get("items")
            if not isinstance(raw, (list, tuple)):
                raw = self.config.get("items") or ()
            self._items = {
                _text(item.get("id")): dict(item)
                for item in raw
                if isinstance(item, Mapping) and _text(item.get("id"))
            }
        return self._items

    def item_label(self, item_id):
        item = self.item_catalog.get(_text(item_id)) or {}
        return _text(item.get("label"), _text(item_id))

    def _item_skills(self):
        return self._profile_skills()

    def _profile_skills(self):
        profile = dict(self.profile)
        if not profile:
            profile = dict(_as_mapping(self.config.get("default_profile")))
        return dict(_as_mapping(profile.get("skills")))

    @staticmethod
    def _skill_value(skills, key):
        return _number(skills.get(key), ITEM_DEFAULT_SKILL)

    def refresh_items(self):
        """Пересобрать наличные предметы по месту и профилю.

        Правила те же, что в ``WorldEngine``: предмет с ``always`` или
        доменом текущей сцены доступен сразу, предмет с ``min_skills`` —
        при достаточных навыках, выданные сюжетом вещи возвращаются даже
        после расхода. Список ограничен ``max_items``.
        """
        actor = getattr(self.campaign, "avatar_actor", None)
        if actor is None:
            return []
        if not self.attached:
            actor.item_ids = []
            return []
        node = self.current_scene() or {}
        domain = _text(node.get("domain"))
        skills = self._item_skills()
        result = []
        for item_id, item in self.item_catalog.items():
            if (
                item_id in actor.consumed_items
                and item_id not in actor.granted_items
            ):
                continue
            domains = {
                _text(value) for value in item.get("domains") or ()
            }
            if item.get("always") or (domains and domain in domains):
                result.append(item_id)
                continue
            min_skills = _as_mapping(item.get("min_skills"))
            if min_skills and all(
                self._skill_value(skills, key) + 1e-9
                >= _number(value)
                for key, value in min_skills.items()
            ):
                result.append(item_id)
        for item_id in sorted(actor.granted_items):
            if item_id in self.item_catalog and item_id not in result:
                result.append(item_id)
        limit = max(
            1,
            int(
                _number(
                    self.campaign.data.get("max_items"),
                    _number(self.config.get("max_items"), 6),
                )
            ),
        )
        actor.item_ids = result[:limit]
        return list(actor.item_ids)

    def player_items(self):
        self.refresh_items()
        actor = getattr(self.campaign, "avatar_actor", None)
        if actor is None:
            return []
        return [
            dict(self.item_catalog[item_id])
            for item_id in actor.item_ids
            if item_id in self.item_catalog
        ]

    def grant_item(self, item_id):
        actor = getattr(self.campaign, "avatar_actor", None)
        item_id = _text(item_id)
        if actor is None or item_id not in self.item_catalog:
            return False
        added = actor.grant_item(item_id)
        self.refresh_items()
        return added

    def consume_item(self, item_id):
        actor = getattr(self.campaign, "avatar_actor", None)
        if actor is None or not actor.consume_item(_text(item_id)):
            return False
        self.refresh_items()
        return True

    def _apply_item_effects(self, spec):
        """Выдать или забрать предметы из эффектов успеха/неудачи."""
        entries = spec if isinstance(spec, (list, tuple)) else [spec]
        for entry in entries:
            if not entry:
                continue
            if isinstance(entry, str):
                action, item_id = "grant", entry
            elif isinstance(entry, Mapping):
                action = _text(entry.get("action"), "grant")
                item_id = _text(
                    entry.get("id") or entry.get("item_id")
                )
            else:
                continue
            if not item_id or item_id not in self.item_catalog:
                continue
            if action in ("grant", "add"):
                if self.grant_item(item_id):
                    self._journal_event(
                        "item", "получен предмет: %s"
                        % self.item_label(item_id)
                    )
            elif action in ("take", "consume", "remove"):
                if self.consume_item(item_id):
                    self._journal_event(
                        "item", "израсходован предмет: %s"
                        % self.item_label(item_id)
                    )

    # ------------------------------------------------------------------
    # Журнал
    # ------------------------------------------------------------------
    def log_rules(self):
        if self._log_rules is None:
            raw = self.config.get("logging")
            if not isinstance(raw, Mapping) or not raw:
                raw = self.campaign.data.get("logging")
            self._log_rules = _logbook.rules_from_config(raw or {})
        return self._log_rules

    @staticmethod
    def _work_log_text(result):
        text = _text(result.get("text"))
        if text:
            return text
        actor = _text(result.get("actor_name"), "герой")
        target = _text(result.get("target_name"))
        label = _text(
            result.get("label"), _text(result.get("action_id"), "работа")
        )
        outcome = "успех" if result.get("success") else "неудача"
        if target and target != actor:
            return "%s → %s: %s — %s" % (
                actor,
                target,
                label,
                outcome,
            )
        return "%s: %s — %s" % (actor, label, outcome)

    @property
    def log(self):
        """Журнал в формате ``{day, kind, text}`` из событий кампании."""
        entries = []
        for result in self.campaign.log or ():
            if not isinstance(result, Mapping):
                continue
            entries.append(
                {
                    "day": max(1, int(_number(result.get("turn"), 1))),
                    "kind": _text(result.get("kind"), "work"),
                    "text": _text(result.get("text"))
                    or self._work_log_text(result),
                    "side": _text(result.get("actor_side"))
                    or _text(result.get("side")),
                }
            )
        for event in self.campaign.events or ():
            if not isinstance(event, Mapping):
                continue
            kind = _text(event.get("kind"), "event")
            if kind == "work":
                # Работы уже пришли из ``campaign.log`` с подписью действия.
                continue
            entries.append(
                {
                    "day": max(1, int(_number(event.get("turn"), 1))),
                    "kind": kind,
                    "text": _text(event.get("text")),
                    "side": _text(event.get("side")),
                }
            )
        entries.sort(key=lambda item: item["day"])
        return entries

    def log_view(self, **kwargs):
        return _logbook.log_view(
            self.log, rules=self.log_rules(), **kwargs
        )

    def log_digest(self, day=None):
        return _logbook.digest(
            self.log,
            day=self.day if day is None else day,
            rules=self.log_rules(),
        )

    def log_summary(self):
        return _logbook.summary_text(
            self.log, day=self.day, rules=self.log_rules()
        )

    def log_stats(self):
        return {
            "total": len(self.campaign.log or ())
            + len(self.campaign.events or ()),
            "trimmed": 0,
            "digest": self.log_digest(),
        }

    def critical_pause_reason(self):
        reason = _logbook.pause_reason(
            self.log, day=self.day, rules=self.log_rules()
        )
        if reason:
            return reason
        if self.finished:
            return "finished"
        if not self.attached:
            return "unattached"
        if not self.player_condition()["alive"]:
            return "dead"
        return ""

    def _journal_event(self, kind, text):
        self.campaign.events.append(
            {
                "turn": max(1, int(self.turn)),
                "kind": _text(kind, "event"),
                "text": _text(text),
                "side": FREE_SIDE,
            }
        )

    # ------------------------------------------------------------------
    # Работы
    # ------------------------------------------------------------------
    @property
    def actions(self):
        if self._actions is None:
            self._actions = {
                _text(item.get("id")): dict(item)
                for item in self.config.get("actions") or ()
                if isinstance(item, Mapping) and _text(item.get("id"))
            }
        return self._actions

    def action_options(
        self, target_id=None, include_disabled=True, target_ref=None
    ):
        """Опции работ с подписями, совместимыми с ``WorldEngine``.

        Доступность, причина и шанс берутся из кампании, а карточка
        действия (текст, цель, эффекты) остаётся контентной: экран
        показывает то же, что и раньше.
        """
        result = []
        for option in self.campaign.action_options(FREE_SIDE):
            action = self.actions.get(_text(option.get("id"))) or {}
            if not include_disabled and not option.get("enabled"):
                continue
            target = self._option_target(action, target_id, target_ref)
            result.append(
                {
                    "action": action,
                    "id": _text(option.get("id")),
                    "label": _text(
                        option.get("label"), option.get("id")
                    ),
                    "enabled": bool(option.get("enabled")),
                    "reason": _text(option.get("reason")),
                    "self": bool(
                        _as_mapping(action.get("target")).get("self")
                    ),
                    "target_id": _text(target.get("id")),
                    "target_ref": dict(target_ref or {}),
                    "cost": self._cost_text(action),
                    "chance": self._option_chance(action),
                    "uses": int(_number(option.get("uses"), 0)),
                    "max_uses": int(
                        _number(option.get("max_uses"), 0)
                    ),
                    "duration": _number(option.get("duration"), 0.0),
                }
            )
        return result

    def available_actions(self, target_id=None, target_ref=None):
        return [
            item["id"]
            for item in self.action_options(
                target_id,
                include_disabled=False,
                target_ref=target_ref,
            )
        ]

    def _option_target(self, action, target_id, target_ref):
        if _as_mapping(action.get("target")).get("self"):
            return self.node(self.player_node_id) or {}
        ref = _as_mapping(target_ref)
        if ref:
            return self.campaign.faction(_text(ref.get("id"))) or {}
        return self.node(target_id) or {}

    def _option_chance(self, action):
        success = _as_mapping(action.get("success"))
        return _number(
            success.get("chance"),
            _number(action.get("success_chance"), 0.6),
        )

    def preview(self, action_id, target_id=None, target_ref=None):
        """Карточка прогноза действия в форме ``WorldEngine``."""
        action = self.actions.get(_text(action_id))
        if action is None:
            return None
        option = next(
            (
                item
                for item in self.action_options(target_ref=target_ref)
                if item["id"] == _text(action_id)
            ),
            {},
        )
        success = _as_mapping(action.get("success"))
        failure = _as_mapping(action.get("failure"))
        target = self._option_target(action, target_id, target_ref)
        chance = self._option_chance(action)
        return {
            "action": action,
            "target": target,
            "target_label": _text(
                target.get("name") or target.get("label"),
                "своя должность",
            ),
            "enabled": bool(option.get("enabled")),
            "reason": _text(option.get("reason")),
            "cost": self._cost_text(action),
            "immediate": [],
            "success_chance": chance,
            "success_text": _text(success.get("text")),
            "success_effects": [],
            "success_effects_map": dict(
                _as_mapping(success.get("effects"))
            ),
            "failure_chance": _number(
                failure.get("chance"), max(0.0, 1.0 - chance)
            ),
            "failure_text": _text(failure.get("text")),
            "failure_effects": [],
            "failure_effects_map": dict(
                _as_mapping(failure.get("effects"))
            ),
            "immediate_map": dict(_as_mapping(action.get("immediate"))),
        }

    def _cost_text(self, action):
        cost = _as_mapping(action.get("cost"))
        parts = []
        for key, value in _as_mapping(cost.get("player")).items():
            parts.append(
                "%s: %s" % (self.stat_label(key), _number(value))
            )
        if cost.get("node"):
            parts.append("ресурсы структуры")
        return ", ".join(parts) or "без прямой платы"

    def execute(self, action_id, target_id=None, target_ref=None):
        """Выполнить работу героя и вернуть результат для экрана."""
        if self.finished:
            return {"ok": False, "reason": "кампания завершена"}
        action = self.actions.get(_text(action_id))
        if action is None:
            return {"ok": False, "reason": "неизвестное действие"}
        result = self.campaign.perform(
            FREE_SIDE,
            action["id"],
            target=self._target_param(action, target_id, target_ref),
        )
        if not result.get("ok"):
            return result
        view = self._result_view(result, action)
        branch = _as_mapping(
            action.get("success" if result.get("success") else "failure")
        )
        effects = _as_mapping(branch.get("effects"))
        self._apply_item_effects(
            effects.get("item") or effects.get("items")
        )
        # Подпись ветки — часть журнала: кампания хранит результат работы,
        # а фасад добавляет к нему человеческий текст контента.
        if self.campaign.log and isinstance(
            self.campaign.log[-1], dict
        ):
            entry = self.campaign.log[-1]
            if not _text(entry.get("text")):
                entry["text"] = view["text"]
        self.last_result = view
        return view

    def _target_param(self, action, target_id, target_ref):
        target = _as_mapping(action.get("target"))
        if target.get("self") or not target.get("required"):
            return "self"
        ref = _as_mapping(target_ref)
        for candidate in (
            ref.get("side"),
            ref.get("faction_id"),
            target_id,
        ):
            candidate = _text(candidate)
            if candidate and self.campaign.faction(candidate) is not None:
                return candidate
        # Соперник по умолчанию уже задан данными партии.
        return None

    def _result_view(self, result, action):
        success = bool(result.get("success"))
        branch = _as_mapping(
            action.get("success" if success else "failure")
        )
        changes = []
        for scope in ("self", "target"):
            for key, value in _as_mapping(
                _as_mapping(result.get("asset_deltas")).get(scope)
            ).items():
                changes.append((self.stat_label(key), _number(value)))
        return dict(
            result,
            outcome="success" if success else "failure",
            action_label=_text(
                result.get("label"), action.get("id", "")
            ),
            text=_text(branch.get("text")),
            changes=changes,
        )

    # ------------------------------------------------------------------
    # Время
    # ------------------------------------------------------------------
    def _check_storyline(self):
        """Проверка сюжетных условий для свободного режима.

        По инварианту проекта в свободном режиме нет финальных сцен
        (win/lose/neutral). Sandbox-мир без сюжета не имеет терминальных
        условий: ничего не делает и не меняет ``finished``. Метод оставлен
        для совместимости с API экрана, который может вызывать его при
        проверке исходов дня.
        """
        return None

    def end_day(self):
        """Прожить один день кампании и вернуть сводку для экрана."""
        if self.finished:
            return {"ok": False, "reason": "кампания завершена"}
        events = []
        # 1. Просроченные намерения (долг) — исполняются первыми.
        events.extend(self._run_overdue())
        # 2. Все намерения на текущий день (полный слот).
        events.extend(self._run_intents(max_slot=SLOTS_MAX))
        # 3. Автономные ходы всех узлов за день.
        events.extend(self._run_node_actions(max_slot=None))
        # 4. Такт кампании (организации, ИИ фракций, события, процессы).
        before = len(self.campaign.events)
        self.campaign.advance_simulation(
            self.seconds_per_day, tick=True
        )
        events.extend(list(self.campaign.events[before:]))
        # Материализуем дневной сброс сразу: иначе снимок до первого
        # чтения ``actions_left`` сохранил бы вчерашний остаток.
        self.campaign.avatar_actions_left()
        # Сброс отслеживания автономных ходов узлов на следующий день.
        self.node_action_day = {}
        summary = "Мир сделал ход: %d событий." % len(events)
        result = {
            "ok": True,
            "day": self.day,
            "text": summary,
            "events": events,
            "changes": [],
        }
        self.last_result = {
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
        self.refresh_items()
        self._invalidate()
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
            if self.finished:
                break
            result = self.end_day()
            if not result.get("ok"):
                break
            results.append(result)
            if self.finished:
                break
        return results

    # ------------------------------------------------------------------
    # Снимок
    # ------------------------------------------------------------------
    def to_dict(self):
        # Снимок должен содержать уже сброшенный бюджет нового дня, даже
        # если UI ещё не успел прочитать ``actions_left``.
        self.campaign.avatar_actions_left()
        return {
            "schema": SCHEMA,
            "kind": "free_facade",
            "seed": self.seed,
            "profile": dict(self.profile),
            "outcome": self._outcome,
            "ending": self._ending,
            "dismissed": self._dismissed,
            "horizon_passed": self._horizon_passed,
            "day_override": self._day_override,
            "intents": self.intents.to_list(),
            "node_action_day": dict(self.node_action_day),
            "campaign": self.campaign.save_snapshot(),
        }

    def save_snapshot(self):
        return self.to_dict()

    def load_snapshot(self, snapshot):
        data = _as_mapping(snapshot)
        payload = data.get("campaign")
        if not isinstance(payload, Mapping):
            payload = data
        self.campaign.load_snapshot(dict(payload))
        profile = data.get("profile")
        if isinstance(profile, Mapping) and profile:
            self.profile = dict(profile)
        self._outcome = data.get("outcome")
        self._ending = data.get("ending")
        self._dismissed = bool(data.get("dismissed", False))
        self._horizon_passed = bool(data.get("horizon_passed", False))
        self._day_override = data.get("day_override")
        # Восстановить очередь намерений и отслеживание узлов.
        intents_data = data.get("intents")
        if isinstance(intents_data, list):
            self.intents.load(intents_data)
        node_action_day = data.get("node_action_day")
        if isinstance(node_action_day, dict):
            self.node_action_day = {
                str(k): int(v) for k, v in node_action_day.items()
            }
        else:
            self.node_action_day = {}
        self._items = None
        self._invalidate()
        return self


__all__ = ["FreeWorldFacade", "SCHEMA"]
