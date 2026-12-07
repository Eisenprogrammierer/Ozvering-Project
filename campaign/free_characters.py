"""Персонажи и разговоры свободного режима.

Слой вынесен из ``free_facade``: карточки людей, круги общения, личные
ресурсы и броски разговоров — это отдельная механика поверх общего
``RelationStore``. Фасад подмешивает миксин и остаётся тонким.

Контент (кто с кем знаком, стартовые чувства, реплики и эффекты веток)
читается из мира как есть. Состояние — день, потраченные действия,
кулдауны и ресурсы — живёт в кампании и её ``CampaignActor``.
"""

from __future__ import annotations

import hashlib
from typing import Mapping

from core41 import Automaton, HEALTH_MAX

from .actor import campaign_success_chance
from .canon import CHARACTER_CIRCLES
from .qualitative import cost_phrase, effect_phrase
from .relations import relation_effect
from .success import resolve_success_coefficients, success_margin
from .world_campaign import FREE_SIDE

PERSONAL_RESOURCES = ("influence", "favor", "evidence")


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


class FreeCharacterMixin:
    """API собеседников и разговоров для ``FreeWorldFacade``."""

    # ------------------------------------------------------------------
    # Персонажи и разговоры
    # ------------------------------------------------------------------
    @property
    def avatar_character_id(self):
        """Идентификатор героя внутри кампании."""
        return _text(
            getattr(getattr(self.campaign, "avatar", None), "character_id", "")
            or self.campaign.data.get("player_character_id")
        )

    def _character_view(self, character):
        """Карточка человека в формате ``WorldEngine``.

        Статичные поля берутся из контента, чувства — из общего
        ``RelationStore`` направлением ``человек → герой``. Герой в
        список собеседников не входит: он не разговаривает сам с собой.
        """
        campaign_id = _text(getattr(character, "campaign_id", ""))
        display_id = _text(
            getattr(character, "campaign_world_id", "") or campaign_id
        )
        axes = self.campaign.relations.axes_for(
            campaign_id, self.avatar_character_id
        )
        view = {
            "id": display_id,
            "campaign_id": campaign_id,
            "name": _text(getattr(character, "name", ""), display_id),
            "role": _text(
                getattr(character, "campaign_role", "")
                or getattr(character, "campaign_post", "")
            ),
            "post": _text(getattr(character, "campaign_post", "")),
            "post_id": _text(
                getattr(character, "campaign_post_id", "")
            ),
            "circle": _text(
                getattr(character, "campaign_circle", ""), "acquaintance"
            ),
            "node_id": _text(getattr(character, "scene_id", "")),
            "organ_id": _text(
                getattr(character, "campaign_organ_id", "")
            ),
            "tags": list(getattr(character, "campaign_tags", []) or ()),
            "description": _text(
                getattr(character, "campaign_description", "")
            ),
            "portrait": _text(
                getattr(character, "campaign_portrait", "")
            ),
            "alive": not bool(getattr(character, "is_dead", False)),
            "health": round(
                float(getattr(character, "health", 0.0)), 6
            ),
            "max_health": float(HEALTH_MAX),
            "sickness": round(
                float(getattr(character, "sickness", 0.0)), 6
            ),
            "wound": round(float(getattr(character, "wound", 0.0)), 6),
        }
        for axis in self.relation_axis_ids:
            view[axis] = round(float(axes.get(axis, 0.0)), 6)
        return view

    def _load_characters(self):
        if self._characters is None:
            views = {}
            objects = {}
            for faction in self.campaign.factions.values():
                for character in faction.characters:
                    if bool(
                        getattr(character, "campaign_is_player", False)
                    ):
                        continue
                    campaign_id = _text(
                        getattr(character, "campaign_id", "")
                    )
                    if not campaign_id:
                        continue
                    view = self._character_view(character)
                    display_id = _text(view.get("id"))
                    if not display_id or display_id in views:
                        continue
                    views[display_id] = view
                    objects[display_id] = character
            # Порядок мира: сначала ``characters``, затем публика сцен.
            # Экран листает круг в том же порядке, что и ``WorldEngine``.
            ordered = {}
            for character_id in self._world_character_order():
                if character_id in views:
                    ordered[character_id] = views.pop(character_id)
            ordered.update(views)
            self._characters = ordered
            self._character_objects = objects
        return self._characters

    def _world_character_order(self):
        order = []
        seen = set()
        for item in self.config.get("characters") or ():
            character_id = _text(_as_mapping(item).get("id"))
            if character_id and character_id not in seen:
                order.append(character_id)
                seen.add(character_id)
        for scene in sorted(
            (
                _as_mapping(item)
                for item in self.config.get("scenes") or ()
            ),
            key=lambda item: (
                _text(item.get("location")),
                _text(item.get("id")),
            ),
        ):
            for person in scene.get("public") or ():
                character_id = _text(_as_mapping(person).get("id"))
                if character_id and character_id not in seen:
                    order.append(character_id)
                    seen.add(character_id)
        return order

    @property
    def characters(self):
        return self._load_characters()

    def characters_by_circle(self, circle_id):
        circle_id = _text(circle_id)
        return [
            view
            for view in self.characters.values()
            if _text(view.get("circle")) == circle_id
        ]

    def character_circle_label(self, circle_id):
        circle_id = _text(circle_id)
        return CHARACTER_CIRCLES.get(circle_id, circle_id)

    def character(self, character_id):
        return self.characters.get(_text(character_id))

    def _character_object(self, character_id):
        self._load_characters()
        return (self._character_objects or {}).get(_text(character_id))

    def character_relations(self, character_id):
        """Оба направления чувств: человек к герою и герой к человеку."""
        character = self._character_object(character_id)
        empty = {
            "character_to_player": {
                axis: 0.0 for axis in self.relation_axis_ids
            },
            "player_to_character": {
                axis: 0.0 for axis in self.relation_axis_ids
            },
        }
        if character is None:
            return empty
        campaign_id = _text(getattr(character, "campaign_id", ""))
        player_id = self.avatar_character_id
        return {
            "character_to_player": {
                axis: round(
                    float(
                        self.campaign.relations.value(
                            campaign_id, player_id, axis
                        )
                    ),
                    6,
                )
                for axis in self.relation_axis_ids
            },
            "player_to_character": {
                axis: round(
                    float(
                        self.campaign.relations.value(
                            player_id, campaign_id, axis
                        )
                    ),
                    6,
                )
                for axis in self.relation_axis_ids
            },
        }

    def player_relation(self, character_id, axis="affinity"):
        return self.character_relations(character_id)[
            "player_to_character"
        ].get(_text(axis), 0.0)

    def character_condition(self, character_id):
        character = self._character_object(character_id)
        if character is None:
            return None
        return {
            "health": float(getattr(character, "health", 0.0)),
            "max_health": float(HEALTH_MAX),
            "sickness": float(getattr(character, "sickness", 0.0)),
            "wound": float(getattr(character, "wound", 0.0)),
            "alive": not bool(getattr(character, "is_dead", False)),
        }

    @property
    def character_actions(self):
        if self._character_actions is None:
            self._character_actions = {
                _text(item.get("id")): dict(item)
                for item in self.config.get("character_actions") or ()
                if isinstance(item, Mapping) and _text(item.get("id"))
            }
        return self._character_actions

    def _character_cost_reason(self, action):
        if not self.attached:
            return "сначала выберите должность"
        cost = _as_mapping(action.get("cost"))
        faction = self.campaign.faction(FREE_SIDE)
        assets = _as_mapping(faction.assets if faction else {})
        for key, value in _as_mapping(cost.get("node")).items():
            if _number(assets.get(key), 0.0) + 1e-9 < _number(value, 0.0):
                return "недостаточно ресурса структуры «%s»" % (
                    self.stat_label(key)
                )
        resources = self.player_resources
        for key, value in _as_mapping(cost.get("player")).items():
            if _number(resources.get(key), 0.0) + 1e-9 < _number(
                value, 0.0
            ):
                return "недостаточно личного ресурса «%s»" % (
                    self.stat_label(key)
                )
        actor = getattr(self.campaign, "avatar_actor", None)
        owned = set(getattr(actor, "item_ids", []) or ())
        for item_id in cost.get("items") or ():
            if _text(item_id) not in owned:
                return "нужен предмет: %s" % self.item_label(item_id)
        return ""

    def _character_reason(self, action, character):
        view = self._character_view(character)
        if not view["alive"]:
            return "собеседник мёртв"
        circles = action.get("circles") or ()
        if circles and view["circle"] not in circles:
            return "этот шаг не подходит для такой связи"
        axes = self.character_relations(view["id"])["character_to_player"]
        requires = _as_mapping(action.get("requires"))
        for key, minimum in _as_mapping(
            requires.get("character")
        ).items():
            if float(axes.get(key, 0.0)) + 1e-9 < _number(minimum, 0.0):
                return "недостаточно: %s" % self.relation_axis_labels.get(
                    key, key
                )
        resources = self.player_resources
        for key, minimum in _as_mapping(requires.get("player")).items():
            if _number(resources.get(key), 0.0) + 1e-9 < _number(
                minimum, 0.0
            ):
                return "нужно больше личного ресурса «%s»" % (
                    self.stat_label(key)
                )
        skills = self._profile_skills()
        for skill, minimum in _as_mapping(requires.get("skills")).items():
            if _number(skills.get(skill), 0.0) + 1e-9 < _number(
                minimum, 0.0
            ):
                return "нужен навык «%s»" % self.skill_labels.get(
                    skill, skill
                )
        reason = self._character_cost_reason(action)
        if reason:
            return reason
        if self.actions_left <= 0:
            return "действия на сегодня исчерпаны"
        actor = getattr(self.campaign, "avatar_actor", None)
        if action.get("once") and _text(action["id"]) in set(
            getattr(actor, "used_character_actions", []) or ()
        ):
            return "действие уже использовано"
        cooldown = int(_number(action.get("cooldown_days"), 0))
        if cooldown and actor is not None:
            key = "character:%s:%s" % (action["id"], view["id"])
            last_day = (
                getattr(actor, "character_cooldowns", {}) or {}
            ).get(key)
            if last_day is not None and self.day - int(last_day) < cooldown:
                return "повтор не раньше дня %d" % (
                    int(last_day) + cooldown
                )
        return ""

    def _character_cost_text(self, action):
        cost = _as_mapping(action.get("cost"))
        parts = []
        for key, value in _as_mapping(cost.get("node")).items():
            parts.append(
                cost_phrase(self.stat_label(key), _number(value))
            )
        for key, value in _as_mapping(cost.get("player")).items():
            parts.append(
                cost_phrase(self.stat_label(key), _number(value))
            )
        for item_id in cost.get("items") or ():
            parts.append("предмет: %s" % self.item_label(item_id))
        return ", ".join(parts) or "без прямой платы"

    def character_action_options(self, character_id):
        character = self._character_object(character_id)
        if character is None:
            return []
        view = self._character_view(character)
        result = []
        for action in self.character_actions.values():
            reason = self._character_reason(action, character)
            success = _as_mapping(action.get("success"))
            result.append(
                {
                    "action": action,
                    "id": _text(action.get("id")),
                    "label": _text(
                        action.get("label"), action.get("id")
                    ),
                    "enabled": not reason,
                    "reason": reason,
                    "cost": self._character_cost_text(action),
                    "chance": _number(
                        success.get("chance"),
                        _number(action.get("success_chance"), 0.6),
                    ),
                    "character_id": view["id"],
                    "character_name": view["name"],
                }
            )
        return result

    def _effect_lines(self, effects):
        """Строки эффектов для карточки прогноза (как у ``WorldEngine``)."""
        effects = _as_mapping(effects)
        lines = []
        for section, label in (
            ("node", "структура"),
            ("target", "цель"),
            ("player", "вы"),
        ):
            for key, value in _as_mapping(effects.get(section)).items():
                amount = _number(value, 0.0)
                if abs(amount) < 1e-9:
                    continue
                lines.append(
                    "%s · %s"
                    % (
                        label,
                        effect_phrase(
                            self.relation_axis_labels.get(
                                key, self.stat_label(key)
                            ),
                            amount,
                        ),
                    )
                )
        return lines

    def character_preview(self, action_id, character_id):
        action = self.character_actions.get(_text(action_id))
        if action is None:
            return None
        character = self._character_object(character_id)
        view = self._character_view(character) if character is not None else {}
        reason = (
            self._character_reason(action, character)
            if character is not None
            else "собеседник не найден"
        )
        success = _as_mapping(action.get("success"))
        failure = _as_mapping(action.get("failure"))
        chance = _number(
            success.get("chance"),
            _number(action.get("success_chance"), 0.6),
        )
        return {
            "action": action,
            "character": view,
            "target_label": _text(view.get("name"), "—"),
            "enabled": not reason,
            "reason": reason,
            "cost": self._character_cost_text(action),
            "immediate": self._effect_lines(action.get("immediate")),
            "success_chance": chance,
            "success_text": _text(success.get("text")),
            "success_effects": self._effect_lines(
                success.get("effects")
            ),
            "failure_chance": _number(
                failure.get("chance"), max(0.0, 1.0 - chance)
            ),
            "failure_text": _text(failure.get("text")),
            "failure_effects": self._effect_lines(
                failure.get("effects")
            ),
            "immediate_map": dict(_as_mapping(action.get("immediate"))),
            "success_effects_map": dict(
                _as_mapping(success.get("effects"))
            ),
            "failure_effects_map": dict(
                _as_mapping(failure.get("effects"))
            ),
        }

    @staticmethod
    def _ratio(value):
        return max(0.0, min(1.0, (float(value) + 1.0) / 2.0))

    def _character_unit(self, character, axes):
        """Автомат собеседника для того же броска, что в ``WorldEngine``."""
        return Automaton(
            id=_text(getattr(character, "campaign_id", "character")),
            force=self._ratio(axes.get("affinity", 0.0)),
            max_force=1.0,
            energy=self._ratio(axes.get("trust", 0.0)),
            max_energy=1.0,
            health=float(getattr(character, "health", HEALTH_MAX)),
            max_health=HEALTH_MAX,
            sickness=float(getattr(character, "sickness", 0.0)),
            skills={"force": 0.5, "info": 0.5},
        )

    def _character_chance(self, action, character, view):
        success = _as_mapping(action.get("success"))
        base = _number(
            success.get("chance"),
            _number(action.get("success_chance"), 0.6),
        )
        axes = self.character_relations(view["id"])["character_to_player"]
        form = _text(action.get("form"), "force")
        shift = relation_effect(
            axes,
            form,
            weights=self._relation_effect_weights,
            limit=self._relation_effect_limit,
        )
        attacker = getattr(self.campaign, "avatar_actor", None)
        if attacker is None:
            attacker = getattr(self.campaign, "player", None)
        return campaign_success_chance(
            base + shift,
            attacker,
            self._character_unit(character, axes),
            form=form,
            amount=0.0,
            coefficients=resolve_success_coefficients(action),
        )

    def _roll(self, token):
        digest = hashlib.sha256(
            ("%s:%s" % (self.seed, token)).encode("utf-8")
        ).hexdigest()
        return int(digest[:12], 16) / float(16**12)

    def _pay_character_cost(self, action):
        cost = _as_mapping(action.get("cost"))
        faction = self.campaign.faction(FREE_SIDE)
        if faction is not None:
            for key, value in _as_mapping(cost.get("node")).items():
                if key in faction.assets:
                    faction.assets[key] = max(
                        0.0,
                        min(
                            1.0,
                            float(faction.assets[key])
                            - _number(value, 0.0),
                        ),
                    )
        for key, value in _as_mapping(cost.get("player")).items():
            self._apply_player_delta(key, -_number(value, 0.0))
        for item_id in cost.get("items") or ():
            self.consume_item(item_id)

    def _apply_player_delta(self, key, delta):
        actor = getattr(self.campaign, "avatar_actor", None)
        if actor is None:
            return 0.0
        key = _text(key)
        if key == "standing":
            before = float(actor.force)
            actor.force = max(0.0, min(1.0, before + float(delta)))
            return actor.force - before
        if key in PERSONAL_RESOURCES:
            before = float(actor.resources.get(key, 0.0))
            actor.resources[key] = max(
                0.0, min(1.0, before + float(delta))
            )
            return actor.resources[key] - before
        return 0.0

    def _apply_player_map(self, changes):
        changed = []
        for key, value in _as_mapping(changes).items():
            delta = self._apply_player_delta(key, _number(value, 0.0))
            if abs(delta) > 1e-9:
                changed.append((self.stat_label(key), delta))
        return changed

    @staticmethod
    def _merge_changes(changes):
        result = []
        index = {}
        for label, delta in changes:
            label = _text(label)
            amount = float(delta)
            if not label or abs(amount) < 1e-9:
                continue
            if label in index:
                position = index[label]
                result[position] = (
                    label, result[position][1] + amount
                )
            else:
                index[label] = len(result)
                result.append((label, amount))
        return [
            (label, amount)
            for label, amount in result
            if abs(amount) > 1e-9
        ]

    def _apply_character_effects(self, effects, view, character):
        effects = _as_mapping(effects)
        if not effects:
            return []
        campaign_id = _text(getattr(character, "campaign_id", ""))
        player_id = self.avatar_character_id
        changed = []
        axes = {
            axis: _number(effects.get(axis), 0.0)
            for axis in self.relation_axis_ids
            if axis in effects
        }
        if axes:
            applied = self.campaign.relations.add(
                campaign_id, player_id, axes
            )
            for axis, delta in applied.items():
                if abs(delta) > 1e-9:
                    changed.append(
                        (
                            "%s · %s"
                            % (
                                view.get("name", ""),
                                self.relation_axis_labels.get(axis, axis),
                            ),
                            delta,
                        )
                    )
        view_axes = {
            _text(key)[7:]: _number(value, 0.0)
            for key, value in effects.items()
            if _text(key).startswith("player_")
            and _text(key)[7:] in self.relation_axis_ids
        }
        if view_axes:
            applied = self.campaign.relations.add(
                player_id, campaign_id, view_axes
            )
            for axis, delta in applied.items():
                if abs(delta) > 1e-9:
                    changed.append(
                        (
                            "вы · %s"
                            % self.relation_axis_labels.get(axis, axis),
                            delta,
                        )
                    )
        changed.extend(self._apply_player_map(effects.get("player")))
        node_delta = _number(effects.get("node_relation"), 0.0)
        extra_axes = dict(_as_mapping(effects.get("node_relation_axes")))
        back = effects.get("node_relation_back")
        if (
            abs(node_delta) > 1e-9 or back is not None or extra_axes
        ) and self.attached and _text(view.get("node_id")):
            source = self.player_node_id
            target = _text(view.get("node_id"))
            if target and self.node(target) is not None:
                if abs(node_delta) > 1e-9:
                    self.campaign.relations.add(
                        source, target, {"affinity": node_delta}
                    )
                if back is not None:
                    self.campaign.relations.add(
                        target,
                        source,
                        {"affinity": _number(back, 0.0)},
                    )
                if extra_axes:
                    self.campaign.relations.add(
                        target, source, extra_axes
                    )
                if abs(node_delta) > 1e-9:
                    changed.append(
                        (
                            "%s · отношения"
                            % self.node_label(target),
                            node_delta,
                        )
                    )
        return self._merge_changes(changed)

    def execute_character_action(self, action_id, character_id):
        """Провести разговор и вернуть результат в форме ``WorldEngine``."""
        if self.finished:
            return {"ok": False, "reason": "кампания завершена"}
        action = self.character_actions.get(_text(action_id))
        character = self._character_object(character_id)
        if action is None:
            return {"ok": False, "reason": "неизвестное действие"}
        if character is None:
            return {"ok": False, "reason": "собеседник не найден"}
        reason = self._character_reason(action, character)
        if reason:
            return {"ok": False, "reason": reason}
        if not self.attached:
            return {"ok": False, "reason": "сначала выберите должность"}
        view = self._character_view(character)
        self._pay_character_cost(action)
        changed = self._apply_character_effects(
            action.get("immediate"), view, character
        )
        success = _as_mapping(action.get("success"))
        failure = _as_mapping(action.get("failure"))
        chance = self._character_chance(action, character, view)
        actor = getattr(self.campaign, "avatar_actor", None)
        count = int(getattr(actor, "character_action_count", 0))
        roll = self._roll(
            "character:%s:%s:%s:%s"
            % (self.day, action["id"], view["id"], count)
        )
        outcome = "success" if roll < chance else "failure"
        branch = success if outcome == "success" else failure
        changed.extend(
            self._apply_character_effects(
                branch.get("effects"), view, character
            )
        )
        if not self.campaign._spend_avatar_action(FREE_SIDE):
            return {"ok": False, "reason": "действия на сегодня исчерпаны"}
        if actor is not None:
            actor.character_action_count = count + 1
            cooldown = int(_number(action.get("cooldown_days"), 0))
            if cooldown:
                actor.character_cooldowns[
                    "character:%s:%s" % (action["id"], view["id"])
                ] = self.day
            if action.get("once") and action["id"] not in (
                actor.used_character_actions
            ):
                actor.used_character_actions.append(action["id"])
        text = _text(branch.get("text"), action.get("description", ""))
        result = {
            "ok": True,
            "action": action["id"],
            "action_label": _text(
                action.get("label"), action["id"]
            ),
            "target": view["id"],
            "target_label": view["name"],
            "outcome": outcome,
            "chance": chance,
            "roll": roll,
            "margin": success_margin(chance, roll),
            "text": text,
            "changes": changed,
            "day": self.day,
            "context": "character",
        }
        self.last_result = result
        self.campaign.log.append(
            {
                "turn": self.day,
                "kind": outcome,
                "text": "%s → %s: %s"
                % (result["action_label"], view["name"], text),
                "actor_side": FREE_SIDE,
            }
        )
        self._characters = None
        self._character_objects = None
        return result

