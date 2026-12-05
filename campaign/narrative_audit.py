"""Аудит нарративного контента кампании.

Инструмент читает данные, но ничего не меняет. Он показывает, где
шаблон события/доклада/новости описывает то, чего симуляция не знает:
срабатывает без условий, подставляет случайное имя, имеет кулдаун
короче шага выпуска или объявляет эффект, который рантайм не применяет.

Запуск::

    python -m campaign.narrative_audit
    python -m campaign.narrative_audit --json
    python -m campaign.narrative_audit --strict

``--strict`` возвращает код 1, если есть ошибки (например, неизвестный
слот подстановки). Предупреждения не ломают сборку: это очередь ручной
правки контента.
"""

from __future__ import annotations
from ozvering_i18n import config_root

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

ROOT = Path(__file__).resolve().parents[1]
EVENTS_PATH = config_root() / "systems" / "events.json"
DEFAULTS_PATH = (
    config_root() / "campaigns" / "base" / "automata_defaults.json"
)
FACTIONS_PATH = (
    config_root() / "campaigns" / "base" / "lore_factions.json"
)

_SLOT = re.compile(r"\{([a-z][a-z0-9_]*)\}")

DEFAULT_RENDER_CONTEXT = (
    "actor",
    "target",
    "rival",
    "fallen",
    "organization",
    "rival_organization",
)

# Слоты, которые EventTextGenerator заполняет случайным именем/местом,
# если рантайм не передал значение. Для события кампании это разрыв с
# симуляцией, а не украшение.
RANDOM_SLOTS = frozenset(
    ("child", "place", "object", "cause", "amount", "consequence")
)

NUMERIC_CONDITION_KINDS = frozenset(
    (
        "need",
        "desire",
        "trait",
        "force",
        "energy",
        "condition",
        "sickness",
        "wound",
        "asset",
        "organ",
        "organ_scale",
        "relation",
        "character_stats",
        "organization",
        "time",
    )
)

DISPATCH_SLOTS = frozenset(
    (
        "asset",
        "asset_label",
        "band",
        "count",
        "counter_band",
        "counter_source",
        "distance",
        "faction",
        "index",
        "label",
        "last_asset_label",
        "motive",
        "parts",
        "player",
        "source",
        "steps",
        "strong_band",
        "strong_label",
        "target",
        "threshold_band",
        "truth_band",
        "weak_band",
        "weak_label",
    )
)


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    location: str
    message: str

    def as_dict(self):
        return {
            "severity": self.severity,
            "code": self.code,
            "location": self.location,
            "message": self.message,
        }


def _load(path):
    try:
        with Path(path).open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError) as exc:
        raise SystemExit("не удалось прочитать %s: %s" % (path, exc))


def _mapping(value):
    return value if isinstance(value, Mapping) else {}


def _strings(value):
    """Все строки вложенной структуры."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)


def _slots(text):
    return _SLOT.findall(str(text or ""))


def _templates(raw):
    value = raw.get("templates")
    if value is None:
        value = raw.get("template")
    if isinstance(value, str):
        return (value,)
    if isinstance(value, (list, tuple)):
        return tuple(str(item) for item in value if str(item or "").strip())
    return ()


def _cooldown_seconds(raw):
    if not isinstance(raw, Mapping):
        return 0.0
    if "cooldown_days" in raw:
        return abs(float(raw.get("cooldown_days") or 0.0)) * 86400.0
    if "cooldown_seconds" in raw:
        return abs(float(raw.get("cooldown_seconds") or 0.0))
    return abs(float(raw.get("cooldown") or 0.0))


def _cooldown_key(raw):
    if not isinstance(raw, Mapping):
        return ""
    for key in ("cooldown_days", "cooldown_seconds", "cooldown"):
        if key in raw:
            return key
    return ""


def audit_events(data, story=None):
    """Проблемы каталога событий и его подстановок."""
    story = _mapping(story)
    render = tuple(
        str(key)
        for key in (story.get("render_context") or DEFAULT_RENDER_CONTEXT)
        if str(key)
    )
    interval = abs(float(story.get("interval_seconds") or 0.0))
    raw_events = data.get("events") if isinstance(data, Mapping) else None
    if not isinstance(raw_events, (list, tuple)):
        return [
            Finding(
                "error",
                "events.missing",
                "events.json",
                "нет списка events",
            )
        ]
    findings = []
    seen = {}
    for index, raw in enumerate(raw_events):
        if not isinstance(raw, Mapping):
            findings.append(
                Finding(
                    "error",
                    "event.not_object",
                    "events[%d]" % index,
                    "событие должно быть объектом",
                )
            )
            continue
        event_id = str(raw.get("id") or "events[%d]" % index)
        location = "events.json:%s" % event_id
        conditions = raw.get("conditions") or ()
        if not isinstance(conditions, (list, tuple)):
            conditions = (conditions,)
        if not conditions:
            findings.append(
                Finding(
                    "warning",
                    "event.unconditional",
                    location,
                    "нет условий: событие может сработать в любой сцене",
                )
            )
        cooldown = _cooldown_seconds(raw)
        probability = float(raw.get("probability", 1.0) or 0.0)
        if not conditions and cooldown <= 0.0 and probability >= 1.0:
            findings.append(
                Finding(
                    "warning",
                    "event.repeats",
                    location,
                    "без условий, кулдауна и шанса повторяется "
                    "на каждом шаге выпуска",
                )
            )
        key = _cooldown_key(raw)
        if key == "cooldown" and 0.0 < cooldown < 60.0:
            findings.append(
                Finding(
                    "warning",
                    "event.cooldown_units",
                    location,
                    "cooldown=%g читается как секунды; для суток "
                    "используйте cooldown_days" % cooldown,
                )
            )
        elif key and interval > 0.0 and 0.0 < cooldown < interval:
            findings.append(
                Finding(
                    "note",
                    "event.cooldown_short",
                    location,
                    "кулдаун %g c короче шага выпуска %g c"
                    % (cooldown, interval),
                )
            )
        for number, condition in enumerate(conditions):
            if not isinstance(condition, Mapping):
                continue
            kind = str(condition.get("kind") or condition.get("type") or "")
            if kind not in NUMERIC_CONDITION_KINDS:
                continue
            if (
                "op" not in condition
                and "value" not in condition
                and "threshold" not in condition
            ):
                findings.append(
                    Finding(
                        "warning",
                        "event.implicit_threshold",
                        "%s:conditions[%d]" % (location, number),
                        "числовое условие %r без op/value превращается "
                        "в порог >= 0" % kind,
                    )
                )
            if kind in ("asset", "need") and not condition.get("key"):
                findings.append(
                    Finding(
                        "warning",
                        "event.missing_key",
                        "%s:conditions[%d]" % (location, number),
                        "условие %r не задаёт key" % kind,
                    )
                )
        for template in _templates(raw):
            for slot in _slots(template):
                if slot in render:
                    continue
                if slot in RANDOM_SLOTS:
                    findings.append(
                        Finding(
                            "warning",
                            "event.random_slot",
                            location,
                            "слот {%s} не приходит из симуляции и "
                            "заполняется случайным значением" % slot,
                        )
                    )
                else:
                    findings.append(
                        Finding(
                            "error",
                            "event.unknown_slot",
                            location,
                            "слот {%s} не имеет источника подстановки"
                            % slot,
                        )
                    )
        if raw.get("effects"):
            findings.append(
                Finding(
                    "warning",
                    "event.effects_ignored",
                    location,
                    "effects заданы, но automata-рантайм их не применяет",
                )
            )
        if float(raw.get("weight", 1.0) or 0.0) <= 0.0:
            findings.append(
                Finding(
                    "note",
                    "event.zero_weight",
                    location,
                    "weight <= 0: событие не выпадает",
                )
            )
        for template in _templates(raw):
            text = str(template).strip()
            if not text:
                continue
            if text in seen:
                findings.append(
                    Finding(
                        "note",
                        "event.duplicate_template",
                        location,
                        "тот же текст уже есть у %s" % seen[text],
                    )
                )
            else:
                seen[text] = event_id
    return findings


def _collect_posts(data):
    posts = set()
    factions = _mapping(_mapping(data).get("factions"))
    for faction in factions.values():
        for post in _mapping(faction).get("posts") or ():
            if isinstance(post, Mapping) and post.get("id"):
                posts.add(str(post["id"]))
    return posts


def audit_dispatch(data, posts=None):
    """Проблемы докладов, новостей, сводки и перехватов."""
    defaults = _mapping(data)
    dispatch = _mapping(defaults.get("dispatch"))
    findings = []
    if not dispatch:
        return findings
    assets = [str(item) for item in dispatch.get("assets") or ()]
    labels = _mapping(dispatch.get("asset_labels"))
    for asset in assets:
        if not labels.get(asset):
            findings.append(
                Finding(
                    "warning",
                    "dispatch.missing_label",
                    "dispatch.asset_labels",
                    "нет подписи для актива %r" % asset,
                )
            )
    posts = set(posts or ())
    for asset, sources in _mapping(
        dispatch.get("source_by_asset")
    ).items():
        if assets and str(asset) not in assets:
            findings.append(
                Finding(
                    "warning",
                    "dispatch.unknown_asset",
                    "dispatch.source_by_asset",
                    "источник назначен неизвестному активу %r" % asset,
                )
            )
        for source in sources or ():
            if posts and str(source) not in posts:
                findings.append(
                    Finding(
                        "warning",
                        "dispatch.unknown_post",
                        "dispatch.source_by_asset.%s" % asset,
                        "поста %r нет во фракциях" % source,
                    )
                )
    for text in _strings(dispatch):
        for slot in _slots(text):
            if slot in DISPATCH_SLOTS:
                continue
            findings.append(
                Finding(
                    "warning",
                    "dispatch.unknown_slot",
                    "dispatch",
                    "слот {%s} не описан в значениях диспетчера" % slot,
                )
            )
    return findings


def audit_story(story, default_interval):
    """Проверить настройки выпуска ролевых событий."""
    story = _mapping(story)
    findings = []
    if not story:
        findings.append(
            Finding(
                "warning",
                "story.missing",
                "automata_defaults.json",
                "нет секции story: работают зашитые параметры",
            )
        )
        return findings
    interval = abs(float(story.get("interval_seconds") or 0.0))
    if interval <= 0.0:
        findings.append(
            Finding(
                "note",
                "story.derived_interval",
                "story.interval_seconds",
                "0 — шаг берётся из organization_interval_seconds "
                "(сейчас %g c)" % default_interval,
            )
        )
    render = story.get("render_context") or ()
    if not render:
        findings.append(
            Finding(
                "warning",
                "story.no_render_context",
                "story.render_context",
                "текст событий останется без имён из симуляции",
            )
        )
    return findings


def collect(root=ROOT):
    root = Path(root)
    events = _load(root / "configs" / "systems" / "events.json")
    defaults = _load(
        root
        / "configs"
        / "campaigns"
        / "base"
        / "automata_defaults.json"
    )
    factions_path = (
        root / "configs" / "campaigns" / "base" / "lore_factions.json"
    )
    factions = _load(factions_path) if factions_path.exists() else {}
    story = _mapping(defaults.get("story"))
    re_time = _mapping(defaults.get("realtime"))
    organization = abs(
        float(re_time.get("organization_interval_seconds") or 86400.0)
    )
    if float(re_time.get("organization_interval_seconds") or 0.0) <= 0.0:
        organization = 86400.0
    default_interval = max(4.0, organization * 0.5)
    findings = []
    findings.extend(audit_events(events, story))
    findings.extend(audit_dispatch(defaults, _collect_posts(factions)))
    findings.extend(audit_story(story, default_interval))
    return findings


def format_text(findings):
    if not findings:
        return "нарративный контент в порядке"
    order = {"error": 0, "warning": 1, "note": 2}
    lines = []
    for finding in sorted(
        findings,
        key=lambda item: (
            order.get(item.severity, 3),
            item.location,
            item.code,
        ),
    ):
        lines.append(
            "%-7s %-24s %s: %s"
            % (
                finding.severity.upper(),
                finding.code,
                finding.location,
                finding.message,
            )
        )
    counts = Counter(item.severity for item in findings)
    lines.append(
        "итого: %d ошибок, %d предупреждений, %d заметок"
        % (
            counts.get("error", 0),
            counts.get("warning", 0),
            counts.get("note", 0),
        )
    )
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="python3 -m campaign.narrative_audit",
        description="Аудит событий, докладов и новостей кампании.",
    )
    parser.add_argument(
        "--json", action="store_true", help="вывести находки как JSON"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="вернуть код 1, если есть ошибки",
    )
    parser.add_argument(
        "--root", default=str(ROOT), help="корень репозитория"
    )
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    findings = collect(args.root)
    if args.json:
        print(
            json.dumps(
                [item.as_dict() for item in findings],
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(format_text(findings))
    if args.strict and any(
        item.severity == "error" for item in findings
    ):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
