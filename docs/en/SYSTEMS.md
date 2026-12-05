# SYSTEMS.md — environment, playwright and events

> **Status.** Pure Python layer without pygame. It does not depend on the legacy
> combat layer, is not wired into the UI automatically and does not touch the
> `automata/` editor. All behaviour is defined by JSON configs from
> [`configs/systems/`](../../configs/systems): `environment.json`, `events.json`,
> `playwright.json`; character names come from `configs/naming/people.json`.

The [`systems/`](../../systems) package adds two standalone system automata and a
shared event catalog:

| Layer | Automaton | Purpose |
|---|---|---|
| `systems/environment.py` | 13 natural features | the battlefield as a set of automata that can be interacted with via `Target`/`ActionSpec`/`OutcomeSpec` |
| `systems/playwright.py` | "Playwright" | episodically and stochastically nudges actors toward deeds with dramatic consequences |
| `systems/events.py` | event catalog | 97 events and 194 text templates; substitutes character and organization names automatically |
| `naming/people.py` | name generator | 21 real cultures and 19 fantasy themes |

The shared primitive is `systems.core.SystemAutomaton`: an ordinary
`automata.model.Automaton` plus the current state and a transition history. The
environment and the playwright use the same `fire(event)`, `set_state(id)` and
`snapshot()` protocol, so their behaviour stays structural rather than a set of
special cases.

## 1. Environment as an automaton

`EnvironmentCatalog` loads `environment.json`. The distribution ships 13 features:
`river`, `ravine`, `swamp`, `forest`, `mountain_pass`, `storm`, `wildfire`,
`ruins`, `fog`, `cave`, `snowfield`, `crossroads`, `spring`. They have 40 states
and 46 actions.

Each feature contains:

* `states` — automaton states (the first state in the config is the initial one);
* `transitions` — transitions with `source`, `target`, `event` and a weight;
* `actions` — interactions available to an actor;
* `drift_chance` — probability of drift per tick (taken from the catalog by
  default).

A state can change the availability of actions and the outcome probabilities:

```json
{
  "id": "flood",
  "name": "Flood",
  "description": "The river has burst its banks; the ford is hidden under muddy water.",
  "difficulty": 0.9,
  "passable": false,
  "tags": ["hazard", "barrier"],
  "outcome_bias": {"crossed": 0.2, "swept": 2.0, "lost": 1.5},
  "blocked_actions": ["ford"],
  "uncertainty": 0.15
}
```

An action is described as an ordinary `ActionSpec`; outcomes may carry arbitrary
numeric/string `effects` and an optional `next_state`:

```json
{
  "id": "build_bridge",
  "label": "Build a crossing",
  "description": "Tie logs and ropes together so the crossing becomes reliable.",
  "outcomes": [
    {
      "id": "built",
      "label": "Crossing ready",
      "probability": 2.5,
      "tone": "positive",
      "effects": {"progress": 1.0, "time": 1.0, "noise": 0.3},
      "next_state": "bridged"
    },
    {
      "id": "washed_away",
      "label": "Crossing washed away",
      "probability": 1.0,
      "tone": "negative",
      "effects": {"time": 1.0, "lost": 0.2},
      "next_state": "flood"
    }
  ]
}
```

`effects` deliberately do not mutate an unknown actor: the environment returns
them to the calling code. That keeps the system layer compatible with any
runtime — `campaign.agent_model.Character`, an organization or a future actor.

### API

```python
from systems.environment import EnvironmentCatalog, EnvironmentRuntime

catalog = EnvironmentCatalog.load()
runtime = EnvironmentRuntime(catalog, seed=7)

feature = runtime.feature("river")
print(feature.machine.current)       # calm
print(feature.state().name)          # Calm current

target = feature.as_target()         # interaction.Target
result = runtime.interact("actor-1", "river", "ford", seed=7)
if result is not None:
    print(result.text)
    print(result.effects)            # {"progress": 1.0, "fatigue": 0.15, ...}
    print(result.state_before, result.state_after)

shifts = runtime.tick()              # drift of all features
```

`EnvironmentRuntime` is deterministic by seed. An explicit `seed=` on
`interact()` fixes the `InteractionModel`, while `tick(seed=...)` fixes the local
drift RNG. Actions blocked by the state return `None` even before the outcome is
resolved. If an outcome contains `next_state`, the feature's state changes
automatically.

## 2. Playwright

`Playwright` is a system automaton with the states `dormant → watching →
tempting → pushing → withdrawing → dormant`. It does not give orders: it
periodically evaluates the available candidates and offers the actor a
temptation.

### Scoring

Four components in the range `[0, 1]` are computed for a candidate:

| Component | Meaning |
|---|---|
| `uncertainty` | how unpredictable the outcome is |
| `coherence` | how much the deed follows from character and context |
| `novelty` | how much the deed differs from recent nudges |
| `stakes` | how high the cost of a mistake is; accounts for the stakes of the actors involved |

The final score is a weighted sum with normalized weights:

```text
total = Σ weight[k] * component[k]
```

In `configs/systems/playwright.json` the default weights are:
`uncertainty=0.28`, `coherence=0.24`, `novelty=0.26`, `stakes=0.22`.
Novelty is additionally reduced after similar and especially repeated nudges:

```text
novelty = base_novelty
          * (1 - novelty_decay * similarity)
          * (1 - repetition_penalty * exact_repeat)
```

The choice is not rigid: candidates are sorted by `total`, those below
`min_score` are discarded, and then they are selected via softmax with
temperature. A small `exploration` allows occasionally choosing a candidate that
is not the strongest — this is a temptation, not a dictate.

### Episodes

`episode_chance` sets the probability that a tick becomes an episode at all.
After a nudge, `cooldown` kicks in, so the playwright does not fire every tick.
The distribution ships: `episode_chance=0.38`, `cooldown=2`, `temperature=0.32`,
`novelty_decay=0.55`, `repetition_penalty=0.60`, `min_score=0.18`,
`exploration=0.05`.

18 templates define actions such as a secret deal, betrayal, a challenge to a
leader, sacrifice, the start of a war, peace, the revelation of the truth,
revenge, a claim to the throne and a pact with the enemy. A template contains an
`event_id`, so a nudge immediately gets its text from the event catalog.

### API

```python
from systems.events import EventCatalog, EventTextGenerator
from systems.playwright import DramaActor, Playwright, PlaywrightConfig

config = PlaywrightConfig.load()
events = EventTextGenerator(EventCatalog.load(), seed=7)
playwright = Playwright(config, seed=7, event_generator=events)

actors = [
    DramaActor("a", "Anna", "Order", tags=("war", "ambition"), stakes=0.8),
    DramaActor("b", "Boris", "Guild", tags=("trade", "secret"), stakes=0.6),
    DramaActor("c", "Vera", "Council", tags=("power", "duty"), stakes=0.4),
]
candidates = playwright.spawn_candidates(actors)

for turn in range(20):
    push = playwright.tick(turn, actors, candidates)
    if push is not None:
        print(push.turn, push.candidate.action, push.score.total)
        print(push.text)
```

`spawn_candidates()` builds candidates from pairs of actors and templates,
limiting their number to `max_candidates`. `score()` returns a `DramaScore` with a
breakdown by component, `choose()` performs the stochastic selection, and
`snapshot()` returns the automaton state, the config and the history.
`DramaActor.from_character(character)` is an adapter for
`campaign.agent_model.Character` without importing the campaign model.

## 3. Event catalog

`EventCatalog` loads `events.json`: 12 categories, 97 events and 194 templates.
Each event contains two text variants; all templates use at least one character
or organization name slot.

The event runtime is `EventEngine` and `EventInstance` in the same module. An
event is available if its `conditions` are met (need threshold, division, trait,
state, force/energy, faction) and its `cooldown` has elapsed; then
`weight × category.weight × probability` is rolled. An active event lives for
`duration` seconds, its `visibility` limits the circle of observers, and `speed`
sets the pace of the effect. `effects` change `force`/`energy`/`needs`/
`conditions`. In the automata campaign, `AutomataCampaign` advances the engine on
its own interval and shows active instances in the journal.

| Category | What it covers |
|---|---|
| `life` | birth, growing up, marriage, upbringing, illness, death, funeral, return |
| `choices` | vocation, training, friendship, betrayal, secret, sacrifice, temptation, exile |
| `society` | peace treaty, uprising, law, trial, festival, resettlement, famine, plague |
| `war` | declaration of war, siege, raid, truce, desertion, feat, captivity, after the battle |
| `economy` | trade route, harvest, shortage, debt, inheritance, crash, caravan, mine |
| `disaster` | flood, fire, earthquake, epidemic, landslide, shipwreck, steppe fire |
| `crime` | theft, murder, fraud, punishment, exile, conspiracy, corruption, smuggling |
| `discovery` | relic, new land, ancient text, invention, medicine, hidden truth |
| `mystery` | prophecy, vision, disappearance, curse, portal, cult, revelation |
| `romance` | first and forbidden love, courtship, jealousy, elopement, breakup, old love |
| `culture` | song, theater, archive, heresy, patronage, legend |
| `politics` | alliance, elections, reform, ultimatum, coronation, succession, diplomacy |

Slots: `{actor}`, `{target}`, `{child}`, `{rival}`, `{organization}`,
`{rival_organization}`, `{place}`, `{object}`, `{cause}`, `{consequence}`,
`{amount}`. If the context is not provided, `EventTextGenerator` creates it
itself: it takes names from `naming.people`, organization names from
`naming.NameGenerator`, and places/objects/causes from built-in pools. Missing
slots are filled with safe fallback values.

```python
from systems.events import EventCatalog, EventTextGenerator

catalog = EventCatalog.load()
events = EventTextGenerator(catalog, seed=7)

event = events.render(
    "marriage",
    context={
        "actor": "Anna",
        "target": "Boris",
        "organization": "Order",
    },
    seed=11,
)
print(event.title, event.category)
print(event.text)

random_event = events.generate(category="war", seed=3)
many = events.generate_many(count=5, tags=["secret"], seed=3)
```

Event selection accounts for `weight`, `stakes` and the category weight. The same
`seed` yields the same text; an explicit `context` replaces only the slots passed
in, while the remaining names are generated deterministically.

## 4. Character names

`naming.people.PersonNameGenerator` is a separate layer that does not change the
seven automaton classes and eight interaction types from `naming`. The config
contains 21 real cultures (`anglo`, `arabic`, `celtic`, `chinese`, `french`,
`germanic`, `greek`, `hebrew`, `iberian`, `indian`, `italian`, `japanese`,
`korean`, `mesoamerican`, `nordic`, `persian`, `polynesian`, `russian`,
`swahili`, `turkic`, `yoruba`) and 19 fantasy themes (`high_elf`, `dark_elf`,
`wood_elf`, `dwarf`, `orc`, `halfling`, `fae`, `dragonkin`, `tiefling`,
`undead`, `celestial`, `shadow`, `frost_kin`, `sea_folk`, `sand_nomad`,
`rune`, `steampunk`, `cyberpunk`, `cosmic`).

```python
from naming import PersonNameGenerator

generator = PersonNameGenerator(seed=7)

real = generator.real(culture="russian", gender="f", seed=11)
fantasy = generator.fantasy(theme="cyberpunk", seed=11)
mixed = generator.generate_many(count=12, seed=11)

print(real.full, real.culture, real.gender)
print(fantasy.full, fantasy.theme)
```

Real names account for culture, gender and the "family — given" order where that
is customary. Fantasy themes use their own pools of given names, family
names/nicknames and patterns. Gender is strict: male names are taken only from
`given.m`, female ones only from `given.f`; there is no shared pool.
`generate_many()` is deterministic by seed and tries not to repeat full names.

`configs/naming/policies.json` defines rules per faction: the Empire receives
only European cultures with a raised weight for Germanic, the Republic and the
Trade Planet receive any names without epithets, and the Cult of Earth receives
only religious nicknames (`style = "epithet"`, empty `given`/`family`). The policy
is selected via `faction_id` or `storyline_id` and is used by the campaign preset
and the identity editor. The layer is pure: no pygame and no Russian morphology —
names are returned as a ready string in the nominative case.

## 5. CLI

```bash
# environment
python3 -m systems --list
python3 -m systems --environment river
python3 -m systems --environment river --interact ford --seed 7
python3 -m systems --environment river --tick 5 --seed 7
python3 -m systems --environment --feature river --json

# events
python3 -m systems --event birth_child --seed 7
python3 -m systems --event --category war --count 3 --seed 7
python3 -m systems --event --tags secret risk --count 3 --seed 7

# playwright
python3 -m systems --playwright --turns 20 --seed 7
python3 -m systems --playwright --turns 12 --seed 7 --json

# character names
python3 -m naming --person --count 5 --seed 7
python3 -m naming --person --culture russian --gender f --count 3 --seed 7
python3 -m naming --person --fantasy high_elf --count 3 --seed 7
python3 -m naming --list-people
```

`--list` shows environment features, event categories and playwright templates.
`--json` prints the structured result. The playwright demo creates four actors
from the name generator and plays a given number of ticks, so the same `--seed`
yields the same sequence of episodes.

## 6. Boundaries

* The environment does not replace the `core41` arena and is not a physical
  terrain model. It is a content layer of interactions: effects are returned but
  not applied to an unknown actor.
* The playwright does not guarantee a "good story". It formalizes temptation
  through four components and a stochastic choice; the resulting dramaturgy
  depends on the quality of the templates and the context.
* Event texts are data-driven blanks; the Russian originals and their English
  copies live in `configs/systems/events.json` and
  `configs/en/systems/events.json`. They are not checked syntactically;
  grammatical constraints are reduced by choosing neutral wording.
* All layers are deterministic by seed, but the order of `tick()`/`interact()`
  calls is part of the state. For a reproducible scenario the seed must be passed
  explicitly.
* The layer does not import pygame or the legacy combat core; the checks are
  `tests/test_systems.py`, `tests/test_people.py`.
