import json
import os
import time
from pathlib import Path

from .log_journal import get_logger
from .paths import saves_dir

logger = get_logger("view.save")
ROOT = Path(__file__).resolve().parents[2]
SAVES_DIR = saves_dir()
SAVE_VERSION = 4
CAPABILITY_SCHEMA_VERSION = 2
WORK_TRACE_VERSION = 1


def _migrate_v1_to_v2(data):
    """Миграция 1 → 2: стратегии узлов и долгосрочные планы среды.

    Оба поля необязательны и при отсутствии означают «поведение прежних
    версий». Поэтому миграция не переписывает кампанию, а только создаёт
    контейнеры, в которые движок (`Core41WorldEngine`/`WorldEngine`) и
    среда положат состояние при следующем сохранении.
    """
    campaign = data.get("campaign")
    if not isinstance(campaign, dict):
        campaign = {}
    campaign.setdefault("node_strategy_state", {})
    campaign.setdefault("environment_plan", {})
    data["campaign"] = campaign
    return data


def _migrate_v2_to_v3(data):
    """Миграция 2 → 3: память диалога партии.

    Память необязательна: старые сейвы получают пустой контейнер, а
    новая игра начинает разговор с чистого листа. Память привязана к
    сейву, поэтому чужие партии её не видят.
    """
    dialogue = data.get("dialogue")
    if not isinstance(dialogue, dict):
        dialogue = {}
    data["dialogue"] = dialogue
    return data


def _migrate_v3_to_v4(data):
    """Миграция 3 → 4: capability v2 и trace работы.

    Снимок кампании автоматов получает версии схемы
    (``CAPABILITY_SCHEMA_VERSION``, ``WORK_TRACE_VERSION``). Старые
    записи ``actions``/``log``/``events`` остаются как есть:
    ``AutomataCampaign.load_snapshot`` умеет открывать снимок без
    ``capability_id`` и без ``trace`` в логе. Другие режимы (стратегия,
    мир) контейнер не получают — их поля не затронуты.
    """
    campaign = data.get("campaign")
    if not isinstance(campaign, dict):
        campaign = {}
    automata = campaign.get("automata")
    if isinstance(automata, dict):
        automata.setdefault(
            "capability_schema", CAPABILITY_SCHEMA_VERSION
        )
        automata.setdefault("work_trace_version", WORK_TRACE_VERSION)
        campaign["automata"] = automata
    data["campaign"] = campaign
    return data


def _ensure_containers(data):
    """Гарантировать контейнеры текущей версии даже у свежего сейва."""
    campaign = data.get("campaign")
    if not isinstance(campaign, dict):
        campaign = {}
    campaign.setdefault("node_strategy_state", {})
    campaign.setdefault("environment_plan", {})
    automata = campaign.get("automata")
    if isinstance(automata, dict):
        automata.setdefault(
            "capability_schema", CAPABILITY_SCHEMA_VERSION
        )
        automata.setdefault("work_trace_version", WORK_TRACE_VERSION)
        campaign["automata"] = automata
    data["campaign"] = campaign
    if not isinstance(data.get("dialogue"), dict):
        data["dialogue"] = {}
    return data


MIGRATIONS = {
    1: _migrate_v1_to_v2,
    2: _migrate_v2_to_v3,
    3: _migrate_v3_to_v4,
}

COMPATIBLE_MODES = ("automata", "strategy", "world")


def save_is_compatible(data):
    """Подходит ли сохранение текущим кампаниям, а не легаси-RTS.

    «Продолжить» должно возвращать в автоматы, стратегию или мир. Старые
    военные снимки без этих веток не открываются: иначе игрок попадает
    на устаревшую карту «Долина-1».
    """
    if not isinstance(data, dict):
        return False
    campaign = data.get("campaign")
    if isinstance(campaign, dict) and campaign.get("automata") is not None:
        return True
    storyline = data.get("storyline")
    state = (
        storyline.get("state")
        if isinstance(storyline, dict)
        else None
    )
    if isinstance(state, dict) and (
        state.get("strategy") is not None
        or state.get("world") is not None
    ):
        return True
    preset = data.get("campaign_preset")
    scenario = (
        preset.get("scenario")
        if isinstance(preset, dict)
        else None
    )
    if isinstance(scenario, dict):
        mode = str(scenario.get("mode") or "")
        if mode in COMPATIBLE_MODES:
            return True
    return False


def migrate_save(data):
    """Привести сохранение к текущей версии, не теряя старые поля.

    Неизвестная будущая версия не ломает загрузку: снимок возвращается
    как есть, а предупреждение попадает в лог. Это позволяет откатиться
    на старую сборку без потери файла.
    """
    if not isinstance(data, dict):
        return None
    version = data.get("version")
    try:
        version = int(version) if version is not None else 1
    except (TypeError, ValueError):
        version = 1
    if version > SAVE_VERSION:
        logger.warning(
            "Сохранение новее этой сборки: %s > %s",
            version,
            SAVE_VERSION,
        )
        return data
    guarded = 0
    while version < SAVE_VERSION and guarded < 16:
        migrate = MIGRATIONS.get(version)
        if migrate is None:
            break
        data = migrate(data)
        version += 1
        guarded += 1
    data["version"] = SAVE_VERSION
    return _ensure_containers(data)


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _safe_slot(slot_name):
    name = Path(str(slot_name)).name.strip()
    if not name:
        raise ValueError("пустое имя сохранения")
    if not name.endswith(".json"):
        name += ".json"
    return name


def _ensure_dir():
    SAVES_DIR.mkdir(parents=True, exist_ok=True)


def _path(slot_name):
    return SAVES_DIR / _safe_slot(slot_name)


def _jsonable(value):
    if value is None:
        return None
    if hasattr(value, "as_dict"):
        return value.as_dict()
    if isinstance(value, dict):
        return dict(value)
    return value


def save_game(
    state,
    slot_name,
    storyline_snapshot=None,
    campaign_role=None,
    campaign_preset=None,
    dialogue_snapshot=None,
    soar_snapshot=None,
):
    _ensure_dir()
    payload = {
        "version": SAVE_VERSION,
        "updated": _now(),
        "campaign": state.to_snapshot(),
        "storyline": storyline_snapshot,
        "campaign_role": _jsonable(campaign_role),
        "campaign_preset": _jsonable(campaign_preset),
        "dialogue": (
            dialogue_snapshot
            if isinstance(dialogue_snapshot, dict)
            else {}
        ),
        "soar": (
            soar_snapshot
            if isinstance(soar_snapshot, dict)
            else {}
        ),
    }
    payload = _ensure_containers(payload)
    path = _path(slot_name)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    logger.info("Сохранение записано: %s", path)
    try:
        from .product_metrics import save_loaded

        save_loaded(True, slot=path.stem)
    except (ImportError, AttributeError, TypeError, ValueError, OSError):
        pass
    return str(path)


def load_game(slot_name):
    path = _path(slot_name)
    if not path.exists():
        logger.warning("Сохранение не найдено: %s", path)
        try:
            from .product_metrics import save_loaded

            save_loaded(False, slot=path.stem)
        except (ImportError, AttributeError, TypeError, ValueError, OSError):
            pass
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        result = migrate_save(data)
        try:
            from .product_metrics import save_loaded

            save_loaded(result is not None, slot=path.stem)
        except (ImportError, AttributeError, TypeError, ValueError, OSError):
            pass
        return result
    except (OSError, ValueError, TypeError, KeyError) as exc:
        logger.warning("Не удалось прочитать %s: %s", path, exc)
        try:
            from .product_metrics import save_loaded

            save_loaded(False, slot=path.stem)
        except (ImportError, AttributeError, TypeError, ValueError, OSError):
            pass
        return None


def deserialize_world_state(state, snapshot):
    state.apply_snapshot(snapshot or {})
    return state


def list_saves():
    if not SAVES_DIR.is_dir():
        return []
    out = []
    for path in SAVES_DIR.glob("*.json"):
        if path.name.endswith(".tmp"):
            continue
        data = None
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError, TypeError) as exc:
            logger.warning("Сохранение пропущено (%s): %s", path, exc)
            continue
        timestamp = (data or {}).get("updated") or _now()
        out.append(
            {
                "name": path.stem,
                "timestamp": timestamp,
                "path": str(path),
                "compatible": save_is_compatible(data),
            }
        )
    out.sort(key=lambda item: item.get("timestamp", ""), reverse=True)
    return out


def list_compatible_saves():
    """Сохранения, которые открываются в текущих кампаниях."""
    return [item for item in list_saves() if item.get("compatible")]


def delete_save(slot_name):
    path = _path(slot_name)
    try:
        path.unlink()
        logger.info("Сохранение удалено: %s", path)
        return True
    except FileNotFoundError:
        return False
    except (OSError, TypeError) as exc:
        logger.warning("Не удалось удалить %s: %s", path, exc)
        return False
