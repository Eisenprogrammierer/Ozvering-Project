"""Разведанные сведения: метрики и карта, известные игроку.

Симуляция знает всё, игрок — только то, что ему сообщили. Этот модуль
хранит второй слой: последнее *прочитанное* значение актива и узлы
карты, открытые новостями. Он ничего не вычисляет из живых активов:
доклад обновляет ровно один актив, а карта — ровно тот узел, о котором
пришла весть.

Граф мира приходит из ``lore_factions.json`` (блок ``map``) и хранит
только узлы, рёбра и длины. Никаких ``x/y`` здесь нет: положение на
экране — проекция графа, которую считает view.

Инварианты:

* метрика меняется только при чтении доклада/перехвата и только для
  своего актива;
* узел карты открывается только видимой новостью, не раньше
  ``release_at``;
* отсутствие сведений — это отсутствие записи, а не ноль.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Dict, Mapping, Optional

from .geometry import MetricGraph

_EPSILON = 1e-9


def _mapping(value):
    return value if isinstance(value, Mapping) else {}


def _number(value, default=None):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result


def _text(value, default=""):
    return str(value or "").strip() or default


@dataclass
class MetricKnowledge:
    """Последнее известное значение актива глазами игрока."""

    side: str
    asset: str
    label: str
    value: Optional[float]
    band: str
    band_id: str
    confidence: Optional[float]
    report_id: str
    source_name: str
    turn: int
    elapsed: float

    def as_dict(self):
        return {
            "side": self.side,
            "asset": self.asset,
            "label": self.label,
            "value": self.value,
            "band": self.band,
            "band_id": self.band_id,
            "confidence": self.confidence,
            "report_id": self.report_id,
            "source_name": self.source_name,
            "turn": self.turn,
            "elapsed": self.elapsed,
        }

    @classmethod
    def from_dict(cls, data):
        data = _mapping(data)
        return cls(
            side=_text(data.get("side")),
            asset=_text(data.get("asset")),
            label=_text(data.get("label")),
            value=_number(data.get("value")),
            band=_text(data.get("band")),
            band_id=_text(data.get("band_id")),
            confidence=_number(data.get("confidence")),
            report_id=_text(data.get("report_id")),
            source_name=_text(data.get("source_name")),
            turn=int(_number(data.get("turn"), 0)),
            elapsed=_number(data.get("elapsed"), 0.0) or 0.0,
        )


class IntelBook:
    """Слой разведки игрока: известные метрики, узлы и рёбра карты."""

    def __init__(
        self,
        player_side="",
        graph: Optional[MetricGraph] = None,
        labels=None,
        aliases=None,
    ):
        self.player_side = _text(player_side)
        self.graph = graph
        self.labels: Dict[str, str] = {
            _text(key): _text(value)
            for key, value in _mapping(labels).items()
            if _text(key)
        }
        self.aliases: Dict[str, str] = {
            _text(key): _text(value)
            for key, value in _mapping(aliases).items()
            if _text(key) and _text(value)
        }
        self.metrics: Dict[str, Dict[str, MetricKnowledge]] = {}
        self.known: Dict[str, dict] = {}
        if self.player_side:
            self.reveal(self.player_side, elapsed=0.0)

    # --- карта ------------------------------------------------------
    def label(self, node_id):
        node_id = _text(node_id)
        return self.labels.get(node_id) or node_id

    def node_id(self, value):
        """Привести сторону, id фракции или имя к узлу карты."""
        value = _text(value)
        if not value:
            return ""
        if value in self.aliases:
            return self.aliases[value]
        if self.graph is not None and value in getattr(
            self.graph, "nodes", ()
        ):
            return value
        # Обратный поиск по подписям нужен для старых новостей, где
        # сохранялся только id фракции.
        for key, label in self.labels.items():
            if label == value:
                return self.aliases.get(key, key)
        return self.aliases.get(value, value)

    def reveal(self, node_id, *, elapsed=0.0, label=""):
        """Открыть узел карты. Повторное открытие не сдвигает время."""
        node_id = self.node_id(node_id)
        if not node_id:
            return False
        if label:
            self.labels[node_id] = _text(label)
        if node_id in self.known:
            return False
        self.known[node_id] = {
            "id": node_id,
            "label": self.label(node_id),
            "elapsed": round(float(elapsed or 0.0), 6),
        }
        return True

    def knows(self, node_id):
        return _text(node_id) in self.known

    def known_ids(self):
        return tuple(sorted(self.known))

    def node(self, node_id):
        return self.known.get(_text(node_id))

    def edges(self):
        """Рёбра графа, у которых известны оба конца."""
        if self.graph is None:
            return ()
        return tuple(
            edge
            for edge in self.graph.edges()
            if self.knows(edge.source) and self.knows(edge.target)
        )

    def distance(self, source, target):
        """Кратчайшее расстояние по известному графу, иначе ``None``."""
        if self.graph is None:
            return None
        if not (self.knows(source) and self.knows(target)):
            return None
        try:
            result = self.graph.distance(str(source), str(target))
        except (KeyError, ValueError):
            return None
        return result if math.isfinite(result) else None

    # --- метрики ----------------------------------------------------
    def observe_report(self, report, *, elapsed=None):
        """Записать прочитанный доклад: только его актив и его сторона.

        ``perceived`` — то, что сообщил источник, а не истинное значение.
        Если доклад говорит только полосой (перехват), число остаётся
        ``None``, но полоса всё равно обновляется.
        """
        report = _mapping(report)
        side = _text(report.get("side") or report.get("origin_side"))
        asset = _text(report.get("asset"))
        if not side or not asset:
            return None
        now = _number(report.get("created"), 0.0) if elapsed is None else (
            _number(elapsed, 0.0)
        )
        value = _number(report.get("perceived"))
        band = _text(
            report.get("band_label") or report.get("band")
        )
        if not band:
            band = "нет данных"
        knowledge = MetricKnowledge(
            side=side,
            asset=asset,
            label=_text(report.get("asset_label"), asset),
            value=value,
            band=band,
            band_id=_text(report.get("band")),
            confidence=_number(report.get("confidence")),
            report_id=_text(report.get("id")),
            source_name=_text(report.get("source_name")),
            turn=int(_number(report.get("turn"), 0)),
            elapsed=float(now or 0.0),
        )
        self.metrics.setdefault(side, {})[asset] = knowledge
        return knowledge

    def seed_metrics(
        self,
        side,
        values,
        band_for,
        *,
        labels=None,
        elapsed=0.0,
        turn=0,
        confidence=1.0,
        source_name="штаб",
    ):
        """Записать стартовое знание о собственной фракции.

        Это не обновление из симуляции, а исходная точка: игрок знает
        положение своей фракции на момент начала игры. Дальше метрику
        меняет только прочитанный доклад.
        """
        side = self.node_id(side)
        if not side:
            return 0
        labels = _mapping(labels)
        added = 0
        assets = self.metrics.setdefault(side, {})
        for asset, raw in _mapping(values).items():
            asset = _text(asset)
            if not asset or asset in assets:
                continue
            value = _number(raw)
            band = _mapping(band_for(value) if value is not None else {})
            if value is None:
                continue
            knowledge = MetricKnowledge(
                side=side,
                asset=asset,
                label=_text(labels.get(asset), asset),
                value=value,
                band=_text(band.get("label"), "нет данных"),
                band_id=_text(band.get("id")),
                confidence=_number(confidence),
                report_id="",
                source_name=_text(source_name),
                turn=int(turn or 0),
                elapsed=float(elapsed or 0.0),
            )
            assets[asset] = knowledge
            added += 1
        if added:
            self.reveal(side, elapsed=elapsed, label=self.label(side))
        return added

    def metric(self, side, asset):
        return self.metrics.get(_text(side), {}).get(_text(asset))

    def metrics_for(self, side):
        return dict(self.metrics.get(_text(side), {}))

    def has_metrics(self, side):
        return bool(self.metrics.get(_text(side)))

    # --- новости ----------------------------------------------------
    def observe_news(self, entry, *, elapsed=0.0):
        """Открыть узел по видимой новости; раньше срока — не открывать."""
        entry = _mapping(entry)
        now = float(elapsed or 0.0)
        release_at = _number(entry.get("release_at"))
        if release_at is not None and now + _EPSILON < float(release_at):
            return False
        if entry.get("visible") is False:
            return False
        node_id = self.node_id(
            entry.get("subject_side")
            or entry.get("faction_id")
            or entry.get("side")
        )
        if not node_id:
            return False
        if self.graph is not None and node_id not in getattr(
            self.graph, "nodes", ()
        ):
            return False
        return self.reveal(node_id, elapsed=now)

    def refresh(self, campaign):
        """Догнать карту по уже видимым новостям кампании."""
        now = _number(getattr(campaign, "elapsed", 0.0), 0.0) or 0.0
        changed = False
        for entry in getattr(campaign, "story_events", ()) or ():
            if str(entry.get("category") or "") != "news":
                continue
            if self.observe_news(entry, elapsed=now):
                changed = True
        return changed

    # --- снимок -----------------------------------------------------
    def as_dict(self):
        return {
            "player_side": self.player_side,
            "aliases": dict(self.aliases),
            "known": {
                key: dict(value) for key, value in self.known.items()
            },
            "metrics": {
                side: {
                    asset: item.as_dict()
                    for asset, item in assets.items()
                }
                for side, assets in self.metrics.items()
            },
        }

    @classmethod
    def from_dict(cls, data, graph=None, labels=None, aliases=None):
        data = _mapping(data)
        merged_aliases = dict(_mapping(aliases))
        merged_aliases.update(
            (str(key), str(value))
            for key, value in _mapping(data.get("aliases")).items()
        )
        book = cls(
            _text(data.get("player_side")),
            graph=graph,
            labels=labels,
            aliases=merged_aliases,
        )
        known = _mapping(data.get("known"))
        book.known = {}
        for key, value in known.items():
            value = _mapping(value)
            node_id = _text(value.get("id") or key)
            if not node_id:
                continue
            book.known[node_id] = {
                "id": node_id,
                "label": _text(value.get("label"), book.label(node_id)),
                "elapsed": _number(value.get("elapsed"), 0.0) or 0.0,
            }
        metrics = _mapping(data.get("metrics"))
        book.metrics = {}
        for side, assets in metrics.items():
            for asset, item in _mapping(assets).items():
                knowledge = MetricKnowledge.from_dict(item)
                if not knowledge.side:
                    knowledge.side = _text(side)
                if not knowledge.asset:
                    knowledge.asset = _text(asset)
                book.metrics.setdefault(_text(side), {})[
                    _text(asset)
                ] = knowledge
        return book

    def __len__(self):
        return len(self.known)
