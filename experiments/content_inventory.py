"""Инвентаризация контента: объём, покрытие и заглушки.

Скрипт отвечает на вопрос «сколько текста уже есть и где он реально
используется». Он не меняет данные: только читает JSON и Python-тексты
и печатает отчёт. Это отправная точка для расширения контента, а не
линтер схемы (для схемы есть ``python -m campaign.content_lint``).

Запуск из корня репозитория::

    venv/bin/python experiments/content_inventory.py
    venv/bin/python experiments/content_inventory.py --json /tmp/inv.json
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CYRILLIC = re.compile(r"[А-Яа-яЁё]")
STUBS = (
    "Описание работы не задано",
    "Описание не задано",
    "PLACEHOLDER",
    "плейсхолдер",
    "не задано",
    "нет данных",
)

AREAS = (
    (
        "automata",
        (
            "configs/campaigns",
            "configs/dialogue",
            "configs/characters",
            "configs/roles",
            "configs/systems",
            "configs/cognition",
            "configs/naming",
        ),
    ),
    (
        "legacy_world",
        (
            "configs/worlds",
            "configs/content",
            "configs/storylines",
            "configs/classes",
            "configs/strategy",
            "configs/environments",
            "configs/presets",
            "configs/view",
            "configs/knowledge",
        ),
    ),
    ("frozen_rive", ("configs/rive",)),
)


def _text_stats(value, out):
    if isinstance(value, str):
        if CYRILLIC.search(value):
            out["chars"] += len(value)
            out["strings"] += 1
    elif isinstance(value, dict):
        for item in value.values():
            _text_stats(item, out)
    elif isinstance(value, list):
        for item in value:
            _text_stats(item, out)


def _area_of(path):
    text = str(path)
    for name, prefixes in AREAS:
        if any(text.startswith(prefix) for prefix in prefixes):
            return name
    return "other"


def content_volume():
    areas = {}
    for path in sorted((ROOT / "configs").rglob("*.json")):
        if "schemas" in path.parts:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        stats = {"chars": 0, "strings": 0}
        _text_stats(data, stats)
        if not stats["chars"]:
            continue
        area = _area_of(path.relative_to(ROOT))
        bucket = areas.setdefault(
            area, {"chars": 0, "strings": 0, "files": 0}
        )
        bucket["chars"] += stats["chars"]
        bucket["strings"] += stats["strings"]
        bucket["files"] += 1
    for bucket in areas.values():
        bucket["tokens"] = bucket["chars"] // 3
    return areas


def _lore():
    return json.loads(
        (ROOT / "configs/campaigns/base/lore_factions.json").read_text(
            encoding="utf-8"
        )
    )


def _actions():
    return json.loads(
        (ROOT / "configs/dialogue/actions.json").read_text(
            encoding="utf-8"
        )
    )


def action_coverage():
    lore = _lore()
    actions = _actions()
    direct = {
        str(item.get("id"))
        for item in actions.get("actions") or ()
        if isinstance(item, dict)
    }
    ordered = set()
    for order in actions.get("orders") or ():
        mapping = order.get("actions") or {}
        if isinstance(mapping, dict):
            ordered.update(
                str(value) for value in mapping.values() if value
            )
    reachable = direct | ordered
    rows = []
    for faction_id, faction in lore.get("factions", {}).items():
        items = [
            item
            for item in faction.get("actions") or ()
            if isinstance(item, dict)
        ]
        ids = {str(item.get("id")) for item in items}
        rows.append(
            {
                "faction": faction_id,
                "label": str(faction.get("name") or faction_id),
                "actions": len(ids),
                "described": sum(
                    1
                    for item in items
                    if str(item.get("description") or "").strip()
                ),
                "dialogue_direct": len(ids & direct),
                "dialogue_order": len(ids & ordered),
                "dialogue_any": len(ids & reachable),
            }
        )
    return rows, direct, ordered, reachable


def interaction_coverage():
    defaults = json.loads(
        (
            ROOT / "configs/campaigns/base/automata_defaults.json"
        ).read_text(encoding="utf-8")
    )
    rows = []
    for key in (
        "organ_interactions",
        "character_interactions",
        "automaton_interactions",
    ):
        items = [
            item
            for item in defaults.get(key) or ()
            if isinstance(item, dict)
        ]
        rows.append(
            {
                "kind": key,
                "total": len(items),
                "described": sum(
                    1
                    for item in items
                    if str(item.get("description") or "").strip()
                ),
            }
        )
    return rows


def stub_markers():
    found = []
    for path in sorted((ROOT / "view").rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for marker in STUBS:
            if marker in text:
                found.append(
                    {
                        "file": str(path.relative_to(ROOT)),
                        "marker": marker,
                    }
                )
                break
    return found


def report():
    volume = content_volume()
    rows, direct, ordered, reachable = action_coverage()
    interactions = interaction_coverage()
    return {
        "volume": volume,
        "actions": {
            "direct": len(direct),
            "ordered": len(ordered),
            "reachable": len(reachable),
            "by_faction": rows,
        },
        "interactions": interactions,
        "stubs": stub_markers(),
    }


def _print(data):
    print("РУССКИЙ ТЕКСТ В CONFIGS (без схем)")
    total_chars = 0
    for area, stats in sorted(data["volume"].items()):
        total_chars += stats["chars"]
        print(
            "  %-14s %7d симв. ~%6d ток. %5d строк %3d файлов"
            % (
                area,
                stats["chars"],
                stats["tokens"],
                stats["strings"],
                stats["files"],
            )
        )
    print("  ИТОГО          %7d симв. ~%6d ток." % (
        total_chars,
        total_chars // 3,
    ))
    actions = data["actions"]
    print("\nРАБОТЫ КАМПАНИИ")
    print(
        "  всего %d; напрямую из диалога %d; через приказы %d; "
        "хотя бы одним путём %d"
        % (
            sum(row["actions"] for row in actions["by_faction"]),
            actions["direct"],
            actions["ordered"],
            actions["reachable"],
        )
    )
    for row in actions["by_faction"]:
        print(
            "  %-10s %2d работ, описание %2d, диалог %2d "
            "(прямо %2d, приказ %2d)"
            % (
                row["faction"],
                row["actions"],
                row["described"],
                row["dialogue_any"],
                row["dialogue_direct"],
                row["dialogue_order"],
            )
        )
    print("\nВЗАИМОДЕЙСТВИЯ")
    for row in data["interactions"]:
        print(
            "  %-24s %2d, с описанием %2d"
            % (row["kind"], row["total"], row["described"])
        )
    print("\nЗАПАСНЫЕ ПОДПИСИ В UI (срабатывают только без данных)")
    if not data["stubs"]:
        print("  не найдены")
    for item in data["stubs"]:
        print("  %s: %s" % (item["file"], item["marker"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", help="куда сохранить отчёт в JSON")
    args = parser.parse_args()
    data = report()
    _print(data)
    if args.json:
        Path(args.json).write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
