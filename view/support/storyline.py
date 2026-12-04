import os
import re
from collections.abc import Mapping

from .config_loader import load_json
from .log_journal import get_logger

_VARIABLE_TOKEN = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")

STORYLINES_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__), "..", "..", "configs", "storylines"
    )
)

logger = get_logger("core.storyline")


def _storyline_tags(value):
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(str(item) for item in value if str(item))


def list_storylines(directory=None, tags=None):
    """Список сюжетов; ``tags`` фильтрует по ``storyline_tags``.

    Если ни один сюжет не совпал по тегам, возвращается полный список:
    выбор сюжета не должен становиться пустым из-за новой роли или
    опечатки в теге.
    """
    root = os.path.abspath(directory or STORYLINES_DIR)
    storylines = []
    if not os.path.isdir(root):
        logger.warning("Директория сюжетов не найдена: %s", root)
        return storylines
    for f in sorted(os.listdir(root)):
        if not f.endswith(".json"):
            continue
        stem = os.path.splitext(f)[0]
        if stem.endswith("_char") or stem.endswith("_scenes"):
            continue
        path = os.path.join(root, f)
        data = load_json(path, None)
        if data is None:
            continue
        storylines.append(
            {
                "storyline_id": data.get("storyline_id", stem),
                "title": data.get("title", stem),
                "description": data.get("description", ""),
                "tags": list(_storyline_tags(data.get("storyline_tags"))),
            }
        )
    wanted = set(_storyline_tags(tags))
    if wanted:
        matched = [
            entry
            for entry in storylines
            if wanted.intersection(entry["tags"])
        ]
        if matched:
            storylines = sorted(
                matched,
                key=lambda entry: -len(
                    wanted.intersection(entry["tags"])
                ),
            )
        else:
            logger.info(
                "list_storylines: нет сюжетов по тегам %s, "
                "показан полный список",
                ", ".join(sorted(wanted)),
            )
    logger.info("list_storylines: найдено сюжетов: %d", len(storylines))
    return storylines


#: Старые сейвы ссылались на отдельный свободный сюжет; файл переименован
#: в обычный сюжет кампании с режимом ``free``.
_STORYLINE_ALIASES = {"free_life": "agora_campaign"}


def load_storyline(storyline_id, directory=None):
    storyline_id = _STORYLINE_ALIASES.get(str(storyline_id), str(storyline_id))
    root = os.path.abspath(directory or STORYLINES_DIR)
    main_path = os.path.join(root, f"{storyline_id}.json")
    main_data = load_json(main_path, None)
    if main_data is None:
        logger.warning(
            "load_storyline: основной файл не найден: %s", main_path
        )
        return None
    char_id = main_data.get("character_creation")
    char_data = {}
    if char_id:
        char_path = os.path.join(root, f"{char_id}.json")
        char_data = load_json(char_path, {}) or {}
    scenes_id = main_data.get("scenes")
    if isinstance(scenes_id, list):
        scenes_data = {"sequence": list(scenes_id)}
    elif scenes_id:
        scenes_path = os.path.join(root, f"{scenes_id}.json")
        scenes_data = load_json(scenes_path, {}) or {}
    else:
        scenes_data = {}
    logger.info(
        "load_storyline: '%s' загружен, шагов персонажа: %d, сцен: %d",
        storyline_id,
        len(char_data.get("steps", [])),
        len(scenes_data.get("sequence", [])),
    )
    return {
        "storyline_id": storyline_id,
        "title": main_data.get("title", storyline_id),
        "description": main_data.get("description", ""),
        "storyline_tags": list(
            _storyline_tags(main_data.get("storyline_tags"))
        ),
        "mode": str(main_data.get("mode") or "").strip().lower(),
        "campaign_template": main_data.get("campaign_template", ""),
        "strategy_path": main_data.get("strategy_path", ""),
        "world_path": main_data.get("world_path", ""),
        "biography_path": main_data.get("biography_path", ""),
        "campaign_seed": main_data.get("campaign_seed", 7),
        "identity_editor": bool(main_data.get("identity_editor", False)),
        "sandbox": bool(main_data.get("sandbox", False)),
        # ``None`` means the storyline does not override the world's mode.
        "realtime": (
            bool(main_data["realtime"])
            if "realtime" in main_data
            else None
        ),
        "character_creation": char_data,
        "free_start": main_data.get("free_start") or {},
        "scenes": scenes_data.get("sequence", []),
        "win_conditions": main_data.get("win_conditions", []),
        "lose_conditions": main_data.get("lose_conditions", []),
        "win_scene": main_data.get("win_scene", {}),
        "lose_scene": main_data.get("lose_scene", {}),
        "arc": main_data.get("arc", {}),
    }


#: Реестр условий: точный ``type`` → обработчик.
#: Обработчик получает ``(condition, state, storyline_state)`` и
#: возвращает истинность. Новый тип не требует правки if/elif.
CONDITION_HANDLERS = {}


def register_condition_type(type_name, handler):
    """Зарегистрировать условие сюжета."""
    name = str(type_name or "").strip()
    if not name or not callable(handler):
        raise ValueError("некорректный обработчик условия: %r" % (name,))
    CONDITION_HANDLERS[name] = handler
    return handler


def check_storyline_condition(condition, state, storyline_state):
    if not condition:
        return False
    t = condition.get("type", "")
    handler = CONDITION_HANDLERS.get(t)
    if handler is not None:
        result = bool(handler(condition, state, storyline_state))
    elif t == "all_of":
        result = all(
            check_storyline_condition(c, state, storyline_state)
            for c in condition.get("conditions", [])
        )
    elif t == "any_of":
        result = any(
            check_storyline_condition(c, state, storyline_state)
            for c in condition.get("conditions", [])
        )
    elif t.startswith("world_"):
        snapshot = storyline_state.get("world") or {}
        player = snapshot.get("player") or {}
        resources = player.get("resources") or {}
        if t == "world_outcome":
            result = snapshot.get("outcome") == condition.get("value")
        elif t == "world_day_above":
            result = int(snapshot.get("day", 1)) > int(
                condition.get("value", 0)
            )
        elif t == "world_day_at_least":
            result = int(snapshot.get("day", 1)) >= int(
                condition.get("value", 0)
            )
        elif t == "world_standing_at_least":
            result = float(resources.get("standing", 0.0)) >= float(
                condition.get("value", 0.0)
            )
        elif t in (
            "world_node_stat_at_least",
            "world_node_stat_at_most",
        ):
            node_id = str(condition.get("node") or "")
            stat = str(condition.get("stat") or "")
            nodes = snapshot.get("nodes") or {}
            value = float(
                ((nodes.get(node_id) or {}).get("stats") or {}).get(stat, 0.0)
            )
            threshold = float(condition.get("value", 0.0))
            if t == "world_node_stat_at_least":
                result = value >= threshold
            else:
                result = value <= threshold
        else:
            result = False
    elif t.startswith("strategy_"):
        snapshot = storyline_state.get("strategy") or {}
        resources = snapshot.get("resources") or {}
        if t in (
            "strategy_metric_at_least",
            "strategy_metric_at_most",
        ):
            metric = str(condition.get("metric") or "")
            value = float(resources.get(metric, 0.0))
            threshold = float(condition.get("value", 0.0))
            if t == "strategy_metric_at_least":
                result = value >= threshold
            else:
                result = value <= threshold
        elif t == "strategy_day_above":
            day = int(snapshot.get("day", 1))
            result = day > int(condition.get("value", 0))
        elif t == "strategy_outcome":
            result = snapshot.get("outcome") == condition.get("value")
        else:
            result = False
    elif t.startswith("automata_"):
        snapshot = storyline_state.get("automata") or {}
        factions = snapshot.get("factions") or {}
        if t == "automata_outcome":
            result = snapshot.get("outcome") == condition.get("value")
        elif t == "automata_turn_at_least":
            result = int(snapshot.get("turn", 0)) >= int(
                condition.get("value", 0)
            )
        elif t in (
            "automata_asset_at_least",
            "automata_asset_at_most",
        ):
            side = str(condition.get("side") or "")
            asset = str(condition.get("asset") or "")
            value = float(
                ((factions.get(side) or {}).get("assets") or {}).get(
                    asset, 0.0
                )
            )
            threshold = float(condition.get("value", 0.0))
            if t == "automata_asset_at_least":
                result = value >= threshold
            else:
                result = value <= threshold
        elif t == "automata_faction_dissolved":
            side = str(condition.get("side") or "")
            result = bool(
                (factions.get(side) or {}).get("dissolved", False)
            )
        else:
            result = False
    else:
        result = False
    logger.debug("check_storyline_condition: тип=%s, результат=%s", t, result)
    return result


class StorylineInterpreter:

    def __init__(self, app, storyline):
        self.app = app
        self.storyline = storyline
        self.current_scene_index = 0
        self.variables = {}
        self.state = {}
        self.finished = False
        logger.info(
            "StorylineInterpreter: инициализирован сюжет '%s', сцен: %d",
            storyline.get("storyline_id"),
            len(storyline.get("scenes", [])),
        )

    def get_current_scene(self):
        scenes = self.storyline.get("scenes", [])
        if self.current_scene_index >= len(scenes):
            logger.debug("get_current_scene: последовательность исчерпана")
            return None
        scene = scenes[self.current_scene_index]
        logger.debug(
            "get_current_scene: индекс=%d, тип=%s",
            self.current_scene_index,
            scene.get("type"),
        )
        return scene

    def advance(self):
        self.current_scene_index += 1
        logger.info(
            "advance: индекс сцены теперь %d", self.current_scene_index
        )

    def take_triggered_beat(self):
        """Вернуть первый сработавший beat арки и отметить его.

        Beat — данные: ``id``, ``when``, ``scene`` и ``once``. Проверка
        условий общая: те же ``check_storyline_condition``, что и у
        win/lose-условий. ``once`` по умолчанию истинно, поэтому сцена не
        повторяется после сохранения: отметка лежит в ``state`` и попадает
        в снимок сюжета.
        """

        arc = self.storyline.get("arc") or {}
        beats = arc.get("beats") if isinstance(arc, Mapping) else None
        if not isinstance(beats, (list, tuple)):
            return None
        fired = {
            str(item)
            for item in (self.state.get("beats") or ())
            if str(item)
        }
        for beat in beats:
            if not isinstance(beat, Mapping):
                continue
            beat_id = str(beat.get("id") or "")
            once = bool(beat.get("once", True))
            if once and beat_id in fired:
                logger.debug("beat уже сыгран: %s", beat_id)
                continue
            conditions = beat.get("when") or []
            if not isinstance(conditions, (list, tuple)):
                conditions = [conditions]
            conditions = [
                item for item in conditions if isinstance(item, Mapping)
            ]
            if conditions and not all(
                check_storyline_condition(
                    condition,
                    self._state(),
                    self.state,
                )
                for condition in conditions
            ):
                continue
            if beat_id:
                fired.add(beat_id)
                self.state["beats"] = sorted(fired)
            logger.info("beat сработал: %s", beat_id or "<без id>")
            return self.resolve_variant(dict(beat))
        return None

    def arc_goal(self):
        """Нарративная цель арки из данных, если она объявлена."""
        arc = self.storyline.get("arc") or {}
        if not isinstance(arc, Mapping):
            return {}
        goal = arc.get("goal") or {}
        return dict(goal) if isinstance(goal, Mapping) else {}

    def set_variable(self, key, value):
        self.variables[key] = value
        logger.debug("set_variable: %s = %r", key, value)

    def get_variable(self, key, default=None):
        return self.variables.get(key, default)

    def interpolate(self, text):
        if not isinstance(text, str):
            return text

        def replace(match):
            key = match.group(1)
            if key not in self.variables:
                return match.group(0)
            value = self.variables[key]
            if value is None:
                return ""
            if isinstance(value, (list, tuple)):
                return ", ".join(str(item) for item in value)
            return str(value)

        return _VARIABLE_TOKEN.sub(replace, text)

    def _interpolate_value(self, value):
        if isinstance(value, str):
            return self.interpolate(value)
        if isinstance(value, list):
            return [self._interpolate_value(item) for item in value]
        if isinstance(value, tuple):
            return tuple(self._interpolate_value(item) for item in value)
        if isinstance(value, dict):
            return {
                key: self._interpolate_value(item)
                for key, item in value.items()
            }
        return value

    def resolve_variant(self, scene):
        variant_by = scene.get("variant_by")
        if variant_by is None:
            return self._interpolate_value(scene)
        variants = scene.get("variants", {})
        value = self.variables.get(variant_by)
        if value is not None and value in variants:
            resolved = variants[value]
            if isinstance(resolved, dict):
                logger.debug("resolve_variant: выбран вариант '%s'", value)
                merged = dict(scene)
                merged.update(resolved)
                return self._interpolate_value(merged)
        logger.debug("resolve_variant: вариант не применён")
        return self._interpolate_value(scene)

    def _state(self):
        engine = getattr(self.app, "engine", None)
        return getattr(engine, "state", None)

    def check_win_conditions(self):
        conditions = self.storyline.get("win_conditions", [])
        if not conditions:
            return False
        result = all(
            check_storyline_condition(
                c,
                self._state(),
                self.state,
            )
            for c in conditions
        )
        logger.info("check_win_conditions: результат=%s", result)
        return result

    def check_lose_conditions(self):
        conditions = self.storyline.get("lose_conditions", [])
        if not conditions:
            return False
        result = any(
            check_storyline_condition(
                c,
                self._state(),
                self.state,
            )
            for c in conditions
        )
        logger.info("check_lose_conditions: результат=%s", result)
        return result

    def get_save_snapshot(self):
        logger.debug(
            "get_save_snapshot: индекс сцены=%d", self.current_scene_index
        )
        return {
            "storyline_id": self.storyline.get("storyline_id"),
            "current_scene_index": self.current_scene_index,
            "variables": dict(self.variables),
            "state": dict(self.state),
            "finished": self.finished,
        }

    def load_from_snapshot(self, snapshot):
        if not snapshot:
            logger.debug(
                "load_from_snapshot: пустой снимок, состояние не изменено"
            )
            return
        self.current_scene_index = int(snapshot.get("current_scene_index", 0))
        self.variables = dict(snapshot.get("variables", {}))
        self.state = dict(snapshot.get("state", {}))
        self.finished = bool(snapshot.get("finished", False))
        logger.info(
            "load_from_snapshot: сюжет '%s', индекс сцены=%d, finished=%s",
            snapshot.get("storyline_id"),
            self.current_scene_index,
            self.finished,
        )
