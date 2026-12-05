# INTERACTION.md — domain-neutral interaction screen

The screen answers three player questions:

1. **Who can I interact with?** — a list of objects (`Target`);
2. **What can I do with them?** — the actions of the selected object
   (`ActionSpec`), the panel expands only after an object is selected;
3. **What can happen?** — a noisy forecast of outcomes (`OutcomeSpec` /
   `OutcomeForecast`) and, after execution, the actual result.

This is a **skeleton**, not a finished game mechanic: the package contains no
dialogues, relations, economy, combat or specific characters. The layer can be
connected to future content without changing the `core41/` core or the campaign
`campaign/agent_model.py`.

## Status

The `interaction/` model remains active: it is used by
`systems/environment.py`. The interaction screen lived in the legacy client
`ui/` and was removed together with it; there is no separate launch flag
anymore. The model does not depend on pygame and is tested directly.

## Three layers of the model

### 1. Objects: `Target`

```python
Target(
    id="alpha",
    label="Субъект «Альфа»",
    description="Нейтральный контакт.",
    tags=("нейтральный",),
    actions=(TALK, OFFER),
    available=True,
)
```

`available=False` hides the object from `available_targets()` and forbids
selecting it. `actions` is a tuple of actions available specifically to this
object.

### 2. Actions: `ActionSpec`

```python
ActionSpec(
    id="press",
    label="Оказать давление",
    description="Принуждение; прогноз особенно ненадёжен.",
    outcomes=(...),
    uncertainty=0.45,
    unknown_share=0.05,
    enabled=True,
)
```

* `outcomes` — relative weights of possible outcomes; the model normalizes
  `OutcomeSpec.probability`, so the sum does not have to be exactly `1.0`;
* `uncertainty` — additional forecast noise (`0..1`);
* `unknown_share` — the share of effects that are **not** in the known model.
  It is shown as a separate "Unknown outcome" line and can occur during
  execution;
* `enabled=False` hides the action from `actions_for()`.

### 3. Outcomes: `OutcomeSpec` and `OutcomeForecast`

```python
OutcomeSpec(
    id="strain",
    label="Напряжение",
    description="Отношения слегка ухудшаются.",
    probability=0.14,
    uncertainty=0.18,
    hidden=False,
    tone="warning",
)
```

`tone` is a hint for the UI color (`positive`, `negative`, `warning`,
`neutral`, `unknown`).

The forecast (`OutcomeForecast`) is not a single number but a **range**:

* `low`/`high` — probability bounds;
* `confidence` — confidence (`1 - noise`);
* `known=False` — the probability is unknown;
* `hidden=True` — a hidden outcome; its real label is not shown until
  execution;
* `unknown=True` — a synthetic "unknown outcome" from `unknown_share`.

`probability_text` gives a ready-made string for the UI, for example
`~14-81% · уверенность 33%` or `вероятность неизвестна`. The ranges are
**independent** and do not have to sum to 100%: this is an estimate with
noise, not an exact probability table.

## `InteractionModel`

```python
from interaction import demo_model

model = demo_model(seed=7)
model.available_targets()          # список объектов
model.select_target("alpha")       # объект выбран, действие сброшено
model.actions_for()                # действия только выбранного объекта
model.select_action("press")       # действие выбрано
model.forecasts()                  # шумные прогнозы
result = model.resolve()           # фактический исход
model.history                      # все выполнения в этой сессии
model.snapshot()                   # сериализуемый снимок
```

Properties:

* forecasts are **stable and cached** for the pair `(target, action)`;
* execution uses a sequential `random.Random(seed)`, so the same seed and the
  same sequence of choices produce the same history;
* `select_target` resets the action and the last result;
* `clear_selection` resets only the selection; `reset` additionally clears the
  history and returns the RNG to the original seed;
* `resolve` selects an outcome by weights, and when `unknown_share` triggers,
  returns a result with `unknown=True`;
* an action without outcomes gives a neutral result "No observable effect".

### Your own content

It is enough to assemble `Target`/`ActionSpec`/`OutcomeSpec` and pass them to
`InteractionModel`. The demo set is `interaction/demo.py`; it is deliberately
abstract (subjects "Alpha"/"Beta", neutral actions and outcomes) so that it can
be replaced without changing the UI.

The screen accepts a ready model or a seed on transition:

```python
app.go("interaction", model=my_model)   # свой контент
app.go("interaction", seed=42)          # демо с воспроизводимым seed
```

## Semantic types of interactions

The screen remains domain-neutral, but for future content there are declarative
**interaction types** in
[`configs/naming/interactions/`](../../configs/naming/interactions). Each type
is described by one five-tuple:

1. `recipient_input` — what the recipient perceives;
2. `sender_output` — what the sender transmits;
3. `handlers` — handlers of both sides (`nested_automaton` or `scheme`);
4. `states` — states of both sides;
5. `surrounding_influence` — the influence of surrounding automata and the
   environment.

Eight ready types: coercion, exchange, instruction, care, ritual, recruitment,
reconnaissance, negotiation. Each has a `naming` pool for a natural Russian
name.

```bash
python3 -m naming --list
python3 -m naming --interaction coercion --count 5 --seed 7
```

This does **not** change `InteractionModel`: the five-tuple is a content
ontology for future actions/scenarios, not a new screen mechanic. The full
scheme is in [`NAMING.md`](NAMING.md).

## Former interaction screen

The screen was a thin wrapper over `InteractionModel`: three columns
(objects → actions → forecasts), mouse selection, `Enter` to execute, `R` to
reset, `Esc` to return. It was removed together with `ui/`; the forecast and
draw logic remained in `interaction/` and can be connected to any new screen.

## Boundaries

* This is **not** a system of dialogues, relations or combat checks. There are
  no requirements, consequences for the world, history or saving between runs.
* `InteractionModel` does not change `Target`/`ActionSpec`; if a future mechanic
  needs to change world state, this should be done by a separate adapter layer.
* Screen labels go through `App.t` and `ozvering_i18n`; English strings live in
  `configs/i18n/en.json`, English content in `configs/en/`. New labels are
  added to the catalog, not to screen code.
* Forecast noise is a deterministic model, not a statistical calibration. For a
  real game it can be replaced with your own resolver while keeping the
  `forecasts()` / `resolve()` contract.

## Tests

```bash
pytest -q tests/test_interaction.py     # чистая модель, без pygame
```

`tests/test_interaction.py` checks action disclosure, stability and noise of
forecasts, hidden/unknown outcomes, determinism by seed, history and snapshot.
There are no screen tests anymore: only the pure model is checked.
