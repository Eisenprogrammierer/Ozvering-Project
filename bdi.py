"""BDI-слой персонажей: желания, убеждения и намерения.

Модуль отделяет **данные** BDI от кода. Все 16 желаний, предикаты
убеждений, сути намерений, коэффициенты затухания и связей читаются из
``configs/characters/bdi.json``. Код знает только формулы:

* желание растёт со временем и заражает соседние желания через
  ``spillover``;
* запущенное желание давит на силу и энергию через ``force_drain`` и
  ``energy_drain``;
* удовлетворение желания возвращает силу/энергию через
  ``satisfaction``;
* убеждение — триплет ``(субъект, предикат, объект)``;
* намерение — дуплет ``(объект намерения, суть намерения)``;
* смерть персонажа наступает при ``health <= 0``; пренебрежение
  потребностями ускоряет распад здоровья.

Здоровье, раны и болезнь — не метрики автомата, а состояния BDI. Они
живут в :class:`BDIState.conditions` и влияют на силу/энергию.
"""

from __future__ import annotations

from bdi_defaults import DEFAULT_BANDS, neglect_health_spec
from dataclasses import dataclass, field
from functools import lru_cache
import json
import math
from pathlib import Path
from typing import (
    Any,
    Dict,
    Iterable,
    List,
    Mapping,
    Optional,
    Sequence,
    Tuple,
)

DEFAULT_PATH = (
    Path(__file__).resolve().parent
    / "configs"
    / "characters"
    / "bdi.json"
)

NEEDS = (
    "hunger",
    "thirst",
    "fatigue",
    "health",
    "fear",
    "anxiety",
    "loneliness",
    "reproduction",
    "knowledge",
    "creativity",
    "boredom",
    "status",
    "spirituality",
    "skill",
    "love",
    "friendship",
)


class BDIError(ValueError):
    """Некорректный файл BDI или нарушение контракта триплета/дуплета."""


def _number(value, default=0.0):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return float(default)
    if math.isnan(result) or math.isinf(result):
        return float(default)
    return result


def _text(value, default=""):
    text = str(value or "").strip()
    return text or default


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, _number(value, low)))


def boundary_split(value):
    """Разделить строку ``kind:id`` на вид и идентификатор."""
    text = _text(value)
    if ":" not in text:
        return "", text
    kind, _, identifier = text.partition(":")
    return kind, identifier


@dataclass(frozen=True)
class Belief:
    """Убеждение: субъект, предикат и (для отношений) объект.

    ``subject`` и ``object`` — идентификаторы автоматов. Предикат — имя
    свойства или отношения из ``belief_predicates``. У предиката-свойства
    объекта нет: ``object`` остаётся пустой строкой, а правило задаёт
    ``object: required|forbidden`` в конфиге.

    ``value`` — сила убеждения, ``confidence`` — уверенность в нём,
    ``ttl`` — сколько ещё живёт убеждение (``None`` — вечно), ``source`` —
    откуда оно взялось (``content``, ``order``, ``rumor``, ``observation``).
    """

    subject: str
    predicate: str
    object: str = ""
    value: float = 1.0
    confidence: float = 1.0
    source: str = ""
    ttl: Optional[float] = None

    def __post_init__(self):
        object.__setattr__(self, "subject", _text(self.subject))
        object.__setattr__(self, "predicate", _text(self.predicate))
        object.__setattr__(self, "object", _text(self.object))
        object.__setattr__(self, "value", _clamp(self.value))
        object.__setattr__(self, "confidence", _clamp(self.confidence))
        object.__setattr__(self, "source", _text(self.source))
        if self.ttl is not None:
            object.__setattr__(self, "ttl", max(0.0, _number(self.ttl, 0.0)))
        if not self.subject or not self.predicate:
            raise BDIError("убеждение требует subject и predicate")

    def as_tuple(self) -> Tuple[str, str, str]:
        return (self.subject, self.predicate, self.object)

    def as_dict(self) -> dict:
        data = {
            "subject": self.subject,
            "predicate": self.predicate,
            "object": self.object,
            "value": round(self.value, 4),
            "confidence": round(self.confidence, 4),
            "source": self.source,
        }
        if self.ttl is not None:
            data["ttl"] = round(self.ttl, 4)
        return data

    @classmethod
    def from_data(cls, data):
        if isinstance(data, Belief):
            return data
        if isinstance(data, Mapping):
            return cls(
                data.get("subject"),
                data.get("predicate"),
                data.get("object"),
                data.get("value", 1.0),
                data.get("confidence", 1.0),
                data.get("source", ""),
                data.get("ttl"),
            )
        if isinstance(data, (list, tuple)) and len(data) == 3:
            return cls(data[0], data[1], data[2])
        raise BDIError("убеждение должно быть триплетом или объектом")


@dataclass(frozen=True)
class Intention:
    """Намерение-дуплет: объект намерения и суть намерения.

    Объект — другой автомат, персонаж или потребность. Вид объекта
    выводится по имени: если ``target`` входит в 16 желаний, это
    потребность; если начинается с ``character:``/``automaton:`` —
    явный вид; иначе считается идентификатором автомата.
    """

    target: str
    essence: str

    def __post_init__(self):
        object.__setattr__(self, "target", _text(self.target))
        object.__setattr__(self, "essence", _text(self.essence))
        if not self.target or not self.essence:
            raise BDIError("намерение требует target и essence")

    @property
    def target_kind(self) -> str:
        explicit, identifier = boundary_split(self.target)
        if explicit in ("character", "automaton", "need"):
            return explicit
        if self.target in NEEDS:
            return "need"
        return "automaton"

    @property
    def target_id(self) -> str:
        _kind, identifier = boundary_split(self.target)
        return identifier

    # --- производные проекции для старого UI и логов ----------------
    @property
    def kind(self) -> str:
        """Легаси-вид действия; каноническая суть — ``essence``."""
        return self.essence

    @property
    def need(self) -> str:
        """Потребность-объект, если намерение направлено на желание."""
        return self.target if self.target in NEEDS else ""

    def as_tuple(self) -> Tuple[str, str]:
        return (self.target, self.essence)

    def as_dict(self) -> dict:
        return {"target": self.target, "essence": self.essence}

    @classmethod
    def from_data(cls, data):
        if isinstance(data, Intention):
            return data
        if isinstance(data, Mapping):
            return cls(data.get("target"), data.get("essence"))
        if isinstance(data, (list, tuple)) and len(data) == 2:
            return cls(data[0], data[1])
        raise BDIError("намерение должно быть дуплетом или объектом")


@dataclass(frozen=True)
class NeedDefinition:
    key: str
    label: str
    good: str
    initial: float
    growth: float
    threshold: float
    force_drain: float
    energy_drain: float
    spillover: Mapping[str, float] = field(default_factory=dict)
    satisfaction: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class ConditionDefinition:
    key: str
    label: str
    maximum: float
    progress: float
    rest_recovery: float
    treat_rate: float
    work_penalty: float
    work_floor: float
    force_drain: float
    energy_drain: float
    health_need_growth: float
    extra: Mapping[str, float] = field(default_factory=dict)


class BDIConfig:
    """Разобранная модель BDI и её коэффициентов."""

    def __init__(self, data, path=None):
        if not isinstance(data, Mapping):
            raise BDIError("корень bdi.json должен быть объектом")
        self.path = Path(path) if path is not None else None
        self.schema = int(_number(data.get("schema"), 1))
        if self.schema != 1:
            raise BDIError("неподдерживаемая схема BDI: %s" % self.schema)
        self.label = _text(data.get("label"), "BDI персонажей")
        self.history = max(1, int(_number(data.get("history"), 8)))
        self.strict_predicates = bool(data.get("strict_predicates", False))
        self.death = dict(data.get("death") or {})
        if self.death.get("metric", "health") != "health":
            raise BDIError("смерть BDI считается только по health")
        self.bands = {}
        for key, value in _as_mapping(data.get("bands")).items():
            key = str(key)
            value = _as_mapping(value)
            if not key:
                raise BDIError("полоса потребности требует имя")
            self.bands[key] = dict(value)
        if not self.bands:
            self.bands = {
                key: dict(value)
                for key, value in DEFAULT_BANDS.items()
            }
        self.neglect_health = neglect_health_spec(
            data.get("neglect_health")
        )

        raw_needs = data.get("needs")
        if not isinstance(raw_needs, Mapping) or not raw_needs:
            raise BDIError("needs должен быть непустым объектом")
        self.needs: Dict[str, NeedDefinition] = {}
        for key, value in raw_needs.items():
            key = str(key)
            if not isinstance(value, Mapping):
                raise BDIError("needs.%s должен быть объектом" % key)
            self.needs[key] = NeedDefinition(
                key=key,
                label=_text(value.get("label"), key),
                good=_text(value.get("good"), key),
                initial=_clamp(value.get("initial"), 0.0, 1.0),
                growth=max(0.0, _number(value.get("growth"), 0.0)),
                threshold=_clamp(value.get("threshold"), 0.0, 1.0),
                force_drain=max(0.0, _number(value.get("force_drain"), 0.0)),
                energy_drain=max(
                    0.0, _number(value.get("energy_drain"), 0.0)
                ),
                spillover={
                    str(name): _number(amount, 0.0)
                    for name, amount in _as_mapping(
                        value.get("spillover")
                    ).items()
                },
                satisfaction={
                    str(name): _number(amount, 0.0)
                    for name, amount in _as_mapping(
                        value.get("satisfaction")
                    ).items()
                },
            )
        if set(self.needs) != set(NEEDS):
            missing = sorted(set(NEEDS) - set(self.needs))
            extra = sorted(set(self.needs) - set(NEEDS))
            raise BDIError(
                "BDI должен содержать ровно 16 канонических желаний; "
                "нет: %s; лишние: %s" % (missing, extra)
            )
        for key in _as_mapping(
            _as_mapping(self.neglect_health).get("per_day")
        ):
            if str(key) not in self.needs:
                raise BDIError(
                    "neglect_health.per_day: неизвестная потребность %s"
                    % key
                )

        self.conditions: Dict[str, ConditionDefinition] = {}
        for key, value in _as_mapping(data.get("conditions")).items():
            key = str(key)
            value = _as_mapping(value)
            extra = {
                str(name): _number(amount, 0.0)
                for name, amount in value.items()
                if name
                not in {
                    "label",
                    "max",
                    "progress",
                    "rest_recovery",
                    "treat_rate",
                    "work_penalty",
                    "work_floor",
                    "force_drain",
                    "energy_drain",
                    "health_need_growth",
                }
            }
            self.conditions[key] = ConditionDefinition(
                key=key,
                label=_text(value.get("label"), key),
                maximum=max(0.0, _number(value.get("max"), 1.0)),
                progress=max(0.0, _number(value.get("progress"), 0.0)),
                rest_recovery=max(
                    0.0, _number(value.get("rest_recovery"), 0.0)
                ),
                treat_rate=max(0.0, _number(value.get("treat_rate"), 0.0)),
                work_penalty=_clamp(
                    value.get("work_penalty"), 0.0, 1.0
                ),
                work_floor=_clamp(value.get("work_floor"), 0.0, 1.0),
                force_drain=max(
                    0.0, _number(value.get("force_drain"), 0.0)
                ),
                energy_drain=max(
                    0.0, _number(value.get("energy_drain"), 0.0)
                ),
                health_need_growth=max(
                    0.0, _number(value.get("health_need_growth"), 0.0)
                ),
                extra=extra,
            )

        self.predicates = {
            str(key): dict(_as_mapping(value))
            for key, value in _as_mapping(
                data.get("belief_predicates")
            ).items()
        }
        self.essences = {
            str(key): dict(_as_mapping(value))
            for key, value in _as_mapping(
                data.get("intention_essences")
            ).items()
        }
        self.decision = dict(_as_mapping(data.get("decision")))
        self.decision.setdefault("need_weight", 1.0)
        self.decision.setdefault("belief_weight", 0.18)
        self.decision.setdefault("intention_weight", 0.22)
        self.decision.setdefault("novelty", 0.04)
        self.decision.setdefault("trait_center", 0.5)
        self.decision.setdefault("predicate_weights", {})
        self._validate()

    def _validate(self):
        for predicate, spec in self.predicates.items():
            if not predicate:
                raise BDIError("пустой предикат убеждения")
            rule = _as_mapping(spec).get("object")
            if rule is not None and str(rule) not in (
                "required",
                "forbidden",
            ):
                raise BDIError(
                    "belief_predicates.%s.object: ожидалось "
                    "required/forbidden" % predicate
                )
        for key, essence in self.essences.items():
            need = essence.get("need")
            if need is not None and str(need) not in self.needs:
                raise BDIError(
                    "intention_essences.%s: неизвестная потребность %s"
                    % (key, need)
                )
        for need in self.needs.values():
            for target in need.spillover:
                if target not in self.needs:
                    raise BDIError(
                        "needs.%s.spillover: неизвестное желание %s"
                        % (need.key, target)
                    )
        return self

    def need(self, key):
        return self.needs.get(str(key))

    def band_for(self, key, value):
        """Качественная полоса потребности для интерфейса.

        Числовая шкала остаётся источником истины; полоса только
        показывает, насколько нужда близка к личному порогу. Границы
        задаются в ``bdi.json::bands`` и считаются от ``threshold``
        конкретной потребности, поэтому голод и страх не сравниваются
        по абсолютному числу.
        """

        definition = self.need(key)
        if definition is None:
            raise BDIError("неизвестная потребность %r" % (key,))
        value = _clamp(value)
        calm = _as_mapping(self.bands.get("calm"))
        strained = _as_mapping(self.bands.get("strained"))
        urgent = _as_mapping(self.bands.get("urgent"))
        critical = _as_mapping(self.bands.get("critical"))
        calm_until = definition.threshold * _clamp(
            calm.get("threshold_ratio"), 0.0, 2.0
        )
        strained_until = definition.threshold * _clamp(
            strained.get("threshold_ratio"), 0.0, 2.0
        )
        if strained_until < calm_until:
            strained_until = calm_until
        critical_at = max(
            definition.threshold
            + max(0.0, _number(urgent.get("threshold_margin"), 0.10)),
            _clamp(urgent.get("threshold_floor"), 0.0, 1.0),
        )
        critical_at = _clamp(critical_at)
        if value < calm_until:
            spec = calm
            band = "calm"
        elif value < strained_until:
            spec = strained
            band = "strained"
        elif value < critical_at:
            spec = urgent
            band = "urgent"
        else:
            spec = critical
            band = "critical"
        return {
            "key": band,
            "label": _text(spec.get("label"), band),
            "icon": _text(spec.get("icon"), band),
            "value": round(value, 6),
            "threshold": round(definition.threshold, 6),
            "critical_at": round(critical_at, 6),
        }

    def predicate(self, key):
        return self.predicates.get(str(key))

    def predicate_object_rule(self, key):
        """``required`` или ``forbidden`` для объекта предиката.

        Явное поле ``object`` сильнее вида: свойство по умолчанию не имеет
        объекта, отношение — имеет.
        """
        spec = _as_mapping(self.predicates.get(str(key)))
        rule = str(spec.get("object") or "")
        if rule in ("required", "forbidden"):
            return rule
        return "forbidden" if spec.get("kind") == "property" else "required"

    def essence(self, key):
        return self.essences.get(str(key))

    def need_for_essence(self, essence):
        item = self.essences.get(str(essence)) or {}
        return str(item.get("need") or "")

    def validate_belief(self, belief):
        already = isinstance(belief, Belief)
        belief = Belief.from_data(belief)
        if not already and not belief.source:
            belief = Belief(
                belief.subject,
                belief.predicate,
                belief.object,
                belief.value,
                belief.confidence,
                "content",
                belief.ttl,
            )
        if belief.predicate not in self.predicates:
            if self.strict_predicates:
                raise BDIError(
                    "неизвестный предикат %r" % belief.predicate
                )
            if not belief.object:
                raise BDIError(
                    "убеждение с неизвестным предикатом требует object"
                )
            return belief
        rule = self.predicate_object_rule(belief.predicate)
        if rule == "required" and not belief.object:
            raise BDIError(
                "предикат %r требует object" % belief.predicate
            )
        if rule == "forbidden" and belief.object:
            raise BDIError(
                "предикат-свойство %r не имеет object" % belief.predicate
            )
        return belief

    def validate_intention(self, intention):
        intention = Intention.from_data(intention)
        if self.strict_predicates and intention.essence not in self.essences:
            raise BDIError("неизвестная суть намерения %r" % intention.essence)
        return intention

    @property
    def need_names(self):
        return tuple(self.needs)


def _as_mapping(value):
    return value if isinstance(value, Mapping) else {}


def _parse_file(path):
    path = Path(path)
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError as exc:
        raise BDIError("файл BDI не найден: %s" % path) from exc
    except json.JSONDecodeError as exc:
        raise BDIError("битый JSON BDI %s: %s" % (path, exc)) from exc
    return BDIConfig(data, path=path)


@lru_cache(maxsize=8)
def _load_cached(path_text, mtime_ns):
    return _parse_file(path_text)


def load_bdi(path=None, use_cache=True):
    path = Path(path) if path is not None else DEFAULT_PATH
    if not use_cache:
        return _parse_file(path)
    try:
        stat = path.stat()
    except FileNotFoundError as exc:
        raise BDIError("файл BDI не найден: %s" % path) from exc
    return _load_cached(str(path.resolve()), stat.st_mtime_ns)


def default_bdi_path():
    return DEFAULT_PATH


@dataclass
class BDIState:
    """Живое состояние BDI одного персонажа.

    ``needs`` — 16 желаний (0 — удовлетворено, 1 — предельная нужда).
    ``beliefs`` — список триплетов, ``intentions`` — история дуплетов.
    ``conditions`` — болезнь/раны, которые не являются метриками автомата.
    """

    character_id: str = "character"
    config: BDIConfig = field(default_factory=load_bdi)
    needs: Dict[str, float] = field(default_factory=dict)
    beliefs: List[Belief] = field(default_factory=list)
    intentions: List[Intention] = field(default_factory=list)
    conditions: Dict[str, float] = field(default_factory=dict)
    traits: Dict[str, float] = field(default_factory=dict)
    last_deltas: Dict[str, float] = field(default_factory=dict)
    backend: Optional[str] = None
    intention_monitor: Any = field(
        default=None, repr=False, compare=False
    )

    def __post_init__(self):
        self.character_id = _text(self.character_id, "character")
        values = dict(self.needs or {})
        self.needs = {
            key: _clamp(
                values.get(key, definition.initial), 0.0, 1.0
            )
            for key, definition in self.config.needs.items()
        }
        self.conditions = {
            key: _clamp(
                (self.conditions or {}).get(key, 0.0),
                0.0,
                definition.maximum,
            )
            for key, definition in self.config.conditions.items()
        }
        self.beliefs = [
            self.config.validate_belief(item) for item in (self.beliefs or ())
        ]
        self.intentions = [
            self.config.validate_intention(item)
            for item in (self.intentions or ())
        ][-self.config.history :]
        self.traits = {
            str(key): _clamp(value, 0.0, 1.0)
            for key, value in _as_mapping(self.traits).items()
        }

    # --- убеждения -------------------------------------------------
    def believe(
        self,
        subject,
        predicate,
        object="",
        value=1.0,
        confidence=1.0,
        source="",
        ttl=None,
    ):
        belief = self.config.validate_belief(
            Belief(
                subject,
                predicate,
                object,
                value=value,
                confidence=confidence,
                source=source,
                ttl=ttl,
            )
        )
        self.beliefs = [
            item
            for item in self.beliefs
            if not (
                item.subject == belief.subject
                and item.predicate == belief.predicate
            )
        ]
        self.beliefs.append(belief)
        inverse = (
            self.config.predicate(belief.predicate) or {}
        ).get("inverse")
        if inverse and self.config.strict_predicates:
            self.beliefs.append(
                Belief(
                    belief.object,
                    str(inverse),
                    belief.subject,
                    value=belief.value,
                    confidence=belief.confidence,
                    source=belief.source,
                    ttl=belief.ttl,
                )
            )
        return belief

    def forget(self, subject, predicate=None, object=None):
        removed = []
        kept = []
        for item in self.beliefs:
            match = item.subject == str(subject)
            if predicate is not None:
                match = match and item.predicate == str(predicate)
            if object is not None:
                match = match and item.object == str(object)
            (removed if match else kept).append(item)
        self.beliefs = kept
        return removed

    def beliefs_about(self, target):
        target = str(target)
        return [
            item
            for item in self.beliefs
            if item.object == target or item.subject == target
        ]

    def belief_value(self, predicate, target=None):
        values = []
        for item in self.beliefs:
            if item.predicate != str(predicate):
                continue
            if target is not None and item.object != str(target):
                continue
            weight = _number(
                (self.config.decision.get("predicate_weights") or {}).get(
                    item.predicate
                ),
                0.1,
            )
            values.append(weight * item.value * item.confidence)
        return sum(values) / max(1.0, len(values)) if values else 0.0

    def decay_beliefs(self, amount=1.0):
        """Состарить убеждения: уменьшить ``ttl`` и уверенность.

        Убеждение с ``ttl <= 0`` забывается. Убеждения без ``ttl`` живут
        вечно, но теряют уверенность не ниже нуля. Метод не вызывается
        автоматически: темп задаёт контент/работа, а не ядро.
        """
        amount = max(0.0, _number(amount, 0.0))
        kept = []
        for item in self.beliefs:
            confidence = max(0.0, item.confidence - amount * 0.05)
            ttl = item.ttl
            if ttl is not None:
                ttl = ttl - amount
                if ttl <= 0.0:
                    continue
            kept.append(
                Belief(
                    item.subject,
                    item.predicate,
                    item.object,
                    value=item.value,
                    confidence=confidence,
                    source=item.source,
                    ttl=ttl,
                )
            )
        self.beliefs = kept
        return self.beliefs

    # --- намерения -------------------------------------------------
    def intend(self, target, essence):
        intention = self.config.validate_intention(
            Intention(target, essence)
        )
        self.intentions = (
            self.intentions + [intention]
        )[-self.config.history :]
        return intention

    def seed(self, beliefs=None, intentions=None):
        """Засеять убеждения и намерения из контента.

        В отличие от :meth:`believe`, не заменяет прежнее убеждение с тем
        же субъектом и предикатом: контент вправе задать несколько
        объектов одного отношения (например, «враждует» с двумя
        сторонами). Дубликаты троек отбрасываются. Намерения добавляются
        в конец истории, поэтому контентное намерение становится текущим.
        """
        known = {item.as_tuple() for item in self.beliefs}
        for item in beliefs or ():
            belief = self.config.validate_belief(item)
            if belief.as_tuple() in known:
                continue
            self.beliefs.append(belief)
            known.add(belief.as_tuple())
        seeded = [
            self.config.validate_intention(item)
            for item in (intentions or ())
        ]
        if seeded:
            self.intentions = (self.intentions + seeded)[
                -self.config.history :
            ]
        return self

    def should(self, essence):
        """Поддерживается ли суть текущим намерением."""
        return bool(self.intentions and self.intentions[-1].essence == essence)

    def latest_intention(self):
        return self.intentions[-1] if self.intentions else None

    # --- желания и логика -----------------------------------------
    def weighted_desires(self, trait_model=None):
        """Веса желаний: нужда × поправка черт × поправка убеждений."""
        values = dict(self.traits)
        factors = {}
        if trait_model is not None:
            factors = trait_model.coefficient_factors(values)
        result = {}
        base = _number(self.config.decision.get("need_weight"), 1.0)
        for key, definition in self.config.needs.items():
            factor = _number(factors.get("need:%s" % key), 1.0)
            factor *= _number(factors.get("need_weight"), 1.0)
            result[key] = _clamp(self.needs[key] * base * factor, 0.0, 4.0)
        return result

    def neglect_pressure(self, trait_model=None):
        """Давление запущенных желаний на силу и энергию."""
        factors = (
            trait_model.coefficient_factors(self.traits)
            if trait_model is not None
            else {}
        )
        force = 0.0
        energy = 0.0
        for key, definition in self.config.needs.items():
            value = self.needs[key]
            if value < definition.threshold:
                continue
            severity = (value - definition.threshold) / max(
                1e-9, 1.0 - definition.threshold
            )
            force += definition.force_drain * severity * _number(
                factors.get("force_drain"), 1.0
            )
            energy += definition.energy_drain * severity * _number(
                factors.get("energy_drain"), 1.0
            )
        for key, definition in self.config.conditions.items():
            severity = self.conditions.get(key, 0.0) / max(
                1e-9, definition.maximum
            )
            force += definition.force_drain * severity
            energy += definition.energy_drain * severity
        return {"force": force, "energy": energy}

    def neglect_health_per_day(self):
        """Урон здоровью за сутки от запущенных потребностей.

        Пока нужда ниже личного порога, она не вредит здоровью. Выше
        порога тяжесть растёт линейно до ``1.0``, а критическая полоса
        умножает вклад. Это не второй таймер: урон считается из тех же
        чисел, что двигают силу и энергию.
        """

        spec = _as_mapping(self.config.neglect_health)
        per_day = _as_mapping(spec.get("per_day"))
        multiplier = max(
            1.0, _number(spec.get("critical_multiplier"), 1.0)
        )
        total = 0.0
        for key, rate in per_day.items():
            definition = self.config.need(str(key))
            if definition is None:
                continue
            value = _clamp(self.needs.get(str(key), 0.0))
            if value < definition.threshold:
                continue
            severity = (value - definition.threshold) / max(
                1e-9, 1.0 - definition.threshold
            )
            if self.config.band_for(str(key), value)["key"] == "critical":
                severity *= multiplier
            total += max(0.0, _number(rate)) * severity
        return total

    def condition_work_factor(self):
        """Множитель работы от болезней и ран."""
        factor = 1.0
        for key, definition in self.config.conditions.items():
            severity = self.conditions.get(key, 0.0) / max(
                1e-9, definition.maximum
            )
            if severity <= 0.0:
                continue
            factor *= max(
                definition.work_floor,
                1.0 - definition.work_penalty * severity,
            )
        return max(0.0, min(1.0, factor))

    def intention_terms(self, trait_model=None, context=None):
        """Разложить намерения на слагаемые легаси-оценки.

        Возвращает ``(candidates, weights, meta)``. Python считает
        желания, бонусы убеждений и подсказки; Soar складывает их и
        выбирает максимум. ``forbidden`` — жёсткий фильтр: легаси
        приравнивал такие намерения к ``-1.0``, поэтому они не попадают
        в кандидаты Soar.
        """
        context = dict(context or {})
        desires = self.weighted_desires(trait_model)
        base = _number(self.config.decision.get("need_weight"), 1.0)
        belief_weight = _number(
            self.config.decision.get("belief_weight"), 0.18
        )
        intention_weight = _number(
            self.config.decision.get("intention_weight"), 0.22
        )
        predicate_weights = (
            self.config.decision.get("predicate_weights") or {}
        )
        best_need = max(
            self.config.needs,
            key=lambda key: (desires[key], key),
        )
        preferred = str(context.get("preferred") or "")
        forbidden = {
            str(item) for item in context.get("forbidden") or ()
        }
        candidates = []
        predicate_total = 0.0
        for predicate_name, weight in predicate_weights.items():
            predicate_total += (
                self.belief_value(predicate_name)
                * _number(weight, 0.0)
            )
        for rank, (essence, data) in enumerate(
            self.config.essences.items()
        ):
            need = str(data.get("need") or "")
            if not need:
                continue
            candidates.append(
                {
                    "essence": essence,
                    "need": desires.get(need, 0.0),
                    "belief": _number(
                        data.get("belief_bonus"), 0.0
                    ),
                    "predicate": predicate_total,
                    "should": 1.0 if self.should(essence) else 0.0,
                    "preferred": (
                        1.0 if preferred and essence == preferred else 0.0
                    ),
                    "forbidden": essence in forbidden,
                    "rank": rank,
                }
            )
        weights = {
            "need_weight": base,
            "belief_weight": belief_weight,
            "intention_weight": intention_weight,
            "preferred_bonus": 0.75,
        }
        target = str(context.get("target") or "")
        if not target:
            target = (
                best_need
                if best_need in NEEDS
                else self.character_id
            )
        meta = {
            "preferred": preferred,
            "forbidden": forbidden,
            "best_need": best_need,
            "target": target,
        }
        return candidates, weights, meta

    def _fallback_essence(self, meta):
        """Намерение, когда ни один кандидат не набрал баллов."""

        preferred = str(meta.get("preferred") or "")
        forbidden = set(meta.get("forbidden") or ())
        if preferred and preferred not in forbidden:
            return preferred
        data = self.config.essences.get("rest") or {}
        if data:
            return "rest"
        return next(iter(self.config.essences))

    def _legacy_essence(self, terms):
        """Легаси-выбор сути по уже разложенным слагаемым."""

        candidates, weights, meta = terms
        preferred = str(meta.get("preferred") or "")
        forbidden = set(meta.get("forbidden") or ())
        best_score = -1.0
        best_essence = ""
        for item in candidates:
            essence = item["essence"]
            if essence in forbidden:
                score = -1.0
            else:
                score = item["need"] * weights["need_weight"]
                score += item["belief"] * weights["belief_weight"]
                score += item["predicate"] * weights["belief_weight"]
                score += (
                    item["should"]
                    * weights["intention_weight"]
                    * 0.5
                )
                if preferred and essence == preferred:
                    score += 0.75 + weights["intention_weight"]
            if score > best_score:
                best_score, best_essence = score, essence
        if best_score < 0.0 and preferred and preferred not in forbidden:
            best_essence = preferred
        if not best_essence:
            best_essence = self._fallback_essence(meta)
        return best_essence

    def _soar_candidates(self, candidates, weights):
        """Отсечь намерения, которые не могут выиграть у максимума.

        Оценка легаси — сумма желания, бонуса убеждения, общей суммы
        предикатов, поддержки и подсказки. Общая сумма предикатов
        одинакова для всех сутей, поэтому границы считаются без неё.
        Верхняя граница берёт ``max(0, belief)``, нижняя —
        ``min(0, belief)``. Кандидат с верхней границей ниже лучшей
        нижней не может победить и не отправляется в Soar: это
        сокращает рабочую память с ~99 сутей до нескольких, не меняя
        выбор.
        """

        need_weight = weights["need_weight"]
        belief_weight = weights["belief_weight"]
        intention_weight = weights["intention_weight"]
        bounds = []
        for item in candidates:
            if item["forbidden"]:
                continue
            base = item["need"] * need_weight
            base += item["should"] * intention_weight * 0.5
            base += item["preferred"] * (
                0.75 + intention_weight
            )
            upper = base + max(0.0, item["belief"]) * belief_weight
            lower = base + min(0.0, item["belief"]) * belief_weight
            bounds.append((upper, lower, item))
        if not bounds:
            return []
        floor = max(lower for _, lower, _ in bounds)
        return [
            item
            for upper, _lower, item in bounds
            if upper >= floor - 1e-9
        ]

    def _intention_mode(self):
        mode = self.backend
        if mode is None:
            cached = getattr(self, "_intention_mode_cache", None)
            if cached is None:
                from campaign.cognition.backends import load_flags

                cached = load_flags().ai_backend
                self._intention_mode_cache = cached
            mode = cached
        mode = str(mode or "legacy")
        if mode not in ("legacy", "shadow", "soar"):
            raise BDIError(
                "intention_backend=%r не поддерживается" % (mode,)
            )
        return mode

    def _intention_monitor(self):
        monitor = self.intention_monitor
        if monitor is None:
            from campaign.cognition.intention_runtime import (
                IntentionMonitor,
            )

            monitor = IntentionMonitor()
            self.intention_monitor = monitor
        return monitor

    def _soar_intention(self):
        policy = getattr(self, "_soar_intention_obj", None)
        if policy is None:
            from campaign.cognition.backends import load_flags
            from campaign.cognition.intention_runtime import (
                shared_intention,
            )

            policy = shared_intention(
                timeout_ms=load_flags().decision_timeout_ms
            )
            self._soar_intention_obj = policy
        return policy

    def _soar_intention_ready(self):
        from campaign.cognition.intention_runtime import (
            intention_available,
        )

        if intention_available():
            return True
        self._intention_monitor().unavailable = True
        return False

    def _resolve_essence(self, candidate, score, meta):
        """Повторить постобработку легаси-цикла для решения Soar.

        Легаси начинает с ``best_score = -1.0`` и при отрицательном
        максимуме отдаёт предпочтение ``preferred``; если же ни одно
        намерение не превысило ``-1.0``, берётся ``rest``/первая суть.
        ``score`` здесь — оценка без tie-break по рангу, поэтому
        сравнение совпадает с легаси.
        """

        if candidate is None:
            return self._fallback_essence(meta)
        if score < 0.0:
            preferred = str(meta.get("preferred") or "")
            forbidden = set(meta.get("forbidden") or ())
            if preferred and preferred not in forbidden:
                return preferred
            if score <= -1.0:
                return self._fallback_essence(meta)
        return candidate

    def choose_intention(self, trait_model=None, context=None):
        """Выбрать дуплет ``(объект, суть)`` по желаниям и убеждениям.

        Контекст может задать ``targets`` — доступные объекты для
        социальных намерений. Без контекста объектом становится сама
        потребность, что соответствует дуплету «потребность + суть».

        Режим берётся из ``backend`` BDI или глобального ``ai_backend``:
        ``legacy`` — прежний цикл, ``shadow`` — Soar рядом с легаси,
        ``soar`` — решение Soar. Без пакета Soar оба режима деградируют
        до легаси и помечают монитор как ``unavailable``.
        """
        terms = self.intention_terms(trait_model, context)
        candidates, weights, meta = terms
        mode = self._intention_mode()
        essence = None
        legacy = None
        if mode == "legacy" or not self._soar_intention_ready():
            essence = self._legacy_essence(terms)
        else:
            monitor = self._intention_monitor()
            if mode == "shadow":
                legacy = self._legacy_essence(terms)
            allowed = self._soar_candidates(candidates, weights)
            policy = None
            try:
                policy = self._soar_intention()
                chosen = policy.choose(
                    allowed,
                    weights,
                    timeout_ms=policy.timeout_ms or None,
                )
                if chosen is None:
                    candidate = None
                    score = -1.0
                else:
                    candidate, score = chosen
                candidate = self._resolve_essence(
                    candidate, score, meta
                )
                monitor.record(
                    legacy,
                    candidate,
                    elapsed_ms=policy.last_elapsed_ms,
                )
                essence = legacy if mode == "shadow" else candidate
            except Exception as exc:
                monitor.record(
                    legacy,
                    None,
                    elapsed_ms=(
                        policy.last_elapsed_ms
                        if policy is not None
                        else 0.0
                    ),
                    error=str(exc),
                )
                if mode == "soar":
                    raise
                essence = self._legacy_essence(terms)
        return self.intend(meta["target"], essence)

    def tick(
        self,
        seconds=1.0,
        in_combat=False,
        under_fire=0.0,
        support=0.0,
        resting=False,
        resting_needs=None,
        order_needs=None,
        rate_multipliers=None,
        trait_model=None,
        seconds_per_unit=1800.0,
    ):
        """Продвинуть желания и состояния, вернуть дельты.

        Возвращает словарь с изменениями ``needs``, ``force``,
        ``energy``, ``sickness`` и ``wound``. Сила/энергия не хранятся в
        BDI: вызывающий код применяет их к автомату.
        """
        scale = max(0.0, _number(seconds, 1.0)) / max(
            1e-9, _number(seconds_per_unit, 1800.0)
        )
        under_fire = _clamp(under_fire, 0.0, 1.0)
        before_needs = dict(self.needs)
        before_conditions = dict(self.conditions)
        multipliers = {
            str(key): max(0.0, _number(value, 1.0))
            for key, value in _as_mapping(rate_multipliers).items()
        }
        factors = (
            trait_model.coefficient_factors(self.traits)
            if trait_model is not None
            else {}
        )
        growth_factor = _number(factors.get("need_growth"), 1.0)
        support_value = max(0.0, min(1.0, _number(support)))
        for key, definition in self.config.needs.items():
            delta = definition.growth * growth_factor
            delta *= multipliers.get(key, 1.0)
            if in_combat and key in ("fatigue", "fear", "anxiety", "health"):
                delta += 0.003 + 0.010 * under_fire
            if key in ("fear", "anxiety"):
                delta += 0.006 * under_fire
            if key == "boredom" and not in_combat:
                delta += 0.003
            self.needs[key] = _clamp(
                self.needs[key] + delta * scale, 0.0, 1.0
            )
        if support_value > 0.0:
            for key in (
                "loneliness",
                "friendship",
                "love",
                "fear",
                "anxiety",
            ):
                self.needs[key] = _clamp(
                    self.needs[key] - 0.014 * support_value * scale,
                    0.0,
                    1.0,
                )
        if resting:
            keys = (
                resting_needs
                if resting_needs is not None
                else ("fatigue", "hunger", "thirst", "boredom")
            )
            for key in keys:
                if key in self.needs:
                    self.needs[key] = _clamp(
                        self.needs[key] - 0.035 * scale, 0.0, 1.0
                    )
        if in_combat:
            self.needs["skill"] = _clamp(
                self.needs["skill"] - 0.012 * scale, 0.0, 1.0
            )
            self.needs["status"] = _clamp(
                self.needs["status"] - 0.006 * scale, 0.0, 1.0
            )
        for key, amount in _as_mapping(order_needs).items():
            if key in self.needs:
                self.needs[key] = _clamp(
                    self.needs[key] - _number(amount, 0.0) * scale, 0.0, 1.0
                )
        # Запущенные желания заражают соседние: пренебрежение одним
        # желанием больно бьёт по другим.
        spillover = {}
        for key, definition in self.config.needs.items():
            if self.needs[key] < definition.threshold:
                continue
            severity = (self.needs[key] - definition.threshold) / max(
                1e-9, 1.0 - definition.threshold
            )
            for target, amount in definition.spillover.items():
                spillover[target] = spillover.get(target, 0.0) + (
                    _number(amount) * severity * scale
                )
        for key, amount in spillover.items():
            if key in self.needs:
                self.needs[key] = _clamp(
                    self.needs[key] + amount, 0.0, 1.0
                )
        # Болезни и раны добавляют нужду в здоровье и давят на F/E.
        for key, definition in self.config.conditions.items():
            value = self.conditions.get(key, 0.0)
            if value <= 0.0:
                continue
            severity = value / max(1e-9, definition.maximum)
            self.needs["health"] = _clamp(
                self.needs["health"]
                + definition.health_need_growth * severity * scale,
                0.0,
                1.0,
            )
            if resting:
                self.conditions[key] = _clamp(
                    value - definition.rest_recovery * scale,
                    0.0,
                    definition.maximum,
                )
            else:
                self.conditions[key] = _clamp(
                    value + definition.progress * scale,
                    0.0,
                    definition.maximum,
                )
        pressure = self.neglect_pressure(trait_model)
        deltas = {
            "force": -pressure["force"] * scale,
            "energy": -pressure["energy"] * scale,
            "needs": {
                key: self.needs[key] - before_needs[key]
                for key in self.needs
            },
            "conditions": {
                key: self.conditions[key] - before_conditions.get(key, 0.0)
                for key in self.conditions
            },
        }
        self.last_deltas = deltas
        return deltas

    def satisfy(self, effects):
        """Удовлетворить желания; вернуть прирост силы и энергии."""
        restored = {}
        force_gain = 0.0
        energy_gain = 0.0
        for need, amount in _as_mapping(effects).items():
            need = str(need)
            definition = self.config.needs.get(need)
            if definition is None:
                continue
            amount = max(0.0, _number(amount))
            before = self.needs[need]
            self.needs[need] = _clamp(before - amount, 0.0, 1.0)
            restored[need] = before - self.needs[need]
            factor = restored[need] * 10.0
            force_gain += _number(
                definition.satisfaction.get("force")
            ) * factor
            energy_gain += _number(
                definition.satisfaction.get("energy")
            ) * factor
        return {
            "restored": restored,
            "force": force_gain,
            "energy": energy_gain,
        }

    def infect(self, severity):
        definition = self.config.conditions.get("sickness")
        if definition is None:
            return 0.0
        before = self.conditions.get("sickness", 0.0)
        self.conditions["sickness"] = max(
            before,
            _clamp(severity, 0.0, definition.maximum),
        )
        return self.conditions["sickness"] - before

    def injure(self, severity):
        definition = self.config.conditions.get("wound")
        if definition is None:
            return 0.0
        before = self.conditions.get("wound", 0.0)
        self.conditions["wound"] = max(
            before,
            _clamp(severity, 0.0, definition.maximum),
        )
        return self.conditions["wound"] - before

    def treat(self, amount):
        definition = self.config.conditions.get("sickness")
        if definition is None:
            return 0.0
        before = self.conditions.get("sickness", 0.0)
        self.conditions["sickness"] = _clamp(
            before - max(0.0, _number(amount)) * definition.treat_rate,
            0.0,
            definition.maximum,
        )
        return before - self.conditions["sickness"]

    def treat_wound(self, amount):
        definition = self.config.conditions.get("wound")
        if definition is None:
            return 0.0
        before = self.conditions.get("wound", 0.0)
        self.conditions["wound"] = _clamp(
            before - max(0.0, _number(amount)) * definition.treat_rate,
            0.0,
            definition.maximum,
        )
        return before - self.conditions["wound"]

    def condition(self, key):
        return self.conditions.get(str(key), 0.0)

    def is_wounded(self):
        return self.condition("wound") > 0.0

    def is_sick(self):
        return self.condition("sickness") > 0.0

    # --- сериализация ---------------------------------------------
    def state_dict(self):
        return {
            "character_id": self.character_id,
            "needs": {
                key: round(_clamp(value), 6)
                for key, value in self.needs.items()
            },
            "beliefs": [item.as_dict() for item in self.beliefs],
            "intentions": [item.as_dict() for item in self.intentions],
            "conditions": {
                key: round(_clamp(value), 6)
                for key, value in self.conditions.items()
            },
            "traits": {
                key: round(_clamp(value), 6)
                for key, value in self.traits.items()
            },
        }

    def load_state_dict(self, state):
        state = _as_mapping(state)
        self.character_id = _text(
            state.get("character_id"), self.character_id
        )
        for key, value in _as_mapping(state.get("needs")).items():
            if key in self.needs:
                self.needs[key] = _clamp(value)
        self.beliefs = [
            self.config.validate_belief(Belief.from_data(item))
            for item in (state.get("beliefs") or ())
        ]
        self.intentions = [
            self.config.validate_intention(item)
            for item in (state.get("intentions") or ())
        ][-self.config.history :]
        for key, definition in self.config.conditions.items():
            if key in _as_mapping(state.get("conditions")):
                self.conditions[key] = _clamp(
                    state["conditions"][key], 0.0, definition.maximum
                )
        self.traits = {
            str(key): _clamp(value, 0.0, 1.0)
            for key, value in _as_mapping(state.get("traits")).items()
        }
        return self

    def snapshot(self):
        return {
            "character_id": self.character_id,
            "needs": {
                key: round(_clamp(value), 3)
                for key, value in self.needs.items()
            },
            "desires": {
                key: round(_clamp(value), 3)
                for key, value in self.weighted_desires().items()
            },
            "beliefs": [item.as_dict() for item in self.beliefs],
            "intentions": [item.as_dict() for item in self.intentions],
            "conditions": {
                key: round(_clamp(value), 3)
                for key, value in self.conditions.items()
            },
            "pressure": {
                key: round(value, 4)
                for key, value in self.neglect_pressure().items()
            },
        }


__all__ = [
    "BDIError",
    "BDIConfig",
    "BDIState",
    "Belief",
    "ConditionDefinition",
    "Intention",
    "NEEDS",
    "NeedDefinition",
    "default_bdi_path",
    "load_bdi",
]
