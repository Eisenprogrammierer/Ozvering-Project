"""Компилятор выбора BDI-намерения из JSON в продукции Soar.

JSON остаётся источником истины: веса и коэффициенты живут в
``configs/characters/bdi.json``, а параметры выбора — в
``configs/soar/intention.json``. ``intention.soar`` — сгенерированный
артефакт с ``source_digest``; ``--check`` доказывает, что он не разошёлся
с источником.

Python передаёт по каждому намерению уже разложенные слагаемые
(желание, бонус убеждения, сумма предикатов, поддержка текущего
намерения, подсказка, ранг), а Soar считает итоговую оценку и выбирает
строгий максимум. Ранг идёт вниз с крошечным шагом: при равных оценках
побеждает первое намерение в порядке конфига, как в легаси-цикле
``score > best_score``.
"""

from __future__ import annotations
from ozvering_i18n import config_root

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, List, Mapping, Optional, Tuple

from .errors import SoarError
from .serialization import canonical_digest
from .soar_compiler import (
    DIGEST_PREFIX,
    NUMERIC_MODES,
    SELECTION_POLICIES,
    soar_number,
)

COMPILER_VERSION = 1
MODEL_VERSION = 1
DEFAULT_SOAR_DIR = (
    config_root() / "soar"
)
INTENTION_NAME = "intention.json"
POLICY_NAME = "intention.soar"


def _number(value: Any, name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise SoarError("%s должен быть числом" % name) from exc


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise SoarError("%s должен быть объектом" % name)
    return value


@dataclass(frozen=True)
class IntentionModel:
    """Проверенная модель выбора BDI-намерения."""

    tie_epsilon: float = 1e-12
    selection_policy: str = "epsilon-greedy"
    numeric_mode: str = "sum"
    epsilon: float = 0.0
    random_seed: int = 0
    decision_cycles: int = 3
    version: int = MODEL_VERSION

    def __post_init__(self):
        if self.version != MODEL_VERSION:
            raise SoarError(
                "версия модели намерения %r не поддерживается"
                % (self.version,)
            )
        if self.selection_policy not in SELECTION_POLICIES:
            raise SoarError(
                "selection.policy=%r не поддерживается; допустимо: %s"
                % (
                    self.selection_policy,
                    ", ".join(SELECTION_POLICIES),
                )
            )
        if self.numeric_mode not in NUMERIC_MODES:
            raise SoarError(
                "selection.numeric_mode=%r не поддерживается"
                % (self.numeric_mode,)
            )
        if not 0.0 <= self.epsilon <= 1.0:
            raise SoarError("selection.epsilon вне [0, 1]")
        if self.tie_epsilon < 0.0:
            raise SoarError("formula.tie_epsilon должен быть >= 0")
        if self.decision_cycles < 1:
            raise SoarError(
                "selection.decision_cycles должен быть >= 1"
            )

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "formula": {"tie_epsilon": self.tie_epsilon},
            "selection": {
                "policy": self.selection_policy,
                "numeric_mode": self.numeric_mode,
                "epsilon": self.epsilon,
                "random_seed": self.random_seed,
                "decision_cycles": self.decision_cycles,
            },
        }

    def digest(self) -> str:
        return canonical_digest(self.to_dict())

    def commands(self) -> Tuple[str, ...]:
        """Команды Soar, включающие детерминированный выбор."""

        mode = "--sum" if self.numeric_mode == "sum" else "--avg"
        return (
            "decide numeric-indifferent-mode %s" % mode,
            "decide indifferent-selection --%s"
            % self.selection_policy,
            "decide indifferent-selection --epsilon %s"
            % soar_number(self.epsilon),
            "decide set-random-seed %d" % self.random_seed,
        )


def model_from_dict(data: Mapping[str, Any]) -> IntentionModel:
    formula = _mapping(data.get("formula"), "formula")
    selection = _mapping(data.get("selection"), "selection")
    try:
        version = int(data.get("version", MODEL_VERSION))
        seed = int(selection.get("random_seed", 0))
        cycles = int(selection.get("decision_cycles", 3))
    except (TypeError, ValueError) as exc:
        raise SoarError(
            "version/random_seed/decision_cycles должны быть целыми"
        ) from exc
    return IntentionModel(
        tie_epsilon=_number(
            formula.get("tie_epsilon", 1e-12), "tie_epsilon"
        ),
        selection_policy=str(
            selection.get("policy") or "epsilon-greedy"
        ),
        numeric_mode=str(selection.get("numeric_mode") or "sum"),
        epsilon=_number(selection.get("epsilon", 0.0), "epsilon"),
        random_seed=seed,
        decision_cycles=cycles,
        version=version,
    )


def load_model(
    path: Optional[Path] = None,
) -> IntentionModel:
    source = Path(path) if path else DEFAULT_SOAR_DIR / INTENTION_NAME
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SoarError("не удалось прочитать %s" % source) from exc
    except ValueError as exc:
        raise SoarError("%s не является JSON" % source) from exc
    if not isinstance(data, Mapping):
        raise SoarError("%s должен содержать объект" % source)
    return model_from_dict(data)


def _score_expression(model: IntentionModel) -> str:
    """Слагаемые легаси-оценки намерения без tie-break по рангу."""

    return (
        "(+ (+ (+ (* <n> <nw>) (* <b> <bw>))"
        " (+ (* <p> <bw>) (* <sh> (* <iw> 0.5))))"
        " (* <pr> (+ <pb> <iw>)))"
    )


def render_policy(model: IntentionModel) -> str:
    """Отрисовать продукции Soar для выбора намерения."""

    score = _score_expression(model)
    ranked = "(+ %s (- 0 (* <r> %s)))" % (
        score,
        soar_number(model.tie_epsilon),
    )
    lines: List[str] = [
        "// Сгенерировано campaign.cognition.intention_compiler.",
        "// Не редактировать вручную: источник — configs/soar/intention.json.",
        "%s%s" % (DIGEST_PREFIX, model.digest()),
        "",
        "// Кандидат: essence, need, belief, predicate,"
        " should, preferred, rank.",
        "sp {intention*propose",
        "   (state <s> ^io.input-link <il>)",
        "   (<il> ^candidate <c>)",
        "   (<c> ^essence <e> ^need <n> ^belief <b>"
        " ^predicate <p> ^should <sh> ^preferred <pr> ^rank <r>)",
        "   (<il> ^weights <w>)",
        "   (<w> ^need_weight <nw> ^belief_weight <bw>"
        " ^intention_weight <iw> ^preferred_bonus <pb>)",
        "-->",
        "   (<s> ^operator <o> + = %s)" % ranked,
        "   (<o> ^essence <e> ^score %s)" % score,
        "}",
        "",
        "// Выбранное намерение уходит в output-link.",
        "sp {intention*apply",
        "   (state <s> ^operator <o> ^io.output-link <ol>)",
        "   (<o> ^essence <e> ^score <score>)",
        "-->",
        "   (<ol> ^intention <e> ^score <score>)",
        "}",
        "",
    ]
    return "\n".join(lines)


def compile_policy(
    source_dir: Path = DEFAULT_SOAR_DIR,
) -> Tuple[str, IntentionModel]:
    root = Path(source_dir)
    model = load_model(root / INTENTION_NAME)
    return render_policy(model), model


def write_policy(source_dir: Path = DEFAULT_SOAR_DIR) -> Path:
    root = Path(source_dir)
    text, _ = compile_policy(root)
    target = root / POLICY_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def _stored_digest(text: str) -> str:
    for line in text.splitlines():
        if line.startswith(DIGEST_PREFIX):
            return line[len(DIGEST_PREFIX):].strip()
    return ""


def check_policy(
    source_dir: Path = DEFAULT_SOAR_DIR,
) -> IntentionModel:
    root = Path(source_dir)
    text, model = compile_policy(root)
    target = root / POLICY_NAME
    try:
        stored = target.read_text(encoding="utf-8")
    except OSError as exc:
        raise SoarError(
            "нет сгенерированной политики намерения: %s. "
            "Запустите python -m campaign.cognition.intention_compiler"
            " --write" % target
        ) from exc
    if stored != text:
        raise SoarError(
            "политика намерения устарела: %s. Перегенерируйте --write"
            % target
        )
    if _stored_digest(stored) != model.digest():
        raise SoarError(
            "source_digest политики намерения не совпадает"
        )
    return model


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Компилятор BDI-намерений из JSON в продукции Soar",
    )
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--soar-dir", default=str(DEFAULT_SOAR_DIR))
    args = parser.parse_args(argv)
    if not args.write and not args.check:
        args.check = True
    root = Path(args.soar_dir)
    try:
        if args.write:
            target = write_policy(root)
            model = check_policy(root)
            print("политика намерения обновлена: %s" % target)
            print("  digest: %s" % model.digest()[:12])
        else:
            model = check_policy(root)
            print("политика намерения в порядке")
            print("  digest: %s" % model.digest()[:12])
    except SoarError as exc:
        print("ошибка: %s" % exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "COMPILER_VERSION",
    "DEFAULT_SOAR_DIR",
    "INTENTION_NAME",
    "IntentionModel",
    "MODEL_VERSION",
    "POLICY_NAME",
    "check_policy",
    "compile_policy",
    "load_model",
    "main",
    "model_from_dict",
    "render_policy",
    "write_policy",
]
