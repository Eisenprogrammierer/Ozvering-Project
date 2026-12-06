"""Снимок, сохранение, загрузка и аудит."""

from __future__ import annotations

import copy

from bdi import Belief

from .automata_support import (
    AI_MODEL_DEFAULTS,
    AVATAR_SCHEMA_VERSION,
    AvatarError,
    CAPABILITY_SCHEMA_VERSION,
    CONTEXT_MAX,
    CONTEXT_MIN,
    Mapping,
    ObligationLedger,
    RelationStore,
    SCHEMA_VERSION,
    SNAPSHOT_TAIL,
    StateMachine,
    StateMachineError,
    WORK_TRACE_VERSION,
    _as_mapping,
    _clamp,
    _merged_mapping,
    _nested_tuple,
    _number,
    _relation_model,
    asset_keys,
    avatar_from_snapshot,
    logger,
    math,
    migrate_snapshot,
    stamp_snapshot,
    validate_organ_network,
)
from .intel import IntelBook


class AutomataSnapshotMixin:

    def _machines_snapshot(self):
        return {
            "factions": {
                side: machine.to_dict()
                for side, machine in self.faction_machines.items()
            },
            "subfactions": {
                side: {
                    sub_id: machine.to_dict()
                    for sub_id, machine in machines.items()
                }
                for side, machines in self.subfaction_machines.items()
            },
            "organs": {
                side: {
                    organ_id: machine.to_dict()
                    for organ_id, machine in machines.items()
                }
                for side, machines in self.organ_machines.items()
            },
        }

    def _restore_machines(self, data):
        data = _as_mapping(data)
        for side, payload in _as_mapping(
            data.get("factions")
        ).items():
            machine = self.faction_machines.get(str(side))
            if machine is None:
                continue
            try:
                self.faction_machines[str(side)] = StateMachine.from_dict(
                    payload, machine.definition
                )
            except (StateMachineError, ValueError) as error:
                logger.warning(
                    "Автомат фракции %s не восстановлен: %s",
                    side,
                    error,
                )
        for side, entries in _as_mapping(
            data.get("subfactions")
        ).items():
            machines = self.subfaction_machines.get(str(side), {})
            for sub_id, payload in _as_mapping(entries).items():
                machine = machines.get(str(sub_id))
                if machine is None:
                    continue
                try:
                    machines[str(sub_id)] = StateMachine.from_dict(
                        payload, machine.definition
                    )
                except (StateMachineError, ValueError) as error:
                    logger.warning(
                        "Автомат подфракции %s/%s не восстановлен: %s",
                        side,
                        sub_id,
                        error,
                    )
        for side, entries in _as_mapping(data.get("organs")).items():
            machines = self.organ_machines.get(str(side), {})
            for organ_id, payload in _as_mapping(entries).items():
                machine = machines.get(str(organ_id))
                if machine is None:
                    continue
                try:
                    machines[str(organ_id)] = StateMachine.from_dict(
                        payload, machine.definition
                    )
                except (StateMachineError, ValueError) as error:
                    logger.warning(
                        "Автомат органа %s/%s не восстановлен: %s",
                        side,
                        organ_id,
                        error,
                    )

    def snapshot(self):
        data = {
            "preset_id": self.preset_id,
            "title": self.title,
            "capability_schema": int(
                getattr(
                    self, "capability_schema", CAPABILITY_SCHEMA_VERSION
                )
            ),
            "work_trace_version": int(
                getattr(self, "work_trace_version", WORK_TRACE_VERSION)
            ),
            "turn": self.turn,
            "cycle_limit": self.cycle_limit,
            # Совместимые ключи для снимков, читаемых старым кодом.
            "max_turns": self.cycle_limit,
            "turn_active": bool(self._turn_active),
            "elapsed": round(float(self.elapsed), 6),
            # Гистерезис критических нужд: после «Игнорировать» время
            # эмуляции не останавливается снова до указанного момента.
            "need_grace": {
                str(key): round(float(value), 6)
                for key, value in sorted(
                    (getattr(self, "need_grace", {}) or {}).items()
                )
            },
            "need_hold": sorted(
                str(key) for key in (getattr(self, "need_hold", ()) or ())
            ),
            "speed": int(self.speed),
            "realtime": self._snapshot_realtime(),
            "ai_progress": round(float(self._ai_progress), 6),
            "round_progress": round(float(self._round_progress), 6),
            "action_process": dict(self.action_process),
            "character_slots": int(self.character_slots),
            "process_seq": int(self._process_seq),
            "processes": [
                dict(record) for record in self.processes
            ],
            "score_streak": self.score_streak,
            "score_streak_side": self.score_streak_side,
            "score_recent": [
                round(float(value), 6) for value in self.score_recent
            ],
            "player_side": self.player_side,
            "avatar_schema": AVATAR_SCHEMA_VERSION,
            "avatar": (
                self.avatar.as_dict() if self.avatar is not None else None
            ),
            "rival_side": self.rival_side,
            "outcome": self.outcome,
            "finished": self.finished,
            "factions": {
                side: faction.snapshot()
                for side, faction in self.factions.items()
            },
            "events": list(self.events[-SNAPSHOT_TAIL:]),
            "story_events": list(self.story_events[-SNAPSHOT_TAIL:]),
            "narrative": list(self.narrative[-SNAPSHOT_TAIL:]),
            "briefing_seen": bool(self.briefing_seen),
            "machines": self._machines_snapshot(),
            "log": list(self.log[-SNAPSHOT_TAIL:]),
            "obligations": self.obligations.to_list(),
            "relations": self.relations.snapshot(),
            "vacancies": self.vacancy_board(),
            "dispatch": self.dispatch.snapshot(),
            "intel": self.intel.as_dict(),
        }
        # Бюджет аватара — состояние только тех партий, где он включён.
        # У лидеров ключа нет, поэтому golden-срез не меняется.
        if getattr(self, "avatar_actor", None) is not None:
            data["avatar_actor"] = self.avatar_actor.state_dict()
        return data

    def save_snapshot(self):
        """Полный снимок: журнал, организации и состояние ГСЧ."""
        data = stamp_snapshot(self.snapshot(), SCHEMA_VERSION)
        # Конфиг ИИ — часть состояния: без него загрузка сейва молча
        # вернула бы legacy-бэкенд вместо soar/shadow. В ``snapshot()``
        # его нет, чтобы паритет бэкендов сравнивал только симуляцию.
        data["ai_model"] = copy.deepcopy(self.ai_model)
        # Режим свободного аватара — часть конфигурации партии, а не
        # симуляции: в ``snapshot()`` его нет, чтобы golden-срез не
        # менялся от добавления UI-режима.
        data["free_avatar"] = bool(getattr(self, "free_avatar", False))
        if self.rl_enabled():
            data["rl_preference"] = self._rl_preferences().to_dict()
            pending = getattr(self, "_rl_pending", None)
            if pending:
                data["rl_pending"] = copy.deepcopy(pending)
        data["capability_schema"] = int(
            getattr(
                self, "capability_schema", CAPABILITY_SCHEMA_VERSION
            )
        )
        data["work_trace_version"] = int(
            getattr(self, "work_trace_version", WORK_TRACE_VERSION)
        )
        data["log"] = list(self.log)
        data["events"] = list(self.events)
        data["narrative"] = list(self.narrative)
        data["rng_state"] = _nested_tuple(self.rng.getstate())
        data["seed"] = self.seed
        for side, faction in self.factions.items():
            state = data.get("factions", {}).get(side)
            if isinstance(state, dict):
                state["raw_assets"] = {
                    str(key): float(value)
                    for key, value in faction.assets.items()
                }
                state["context"] = {
                    str(key): float(value)
                    for key, value in faction.context.items()
                }
                state["baseline_context"] = {
                    str(key): float(value)
                    for key, value in faction.baseline_context.items()
                }
                state["baseline_assets"] = {
                    str(key): float(value)
                    for key, value in faction.baseline_assets.items()
                }
                state["flags"] = dict(faction.flags)
                state["subfactions"] = [
                    {
                        "id": item.id,
                        "share": float(item.share),
                        "assets": {
                            str(key): float(value)
                            for key, value in item.assets.items()
                        },
                    }
                    for item in faction.subfactions
                ]
                state["low_streaks"] = {
                    str(key): int(value)
                    for key, value in faction.low_streaks.items()
                }
                state["organ_state"] = [
                    {
                        "id": organ.id,
                        "integrity": float(organ.integrity),
                        "support": float(organ.support),
                        "scales": {
                            str(key): float(value)
                            for key, value in organ.scales.items()
                        },
                        "interaction_cooldowns": {
                            str(key): int(value)
                            for key, value in (
                                organ.interaction_cooldowns.items()
                            )
                        },
                        "used_turn": int(organ.used_turn),
                    }
                    for organ in faction.organs
                ]
                state["character_state"] = [
                    {
                        "id": str(
                            getattr(character, "campaign_id", "") or ""
                        ),
                        "slots": max(
                            0,
                            int(
                                getattr(character, "campaign_slots", 1)
                            ),
                        ),
                        "post": str(
                            getattr(character, "campaign_post", "") or ""
                        ),
                        "post_id": str(
                            getattr(character, "campaign_post_id", "") or ""
                        ),
                        "organ_id": str(
                            getattr(character, "campaign_organ_id", "") or ""
                        ),
                        "personal_relations": {
                            str(role): str(target)
                            for role, target in _as_mapping(
                                getattr(
                                    character,
                                    "campaign_personal_relations",
                                    {},
                                )
                            ).items()
                            if str(role).strip() and str(target).strip()
                        },
                        "needs": {
                            str(key): float(value)
                            for key, value in character.needs.items()
                        },
                        "personality": {
                            str(key): float(value)
                            for key, value in getattr(
                                character.personality, "values", {}
                            ).items()
                        },
                        "morale": float(character.morale),
                        "force": float(getattr(character, "force", 0.0)),
                        "energy": float(
                            getattr(character, "energy_pool", 0.0)
                        ),
                        "dead": bool(getattr(character, "dead", False)),
                        "rng_state": (
                            _nested_tuple(character.rng.getstate())
                            if getattr(character, "rng", None) is not None
                            else None
                        ),
                        "conditions": {
                            str(key): float(value)
                            for key, value in getattr(
                                getattr(character, "bdi", None),
                                "conditions",
                                {},
                            ).items()
                        },
                        "beliefs": [
                            item.as_dict()
                            for item in getattr(
                                getattr(character, "bdi", None),
                                "beliefs",
                                [],
                            )
                        ],
                        "intentions": [
                            item.as_dict()
                            for item in getattr(
                                getattr(character, "bdi", None),
                                "intentions",
                                [],
                            )
                        ],
                        "divisions": (
                            character.divisions.as_dict()
                            if getattr(
                                character, "divisions", None
                            )
                            is not None
                            else {}
                        ),
                        "cooldowns": {
                            str(key): int(value)
                            for key, value in _as_mapping(
                                getattr(
                                    character, "campaign_cooldowns", {}
                                )
                            ).items()
                        },
                        "goal": dict(
                            _as_mapping(
                                getattr(character, "campaign_goal", {})
                            )
                        ),
                        "agency": dict(
                            _as_mapping(
                                getattr(character, "campaign_agency", {})
                            )
                        ),
                        "mind": str(getattr(character, "mind", "steady")),
                        "last_mind": str(
                            getattr(character, "_last_mind", "steady")
                        ),
                        "panicked": bool(
                            getattr(character, "panicked", False)
                        ),
                        "fanatical": bool(
                            getattr(character, "fanatical", False)
                        ),
                        "panic_timer": int(
                            getattr(character, "panic_timer", 0)
                        ),
                        "fanatic_timer": int(
                            getattr(character, "fanatic_timer", 0)
                        ),
                        "panic_cooldown": int(
                            getattr(character, "panic_cooldown", 0)
                        ),
                        "fanatic_cooldown": int(
                            getattr(character, "fanatic_cooldown", 0)
                        ),
                        "under_fire": float(
                            getattr(character, "under_fire", 0.0)
                        ),
                        "casualties": int(
                            getattr(character, "casualties", 0)
                        ),
                    }
                    for character in faction.characters
                ]
                if faction.organization is not None:
                    state["organization_state"] = (
                        faction.organization.state_dict()
                    )
        return data

    def _load_snapshot_header(self, snapshot):
        if "free_avatar" in snapshot:
            self.free_avatar = bool(snapshot.get("free_avatar"))
        self.capability_schema = max(
            1,
            int(
                _number(
                    snapshot.get("capability_schema"),
                    1,
                )
            ),
        )
        self.work_trace_version = max(
            0,
            int(
                _number(
                    snapshot.get("work_trace_version"),
                    0,
                )
            ),
        )
        saved_ai_model = _as_mapping(snapshot.get("ai_model"))
        if saved_ai_model:
            self.ai_model = _merged_mapping(
                AI_MODEL_DEFAULTS, saved_ai_model
            )
            # Кэши политик зависят от конфига: после загрузки их нужно
            # пересоздать, иначе останется бэкенд/бюджет прежней игры.
            self._npc_policy_obj = None
            self._soar_policy_obj = None
            pool = getattr(self, "_soar_npc_pool_obj", None)
            if pool is not None:
                pool.close()
            self._soar_npc_pool_obj = None
        # Бюджет тика не хранится в сейве: новый ход начинается с нуля.
        self._npc_tick_spent_ms = 0.0
        self._mass_npc_samples = []
        # Эпизоды и сравнение RL — метрики прогона, не состояние.
        self._rl_episodes = []
        self._rl_pending = {
            str(key): copy.deepcopy(value)
            for key, value in _as_mapping(
                snapshot.get("rl_pending")
            ).items()
            if isinstance(value, dict)
        }
        self._rl_comparison = None
        # Выученные RL-предпочтения и незакрытый ход — состояние: от них
        # зависит выбор и награда на следующем ходу.
        self._rl_preference_table = None
        saved_preference = _as_mapping(snapshot.get("rl_preference"))
        if saved_preference:
            from .cognition.soar_rl import RlPreference

            self._rl_preference_table = RlPreference.from_dict(
                saved_preference
            )
        self.turn = int(_number(snapshot.get("turn"), self.turn))
        saved_actor = _as_mapping(snapshot.get("avatar_actor"))
        if saved_actor and getattr(self, "avatar_actor", None) is not None:
            self.avatar_actor.load_state_dict(saved_actor)
            self._avatar_budget_turn = int(self.turn)
        saved_max = snapshot.get("cycle_limit")
        if saved_max is None:
            saved_max = snapshot.get("max_turns")
        if saved_max is None:
            self.cycle_limit = None
        else:
            value = int(_number(saved_max, 0))
            self.cycle_limit = value if value > 0 else None
        self._turn_active = bool(
            snapshot.get("turn_active", self._turn_active)
        )
        self.elapsed = max(
            0.0, _number(snapshot.get("elapsed"), self.elapsed)
        )
        self._ai_progress = max(
            0.0, _number(snapshot.get("ai_progress"), self._ai_progress)
        )
        self._round_progress = max(
            0.0,
            _number(snapshot.get("round_progress"), self._round_progress),
        )

    def _load_snapshot_processes(self, snapshot):
        saved_process = _as_mapping(snapshot.get("action_process"))
        if saved_process:
            self.action_process.update(
                {str(key): value for key, value in saved_process.items()}
            )
        self.character_slots = max(
            1,
            int(
                _number(
                    snapshot.get("character_slots"),
                    _number(
                        self.action_process.get("character_slots"),
                        self.character_slots,
                    ),
                )
            ),
        )
        self.processes = [
            dict(record)
            for record in (snapshot.get("processes") or ())
            if isinstance(record, Mapping) and record.get("id")
        ]
        self._process_seq = max(
            int(
                _number(
                    snapshot.get("process_seq"),
                    self._process_seq,
                )
            ),
            len(self.processes),
        )
        for record in self.processes:
            if "remaining" not in record:
                record["remaining"] = _number(
                    record.get("duration"), 0.0
                )
            if "finish_at" not in record:
                record["finish_at"] = float(self.elapsed) + _number(
                    record.get("remaining"), 0.0
                )
        for index, record in enumerate(self.processes, 1):
            if record.get("seq") is None:
                tail = str(record.get("id") or "").rsplit("-", 1)[-1]
                try:
                    record["seq"] = int(tail)
                except (TypeError, ValueError):
                    record["seq"] = index
            self._process_seq = max(
                self._process_seq, int(_number(record.get("seq"), 0))
            )
        # Старые сейвы не знали исполнителя: активный процесс получает
        # первого свободного персонажа стороны, чтобы личные слоты
        # оставались согласованными. Если свободных нет — процесс
        # остаётся «штабным» и учитывается в общем счёте.
        pick = getattr(self, "_pick_executor", None)
        if callable(pick):
            for record in self.processes:
                if record.get("status") != "active":
                    continue
                if str(record.get("executor_id") or ""):
                    continue
                executor = pick(
                    record.get("side"), {}, allow_player=True
                )
                if executor is not None:
                    record["executor_id"] = str(
                        getattr(executor, "campaign_id", "") or ""
                    )
                    record["executor_name"] = str(
                        getattr(executor, "name", "") or ""
                    )

    def _load_snapshot_state(self, snapshot):
        saved_speed = max(1, int(_number(snapshot.get("speed"), self.speed)))
        allowed_speeds = [
            level for level in self.speed_levels if level >= saved_speed
        ]
        self.speed = (
            allowed_speeds[0]
            if allowed_speeds
            else self.speed_levels[-1]
        )
        self.score_streak = max(
            0, int(_number(snapshot.get("score_streak"), self.score_streak))
        )
        self.score_streak_side = snapshot.get(
            "score_streak_side", self.score_streak_side
        )
        saved_recent = snapshot.get("score_recent")
        self.score_recent = (
            [
                float(value)
                for value in saved_recent
                if isinstance(value, (int, float))
            ]
            if isinstance(saved_recent, list)
            else []
        )
        saved_grace = _as_mapping(snapshot.get("need_grace"))
        self.need_grace = {
            str(key): _number(value, 0.0)
            for key, value in saved_grace.items()
        }
        saved_hold = snapshot.get("need_hold")
        self.need_hold = {
            str(item)
            for item in (saved_hold if isinstance(saved_hold, list) else ())
            if isinstance(item, str)
        }
        self.outcome = snapshot.get("outcome")
        self.finished = bool(snapshot.get("finished", False))
        try:
            restored = avatar_from_snapshot(snapshot, fallback_data=self.data)
        except AvatarError as exc:
            logger.warning("Аватар из снимка не восстановлен: %s", exc)
        else:
            if "avatar" in snapshot:
                self.avatar = restored
        self._restore_machines(snapshot.get("machines"))
        rng_state = snapshot.get("rng_state")
        if rng_state:
            try:
                self.rng.setstate(_nested_tuple(rng_state))
            except (TypeError, ValueError):
                logger.warning(
                    "Состояние ГСЧ кампании автоматов не восстановлено"
                )

    def _load_snapshot_factions(self, snapshot):
        for side, state in _as_mapping(snapshot.get("factions")).items():
            faction = self.faction(side)
            if faction is None:
                continue
            self._restore_faction(faction, state)

    def _restore_faction(self, faction, state):
        self._restore_faction_basics(faction, state)
        self._restore_faction_organs(faction, state)
        self._restore_faction_characters(faction, state)
        if faction.organization is not None:
            faction.organization.load_state_dict(
                _as_mapping(state.get("organization_state"))
            )

    def _restore_faction_basics(self, faction, state):
        saved_context = _as_mapping(state.get("context"))
        if saved_context:
            faction.context = {
                str(key): _clamp(
                    value, CONTEXT_MIN, CONTEXT_MAX
                )
                for key, value in saved_context.items()
            }
        else:
            # Старый сейв: раньше активы были независимыми. Для
            # совместимости подбираем контекст под сохранённые
            # значения, но не создаём отдельный кошелёк.
            for key in asset_keys(faction):
                faction.context.setdefault(str(key), 0.5)
            for key, value in _as_mapping(
                state.get("raw_assets") or state.get("assets")
            ).items():
                faction.set_asset(key, value)
        faction.baseline_context = {
            str(key): _clamp(
                value, CONTEXT_MIN, CONTEXT_MAX
            )
            for key, value in _as_mapping(
                state.get("baseline_context")
            ).items()
        } or dict(faction.context)
        faction.baseline_assets = {
            str(key): _clamp(value)
            for key, value in _as_mapping(
                state.get("baseline_assets")
            ).items()
        }
        faction.flags = dict(_as_mapping(state.get("flags")))
        for saved_sub in state.get("subfactions") or ():
            if not isinstance(saved_sub, Mapping):
                continue
            sub = faction.subfaction(saved_sub.get("id"))
            if sub is None:
                continue
            sub.share = _clamp(
                saved_sub.get("share", sub.share)
            )
            sub.assets = {
                str(key): _clamp(value)
                for key, value in _as_mapping(
                    saved_sub.get("assets")
                ).items()
            }
        faction.cooldowns = {
            str(key): int(_number(value))
            for key, value in _as_mapping(state.get("cooldowns")).items()
        }
        faction.action_uses = {
            str(key): max(0, int(_number(value)))
            for key, value in _as_mapping(
                state.get("action_uses")
            ).items()
        }
        faction.dissolved = bool(state.get("dissolved", False))
        faction.low_streaks = {
            str(key): int(_number(value))
            for key, value in _as_mapping(
                state.get("low_streaks")
            ).items()
        }
        faction.organization_snapshot = dict(
            _as_mapping(state.get("organization"))
        )
        faction.order_cooldowns = {
            str(key): int(_number(value))
            for key, value in _as_mapping(
                state.get("order_cooldowns")
            ).items()
        }
        faction.last_order_turn = max(
            0, int(_number(state.get("last_order_turn"), 0))
        )
        faction.last_order = dict(
            _as_mapping(state.get("last_order"))
        )

    def _restore_faction_organs(self, faction, state):
        saved_organs = {
            str(item.get("id")): item
            for item in (state.get("organ_state") or ())
            if isinstance(item, Mapping) and item.get("id")
        }
        for organ in faction.organs:
            saved = saved_organs.get(str(organ.id))
            if not saved:
                continue
            organ.integrity = _clamp(
                _number(saved.get("integrity"), organ.integrity)
            )
            organ.support = _clamp(
                _number(saved.get("support"), organ.support),
                0.0,
                0.5,
            )
            for key, value in _as_mapping(
                saved.get("scales")
            ).items():
                organ.scales[str(key)] = _clamp(
                    _number(value, organ.scales.get(str(key), 0.0))
                )
            organ.interaction_cooldowns = {
                str(key): int(_number(value))
                for key, value in _as_mapping(
                    saved.get("interaction_cooldowns")
                ).items()
            }
            organ.used_turn = int(
                _number(saved.get("used_turn"), organ.used_turn)
            )

    def _restore_faction_characters(self, faction, state):
        saved_characters = {
            str(item.get("id")): item
            for item in (state.get("character_state") or ())
            if isinstance(item, Mapping) and item.get("id")
        }
        for character in faction.characters:
            saved = saved_characters.get(
                str(getattr(character, "campaign_id", ""))
            )
            if not saved:
                continue
            self._restore_character(character, saved)

    def _restore_character(self, character, saved):
        self._restore_character_posting(character, saved)
        self._restore_character_bdi(character, saved)
        self._restore_character_state(character, saved)

    def _restore_character_posting(self, character, saved):
        # Пост и орган — состояние, а не только стартовые данные:
        # перевод персонала обязан переживать сохранение.
        if saved.get("slots") is not None:
            character.campaign_slots = max(
                0,
                int(
                    _number(
                        saved.get("slots"),
                        getattr(
                            character, "campaign_slots", 1
                        ),
                    )
                ),
            )
        if saved.get("post") is not None:
            character.campaign_post = str(
                saved.get("post") or ""
            )
        if "post_id" in saved:
            character.campaign_post_id = str(
                saved.get("post_id") or ""
            )
        if saved.get("organ_id") is not None:
            character.campaign_organ_id = str(
                saved.get("organ_id") or ""
            )
        for key, value in _as_mapping(saved.get("needs")).items():
            if key in character.needs:
                character.needs[key] = _clamp(value)
        values = getattr(character.personality, "values", {})
        for key, value in _as_mapping(
            saved.get("personality")
        ).items():
            if key in values:
                values[key] = _clamp(value)
        divisions = _as_mapping(saved.get("divisions"))
        if (
            divisions
            and getattr(character, "divisions", None) is not None
        ):
            try:
                character.divisions.update(divisions)
            except (AttributeError, TypeError, ValueError) as exc:
                logger.warning("Деления не восстановлены: %s", exc)

    def _restore_character_bdi(self, character, saved):
        bdi = getattr(character, "bdi", None)
        if bdi is not None:
            for key, value in _as_mapping(
                saved.get("conditions")
            ).items():
                if key in bdi.conditions:
                    bdi.conditions[key] = max(
                        0.0, _number(value, bdi.conditions[key])
                    )
            if saved.get("beliefs") is not None:
                try:
                    bdi.beliefs = [
                        bdi.config.validate_belief(
                            Belief.from_data(item)
                        )
                        for item in saved["beliefs"]
                    ]
                except (
                    AttributeError,
                    KeyError,
                    TypeError,
                    ValueError,
                ) as exc:
                    logger.warning("Убеждения не восстановлены: %s", exc)
            if saved.get("intentions") is not None:
                try:
                    character.intentions = list(
                        saved["intentions"]
                    )
                except (TypeError, ValueError) as exc:
                    logger.warning("Намерения не восстановлены: %s", exc)

    def _restore_character_state(self, character, saved):
        if saved.get("force") is not None:
            character.force = max(
                0.0, _number(saved.get("force"), character.force)
            )
        if saved.get("energy") is not None:
            character.energy_pool = max(
                0.0,
                _number(
                    saved.get("energy"), character.energy_pool
                ),
            )
        if saved.get("dead") is not None:
            character.dead = bool(saved.get("dead"))
        rng_state = saved.get("rng_state")
        if rng_state and getattr(character, "rng", None) is not None:
            try:
                character.rng.setstate(_nested_tuple(rng_state))
            except (TypeError, ValueError):
                pass
        character.morale = max(
            0.0,
            min(
                100.0,
                _number(
                    saved.get("morale"), character.morale
                ),
            ),
        )
        character.campaign_cooldowns = {
            str(key): int(_number(value))
            for key, value in _as_mapping(
                saved.get("cooldowns")
            ).items()
        }
        if isinstance(saved.get("goal"), Mapping):
            character.campaign_goal = dict(saved["goal"])
        if isinstance(saved.get("agency"), Mapping):
            character.campaign_agency = dict(saved["agency"])
        if isinstance(
            saved.get("personal_relations"), Mapping
        ):
            character.campaign_personal_relations = {
                str(role): str(target)
                for role, target in saved[
                    "personal_relations"
                ].items()
                if str(role).strip() and str(target).strip()
            }
        if "mind" in saved:
            character.mind = str(
                saved.get("mind") or "steady"
            )
        if "last_mind" in saved:
            character._last_mind = str(
                saved.get("last_mind") or "steady"
            )
        if "panicked" in saved:
            character.panicked = bool(saved.get("panicked"))
        if "fanatical" in saved:
            character.fanatical = bool(saved.get("fanatical"))
        if "panic_timer" in saved:
            character.panic_timer = max(
                0, int(_number(saved.get("panic_timer"), 0))
            )
        if "fanatic_timer" in saved:
            character.fanatic_timer = max(
                0, int(_number(saved.get("fanatic_timer"), 0))
            )
        if "panic_cooldown" in saved:
            character.panic_cooldown = max(
                0, int(_number(saved.get("panic_cooldown"), 0))
            )
        if "fanatic_cooldown" in saved:
            character.fanatic_cooldown = max(
                0, int(_number(saved.get("fanatic_cooldown"), 0))
            )
        if "under_fire" in saved:
            character.under_fire = max(
                0.0, _number(saved.get("under_fire"), 0.0)
            )
        if "casualties" in saved:
            character.casualties = max(
                0, int(_number(saved.get("casualties"), 0))
            )
        try:
            character.desires = character.weighted_urgency()
        except (
            AttributeError,
            KeyError,
            TypeError,
            ValueError,
            ZeroDivisionError,
        ) as exc:
            logger.warning("Желания не пересчитаны: %s", exc)

    def _load_snapshot_logs(self, snapshot):
        self.events = list(snapshot.get("events") or [])
        self.story_events = list(snapshot.get("story_events") or [])
        self.narrative = list(snapshot.get("narrative") or [])
        self.briefing_seen = bool(snapshot.get("briefing_seen", False))
        self.log = list(snapshot.get("log") or [])
        # Старый сейв без ``obligations`` очищает стартовые обязательства:
        # снимок — источник истины, а не пресет.
        self.obligations = ObligationLedger()
        self.obligations.load(snapshot.get("obligations") or ())
        self.relations = RelationStore.from_config(
            _relation_model(self.data)
        ).load(snapshot.get("relations") or {})
        self.dispatch.load(snapshot.get("dispatch") or {})
        saved_intel = snapshot.get("intel")
        if saved_intel:
            self.intel = IntelBook.from_dict(
                saved_intel,
                graph=self.world_map,
                labels=self.map_labels,
                aliases=self.map_aliases,
            )
        else:
            # Старый снимок: карта начинается с известного игрока и
            # догоняет уже видимые новости.
            self.intel = IntelBook(
                self.player_side,
                graph=self.world_map,
                labels=self.map_labels,
                aliases=self.map_aliases,
            )
            self.refresh_intel()
            self._seed_intel()

    def _load_snapshot_finalize(self):
        for faction in self.factions.values():
            faction.relations = self.relations
            self._init_character_agency(faction)
        if self.outcome:
            self.finished = True
        self._sync_avatar_state()

    def load_snapshot(self, snapshot):
        snapshot = _as_mapping(snapshot)
        if not snapshot:
            return
        snapshot = migrate_snapshot(snapshot)
        self._load_snapshot_header(snapshot)
        self._load_snapshot_processes(snapshot)
        self._load_snapshot_state(snapshot)
        self._load_snapshot_factions(snapshot)
        self._load_snapshot_logs(snapshot)
        self._load_snapshot_finalize()

    def audit(self):
        anomalies = []
        seen = set()
        for side, faction in self.factions.items():
            for key, value in faction.assets.items():
                token = (side, key)
                if not math.isfinite(_number(value)):
                    anomalies.append("%s/%s: не конечное значение" % token)
                if not 0.0 <= _number(value) <= 1.0:
                    anomalies.append(
                        "%s/%s: %.6f вне диапазона [0,1]"
                        % (side, key, _number(value))
                    )
                seen.add(token)
            organ_ids = set()
            for organ in faction.organs:
                if organ.id in organ_ids:
                    anomalies.append(
                        "%s: орган %s повторяется" % (side, organ.id)
                    )
                organ_ids.add(organ.id)
                if not 0.0 <= _number(organ.integrity) <= 1.0:
                    anomalies.append(
                        "%s/%s: целостность %.6f вне [0,1]"
                        % (side, organ.id, _number(organ.integrity))
                    )
            anomalies.extend(
                "%s: %s" % (side, problem)
                for problem in validate_organ_network(faction.organs)
            )
            snapshot = faction.organization_snapshot
            if snapshot:
                active = int(_number(snapshot.get("active_count"), 0))
                initial = int(_number(snapshot.get("initial_count"), 0))
                if active > initial:
                    anomalies.append(
                        "%s: активных %d больше исходных %d"
                        % (side, active, initial)
                    )
                willing = _number(snapshot.get("willing_share"), 0.0)
                if not 0.0 <= willing <= 1.0:
                    anomalies.append(
                        "%s: willing_share %.6f вне [0,1]" % (side, willing)
                    )
            if faction.dissolved and not snapshot.get("active", True):
                continue
        for item in self.log:
            if item.get("ok") and not (
                0.0 <= _number(item.get("chance"), 0.0) <= 1.0
            ):
                anomalies.append(
                    "работа %s: шанс %.6f вне [0,1]"
                    % (item.get("action_id"), _number(item.get("chance")))
                )
        return anomalies

    to_dict = snapshot
