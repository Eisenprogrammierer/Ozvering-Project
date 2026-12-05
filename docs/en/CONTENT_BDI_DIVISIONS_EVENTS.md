# BDI, divisions and events: character content

> **Purpose.** A practical guide to the three layers that describe a character
> and the world without editing formulas: BDI (desires, beliefs, intentions),
> 15 role divisions and runtime events. All definitions live in JSON; Python
> implements only the algorithms for reading, validation, time flow and
> selection.

> **Model boundary.** An automaton has exactly two metrics — `force` and
> `energy`. Health, wounds, sickness, fear and other conditions live in BDI
> and affect force/energy through coefficients. A campaign character dies at
> `health <= 0`, while `force = 0` means loss of influence; death by force
> remains only in the archived legacy engine.

## 1. BDI: `configs/characters/bdi.json`

The loader is `bdi.load_bdi()`; the live state is `bdi.BDIState`. The file
defines 16 canonical needs, conditions, belief predicates, intention essences
and decision weights.

### 1.1. Need

```json
{
  "needs": {
    "hunger": {
      "label": "hunger",
      "good": "food",
      "initial": 0.18,
      "growth": 0.0038,
      "threshold": 0.72,
      "force_drain": 0.06,
      "energy_drain": 0.03,
      "spillover": {"fatigue": 0.24, "health": 0.16},
      "satisfaction": {"force": 0.02, "energy": 0.08}
    }
  }
}
```

| Field | Meaning |
|---|---|
| `label`, `good` | labels for the UI and logs |
| `initial` | starting value on the `0..1` scale |
| `growth` | increase per game day (with `seconds_per_unit=1800`) |
| `threshold` | threshold after which the need starts pressing |
| `force_drain`, `energy_drain` | pressure on the metrics above the threshold |
| `spillover` | what neglect turns into: `need → growth` |
| `satisfaction` | how much force/energy satisfaction returns |

The set of 16 keys is fixed by the `bdi.NEEDS` contract: `hunger`, `thirst`,
`fatigue`, `health`, `fear`, `anxiety`, `loneliness`, `reproduction`,
`knowledge`, `creativity`, `boredom`, `status`, `spirituality`, `skill`,
`love`, `friendship`. Adding or renaming keys is forbidden — this is the model
contract; changing numbers, texts and `spillover` links is allowed.

### 1.2. Belief — a triple

A belief is always `(subject, predicate, object)`: subject-automaton,
predicate-property/relation, object-automaton. Predicates are declared in
`belief_predicates`:

```json
{
  "belief_predicates": {
    "trusts": {"label": "trusts", "inverse": "trusted_by"},
    "fears": {"label": "fears", "inverse": "feared_by"}
  }
}
```

```python
actor.believe("actor-1", "trusts", "actor-2")
actor.beliefs_about("actor-2")   # triples where the subject or object is actor-2
actor.forget("actor-1", "trusts")
```

`BDIState.believe()` replaces the previous triple with the same `subject` and
`predicate`. The inverse predicate is added only when
`strict_predicates: true`.

### 1.3. Intention — a pair

An intention is always `(target, essence)`: the object of the intention and
the essence.

```json
{
  "intention_essences": {
    "eat": {"label": "satisfy hunger", "need": "hunger"},
    "attack": {"label": "attack", "need": "fear", "belief_bonus": 0.15},
    "defend": {"label": "defend", "need": "fear"},
    "probe": {"label": "probe", "need": "anxiety"}
  }
}
```

`target` can be:

* the name of a need (`hunger`) — then `target_kind == "need"`;
* `character:<id>` or `automaton:<id>` — explicit kind;
* any other identifier — treated as an automaton.

The old tactical action kinds (`assault`, `fire`, `hold`, `rest`,
`retreat`) remain a compatible layer and are projected onto essences
(`attack`, `probe`, `defend`, `rest`, `retreat`).

### 1.4. Conditions instead of metrics

`conditions` describe sickness and wounds. They are not separate automaton
scales: they grow, are treated, press on `force`/`energy` and raise the
`health` need.

```json
{
  "conditions": {
    "sickness": {
      "label": "sickness",
      "max": 1.0,
      "progress": 0.004,
      "rest_recovery": 0.01,
      "treat_rate": 0.08,
      "work_penalty": 0.6,
      "work_floor": 0.4,
      "force_drain": 0.15,
      "energy_drain": 0.1,
      "health_need_growth": 0.008
    }
  }
}
```

### 1.5. Decision and death

`decision` sets the weights for choosing an intention: `need_weight`,
`belief_weight`, `intention_weight`, `novelty` and
`predicate_weights`. `death.metric` must be `"health"`; any other
value is rejected by the loader.

```json
{
  "death": {
    "metric": "health",
    "at_or_below": 0.0,
    "note": "A character dies when health runs out. Force, wounds and sickness are conditions of BDI and the automaton, but not a separate death threshold."
  }
}
```

### 1.6. Intentions from campaign works

A faction work can itself produce an intention doublet. To do this, in
`configs/campaigns/base/lore_factions.json` a work has `essence` and
an optional `intention`:

```json
{
  "id": "terror_bombing",
  "essence": "terrorize",
  "intention": {"target": "rival", "essence": "terrorize"}
}
```

* `essence` is an essence from `intention_essences`; the linter rejects an
  unknown one.
* `intention` refines the target and may override the essence.
* `target` understands `self`, `rival`, `strongest`, `weakest`, `any` and an
  explicit faction id. The alias resolves to the actual target of the work, so
  the same work works on either side.
* Publication happens **only on success** of the work: `perform()` puts the
  doublet into the faction leader's BDI and returns it in the `intention` field
  of the result. Failure does not create an intention automatically: an
  intention is an accepted commitment, not a log of attempts. Content can
  create it explicitly via `failure.self.intentions.push`; the rule
  `intention.when: "failure"` would require changes to Python and is deferred.
* Existing `effects.self.intentions` are not cancelled; the work's intention
  is added to them.

Thus works connect the economy, organs and leader behaviour without editing
Python. The full production set now is: **131 belief predicates** and
**99 intention essences** in `bdi.json`, **65 works** with
`essence` in `lore_factions.json`.

## 2. Divisions: `configs/characters/divisions.json`

The loader is `campaign.divisions.load_divisions()`. Divisions answer the
question "who the character is for the world": land, estate, economy,
politics, faith, ethnicity, age, sex, profession, institution, migration,
education, property, law, family. This is a role layer: it does not change
the force and energy formulas, but events, visibility and checks read it.

```json
{
  "dimensions": {
    "social": {
      "label": "estate",
      "summary": "Place in the social hierarchy.",
      "values": [
        {"id": "elite", "label": "elite", "summary": "Power by birth."},
        {"id": "middle", "label": "middle", "summary": "Craft and service."},
        {"id": "worker", "label": "worker", "summary": "Work with your hands."}
      ]
    }
  },
  "presets": {
    "germanic": {"social": "elite", "family": "clan"}
  }
}
```

Exactly 15 dimensions are defined by the `campaign.divisions.DIMENSIONS`
contract: `territorial`, `social`, `economic`, `political`, `religious`,
`ethnic`, `age`, `sex`, `professional`, `institutional`, `migratory`,
`educational`, `property`, `legal`, `family`.

* `Divisions.set(key, value)` validates the value and raises
  `DivisionError` for an unknown dimension/value.
* `validate()` with `strict: false` silently drops unknown keys;
  with `strict: true` it raises an error.
* `presets` are ready-made sets per culture. A preset does not have to fill all
  15 dimensions: sex, age and marital status are often set separately.
* `Divisions.tags()` gives `dimension:value` tags for events, and
  `snapshot()` gives labels and descriptions for the UI.

Character divisions automatically enter the context of campaign events
(`campaign.automata.AutomataCampaign._story_context`) as `divisions` and
`tags`.

## 3. Faction assets as a consequence of BDI

A faction-automaton has no independent set of role assets of its own.
`legitimacy`, `cohesion`, `supply`, `fear`, `morale`, `influence` and
`energy` are derived projections of:

* needs, traits, morale, `force` and `energy` of characters;
* integrity of network organs grouped by `kind`;
* the short-lived context of works, orders, influences and events;
* directed campaign relations (`relation_model`): trust, fear and
  respect for the commander change the choice of works and the weight of
  orders.

A faction may define its own `asset_formulas` and `asset_labels`;
a local formula takes precedence over the global registry, and the linter
checks its metrics and label. The "faction → character" order
(`order_model.orders`) writes the needs, morale and beliefs of the selected
person and the "faction → character" relation — this is the same downward
channel as interactions.

Formulas and drivers live not in Python but in
`configs/campaigns/base/automata_defaults.json` → `faction_state`:

```json
{
  "faction_state": {
    "assets": {
      "legitimacy": [
        {"metric": "characters.mean:satisfaction.status", "weight": 0.30},
        {"metric": "organs.kind:legitimacy", "weight": 0.20},
        {"metric": "context.legitimacy", "weight": 0.12}
      ]
    },
    "drivers": {
      "legitimacy": [
        {"target": "characters", "need": "status", "weight": -0.55},
        {"target": "organs", "kind": "legitimacy", "weight": 0.65}
      ]
    }
  }
}
```

`metric` reads an aggregate (`characters.mean:...`, `organs.kind:...`,
`organization.*`, `network.*`, `context.*`), and `drivers` describes how a
change in an asset is decomposed back: into a need, trait, condition,
morale, character `force`/`energy` or organ integrity. Therefore
"strengthen legitimacy" means feed people's status, support a legitimate
organ and leave a trace in the context, rather than move a separate
scale. `FactionRuntime.assets` is the live view; writing to it does not
create a second store.

Organs are connected by the `links` field, not `parent_id`: the network
allows cycles and clusters, and `campaign.fractal` computes distances,
degrees and link density. The old `subordinate`/`superior` in automaton
teams are read as network neighbours.

## 4. Events: `configs/systems/events.json`

The loader is `systems.events.EventCatalog.load()`, the runtime is
`EventEngine`. The content (texts, conditions, visibility, speed,
duration) is data; the code only filters, plays out and advances time.

### 4.1. Events are read-only

**An event is a role component, not part of the core.** This is an
architectural contract, not a wish:

* an event **produces nothing**: it has no `effects`, `apply`,
  `emit`; it does not change `force`, `energy`, needs, conditions,
  assets, beliefs or flags;
* an event **is not produced by an event**: the event queue is not a
  cause of state, and one event does not trigger another;
* an event **only reflects** processes that have already happened: it has
  `conditions` (what is visible), `visibility`, `weight`, `category` and
  `text`/`templates`;
* state is changed by works (`actions`), automaton transitions and player
  actions. If you need to narrate the consequences of a work, the event simply
  gets a condition on the already changed asset/need/belief.

Consequences:

| Place | Behaviour |
|---|---|
| `campaign.automata._advance_story_events` | only records the event in the journal, does not touch state |
| `campaign/content_lint.py` | rejects an event with `effects`, `apply` or `emit` |
| `systems/events.py` | `EventDefinition.effects` and `EventEngine.effects()` are **legacy**; the campaign does not apply them |
| `configs/systems/events.json` | historical `effects` are subject to removal; new events do not get them |

### 4.2. Event template

```json
{
  "id": "hunger_riot",
  "category": "unrest",
  "title": "Hunger riot",
  "templates": ["{actor} could not take it any more: a hunger riot broke out in {place}."],
  "weight": 1.2,
  "probability": 0.75,
  "severity": 0.6,
  "stakes": 0.7,
  "tags": ["unrest", "hunger"],
  "conditions": [
    {"kind": "need", "key": "hunger", "op": ">=", "value": 0.7},
    {"kind": "division", "key": "social", "op": "in",
     "value": ["worker", "peasant", "outcast"]}
  ],
  "visibility": {
    "scope": "faction",
    "divisions": ["social:worker", "social:peasant"]
  },
  "speed": 2.0,
  "duration": 6.0,
  "cooldown": 24.0
}
```

| Field | Meaning |
|---|---|
| `weight` | base weight in the draw |
| `probability` | individual chance after selection, `0..1` |
| `conditions` | list of conditions, combined with `AND` |
| `visibility` | who sees the event |
| `speed` | how many seconds accumulate before publication |
| `duration` | how many seconds the event remains active |
| `cooldown` | pause before this template can be selected again |

There is no `effects` field in the template: see §4.1. All an event
"does" is choose text and tone based on the current state.

The probability share is computed as
`weight × category.weight × probability`; the shares are normalized to `1`.
An event without matching conditions does not enter the draw.

The catalog contains 97 templates in 12 categories. Six of them are
asset threshold events: `mandate_crisis` (`legitimacy`),
`empty_stores` (`supply`), `broken_army` (`morale`), `myth_crack`
(`myth`), `street_panic` (`anxiety`) and `exposed_network`
(`is_compromised`). They describe a state that has already occurred and do
not create a fork by mechanics: the choice remains with the player's works.

### 4.3. Conditions

```json
{"kind": "need", "key": "fear", "op": ">=", "value": 0.6}
{"kind": "trait", "key": "courage", "op": "<", "value": 0.4}
{"kind": "division", "key": "religious", "op": "==", "value": "official"}
{"kind": "force", "op": "<=", "value": 0.2}
{"kind": "condition", "key": "wound", "op": ">=", "value": 0.5}
{"kind": "belief", "subject": "actor-1", "predicate": "trusts",
 "object": "actor-2"}
{"kind": "belief", "predicate": "trusts", "object": "faction.republic",
 "op": ">=", "value": 0.5}
{"kind": "tag", "key": "winter"}
{"kind": "asset", "key": "legitimacy", "op": "<", "value": 0.4}
{"kind": "organ", "key": "staff", "op": ">=", "value": 0.3}
{"kind": "organ_status", "key": "staff", "op": "==",
 "value": "recovering"}
{"kind": "organ_scale", "key": "agents", "object": "stealth",
 "op": ">=", "value": 0.6}
{"kind": "flag", "key": "amnesty_offered"}
{"kind": "intention", "key": "coerce", "object": "faction.republic"}
{"kind": "relation", "predicate": "trusts", "object": "faction.republic",
 "op": ">=", "value": 0.6}
{"kind": "pair_alive"}
{"kind": "opposite_gender"}
{"kind": "pair_same_faction"}
{"kind": "has_dead"}
{"kind": "actor_alive"}
{"kind": "target_dead"}
{"kind": "character_stats", "subject": "char-2", "key": "morale",
 "op": "<", "value": 0.4}
{"kind": "character_stats", "subject": "char-1", "key": "needs.fear",
 "op": ">=", "value": 0.5}
{"kind": "organization", "key": "willing_share", "op": "<", "value": 0.5}
```

The supported `kind` values are: `need`/`desire`, `trait`, `division`, `force`,
`energy`, `condition`/`sickness`/`wound`, `belief`, `tag`, `category`,
`side`, `faction`, `role`, `alive`, `actor_alive`, `target_alive`,
`pair_alive`, `actor_dead`, `target_dead`, `opposite_gender`,
`pair_same_faction`, `has_dead`, `time`, `asset`, `organ`,
`organ_status`, `organ_scale`, `flag`, `intention`, `relation`,
`character_stats`, `organization`, as well as an arbitrary context key. Operations: `>=`,
`<=`, `>`, `<`, `==`, `!=`, `in`, `not in`. The `negate: true` flag
inverts the result.

For `belief`, `tag`, `alive`, `flag`, `intention`, `relation`,
`pair_alive`, `opposite_gender`, `pair_same_faction`, `has_dead`,
`actor_alive`, `target_alive`, `actor_dead` and `target_dead` without explicit
`op`/`value`, the condition means "present/alive" and is checked as
`== true`. `actor_dead` and `target_dead` are the negation of the corresponding
`*_alive`. `pair_alive` requires living `actor` and `target`;
`opposite_gender` — known and different `actor_gender`/`target_gender`;
`pair_same_faction` — that the second participant is selected from the same
faction; `has_dead` — that the roster has a fallen character. If a numeric
threshold is given for `belief`, the strength `value × confidence` is
compared; for `relation` — the same strength for the relation predicate.
`character_stats` and `organization` read a nested path via a dot
(`needs.fear`, `mode_weights.order`). For `organ_scale`, the `key` field is the
organ id, `object` is the scale name.

### 4.4. Visibility

```json
{
  "scope": "global",
  "divisions": ["social:noble"],
  "sides": ["player"],
  "factions": ["crown"],
  "roles": ["leader"],
  "min_force": 0.2,
  "max_force": 1.0,
  "min_energy": 0.1,
  "max_energy": 1.0
}
```

`scope` can be `global`, `character`, `faction`, `hidden`. For
`character`, a viewer `id` is required; `hidden` is visible to no one. Divisions
are checked either by the `dimension:value` tag in `tags` or by the
`divisions` dictionary. Viewer force and energy are normalized `0..1` values.

### 4.5. Runtime

```python
from systems.events import EventCatalog, EventEngine

catalog = EventCatalog.load()
engine = EventEngine(catalog=catalog, seed=7)
instance = engine.trigger(context={
    "needs": {"hunger": 0.8},
    "divisions": {"social": "worker"},
    "force": 0.5,
    "energy": 0.4,
})
for event in engine.advance(1.0, context=viewer_context):
    print(event.title, event.text, event.progress)
```

`EventEngine.visible(viewer)` returns only mature and visible
instances. `advance()` advances `speed`/`duration`, removes expired
events and returns new visible ones. `snapshot()` saves time,
active events, history and cooldowns.

`EventEngine.effects()` remains in `systems/events.py` for backward
compatibility with old tests, but **is not part of the game contract**:
the campaign does not call it, and an event must not describe a write to
state. The migration is to remove `effects` from the content and from the loader.

### 4.6. Events in the campaign

`campaign.automata.AutomataCampaign` creates an `EventEngine` and periodically
calls `trigger()` with the leader's context: `needs`, `traits`, `divisions`,
`tags`, `conditions`, `beliefs`, `intentions`, `relations`, `assets`,
`organs`, `organ_statuses`, `flags`, `characters`, `organization_state`,
`priority_needs`, `goals`, `doctrine`, `turn`, `used_actions`, `force`,
`energy`, `alive`, `time`, as well as pair and roster fields: `actor_gender`,
`target_gender`, `opposite_gender`, `actor_alive`, `target_alive`,
`pair_alive`, `pair_same_faction`, `has_dead`, `fallen` and
`fallen_gender`. The names `actor`, `target`, `rival`, `fallen`,
`organization`, `rival_organization` are substituted into the text via a
separate `render_context`; condition structures do not enter the substitutions.
Records go into `story_events` and the campaign snapshot; **state does not
change** — the `effects` field in a record is always empty. The spawn interval is
`max(4.0, organization_interval_seconds × 0.5)` in scaled
seconds.

## 5. Traits and coefficients: `configs/characters/traits.json`

Traits do not add new formulas but shift the coefficients of already
existing algorithms. The `coefficients` block uses the same linear
formula `base + scale × (value - center)`:

```json
{
  "traits": {
    "endurance": {
      "coefficients": {
        "need_growth": {"base": 1.0, "scale": -0.25, "center": 0.5},
        "need:fatigue": {"base": 1.0, "scale": -0.2, "center": 0.5},
        "force_drain": {"base": 1.0, "scale": -0.3, "center": 0.5},
        "energy_drain": {"base": 1.0, "scale": -0.35, "center": 0.5}
      }
    }
  }
}
```

Supported keys: `need:<need>`, `need_growth`, `force_drain`,
`energy_drain`, `belief_weight`, `intention_weight`. An unknown key
is ignored and returns a neutral multiplier `1.0`. The same
coefficient from several traits is multiplied.

```python
from character_traits import load_traits

model = load_traits()
factors = model.coefficient_factors({"endurance": 0.9})
assert factors["energy_drain"] < 1.0
```

## 6. Checks after editing

```bash
venv/bin/python -m pytest -q tests/test_bdi.py \
  tests/test_divisions.py tests/test_events_runtime.py
venv/bin/python -m pytest -q
venv/bin/python -m campaign --list-templates
```

Quick checks in Python:

```python
import bdi
from campaign.divisions import load_divisions
from systems.events import EventCatalog

config = bdi.load_bdi()
assert len(config.needs) == 16
assert config.death["metric"] == "health"

catalog = load_divisions()
assert len(catalog.dimensions) == 15
assert catalog.preset("germanic")

events = EventCatalog.load()
assert events.eligible({"needs": {"knowledge": 0.9}})
```

## 7. What remains code

* growth, decay, `spillover`, pressure and recovery formulas;
* validation of the contract of 16 needs, 15 divisions, the triple/pair;
* condition filtering, probability normalization, event timing;
* state serialization and compatibility of the old
  `health`/`sickness`/`wound` fields.

Everything else — texts, numbers, thresholds, predicates, essences, divisions,
presets, events and coefficients — remains in JSON.
