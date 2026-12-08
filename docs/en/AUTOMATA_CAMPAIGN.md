# Automata campaigns

> Lore campaigns "Empire", "Republic", "Cult of Earth" and "Trade Planet".
> The unit of simulation is a faction-automaton, not a company and not a squad.
>
> **Status of the work model.** Campaign work has been brought to the canon of
> [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) §2.1/§2.2/§3.3/§5:
> capability → `Work` → recipient's handler → `WorkReport` →
> projections. Named works are preserved as capability templates;
> the effect is computed by
> `configs/campaigns/base/handlers/*.json`. The daily world so far remains a
> separate pipeline (phase 4b). The main free-mode flow runs on
> `campaign/core41_world.py` based on `core41` automata 4-2-1; the
> transitional facades (``free_facade``, ``free_characters``, ``free_time``)
> have been removed, while the compatible ``WorldEngine`` (`world.py` +
> `world_*.py`) and the ``world_campaign.py`` adapter remain for
> ``CampaignEnv``, parity tests and ``free_start_entry``. Coalitions are
> cancelled as a free-mode layer; LOD is deferred indefinitely; storyline
> chapters are not implemented. There are no finale scenes (win/lose/neutral)
> — project invariant. The intraday tick A5 is implemented via
> `campaign/core41_world.py`. Status —
> [`WORK_MECHANIC_PLAN.md`](../history/WORK_MECHANIC_PLAN.md) §2, analysis —
> [`WORK_MECHANIC_GAP.md`](../history/WORK_MECHANIC_GAP.md) §0.1.

## 1. What is modelled

Four faction-automata operate in the campaign simultaneously. Inside each
faction there is an organization of participants and a set of **organ-automata** —
headquarters, intelligence, propaganda, medicine, the financial department and so on.
An organ is not a separate faction: it performs the works of its faction
and has its own life cycle (formation → in service → strain
→ recovery/disbandment).

| Side | Faction | Title (masc.) | Title (fem.) | Template |
|---|---|---|---|---|
| `red` | Empire | emperor | empress | `configs/campaigns/empire_campaign.json` |
| `blue` | Republic | speaker of parliament | speaker of parliament (female) | `configs/campaigns/republic_campaign.json` |
| `green` | Cult of Earth | high priest | high priestess | `configs/campaigns/cult_campaign.json` |
| `amber` | Trade Planet | general director | general directress | `configs/campaigns/corporation_campaign.json` |

The title forms are stored in `role_title_base` and `role_title_female`; the organization
stores the same `leader_title_base` and `leader_title_female`. After
the identity editor, `apply_player_identity()` chooses the form by `gender` and
passes it into the scenes as `{player_role_title}`, so a female player
sees "empress" rather than "emperor".

Common definitions of factions, posts, goals, assets, organs and works are stored in
`configs/campaigns/base/lore_factions.json`; the templates connect them through
`factions_path`. The player and the opponent are set by the fields `player_side`,
`enemy_side` and `faction_slots`, so the same model is used
by all four campaigns.

Data sets by faction:

| Faction | Organs | Works |
|---|---:|---:|
| Empire | 12 | 11 |
| Republic | 11 | 10 |
| Cult of Earth | 9 | 9 |
| Trade Planet | 10 | 11 |

Every work references an organ through `organ_id`. A separate organ may
have no work of its own: it remains part of the structure and is counted in
the campaign codex.

Organs live in two projections. The `links` field defines a **network** of bilateral
connections, for example `Panzerwaffe ↔ Wehrmacht ↔ Imperial Staff`: the network may
contain cycles, clusters and isolated nodes. `organ_links()` returns
neighbours, `organ_degrees()` — the degree of a node, `network_density()` — the density of
connections, `validate_organ_network()` — data problems.

The `parent_id` field defines a **tree**: `organ_children()`, `organ_roots()`,
`organ_depth()`, `organ_descendants()`; a cycle of parents is a data error.
On a tick the child is pulled towards the parent (`organ_parent_pull`), and the parent
hears the average state of the children (`organ_child_pull`). Both fields can be combined:
the network remains egalitarian, the tree adds nesting.

An organ may have **scales of its own**: `scales` (current values) and
`scale_targets` (goals), for example `"stealth": 0.62`. The scales tick with
`organ_scale_recovery`; if a child has no target of its own, it inherits the
parent's current scale. Effects write `organs.<id>.scales`, conditions
read `kind: organ` with the `scale` field, events — `kind: organ_scale`,
the snapshot preserves the values.

An organ also has a **permanent support** `support` (0..0.5). Reinforcement
(`reinforce`) adds `+0.18`, resupply (`resupply`) — `+0.12`,
reform (`reform`) — `+0.08`, while a purge (`purge`) takes away `-0.15`.
`support` enters the integrity target (`organ_target`) and over a daily tick
decays by `organ_model.organ_support_decay = 0.01`. That is why the investment
does not dissolve in a single tick: the organ holds above the baseline longer,
and a healthy network supports the faction's assets more strongly. `support` is stored
in the organ snapshot and restored from a save.

## 1.1. Executable automata

The life cycle of a faction and of an organ is data, not Python code:

* `configs/campaigns/base/automata/faction_default.json` — latency →
  mobilization → campaign → legitimacy crisis → collapse;
* `configs/campaigns/base/automata/organ_default.json` — formation →
  in service → strain → recovery/disbandment.

Schema 2: `id`, `kind` (`faction`/`organ`/`subfaction`), `initial`,
`states` with `on_enter`/`on_tick`/`transitions`, `handlers`, `inputs`.
Transitions check `when` through `campaign/conditions.py`, effects enter
`campaign/effects.py`; priority resolves conflicts. `campaign/preset.py`
builds the editor graph from the same definition, so the codex and the core
do not have two different automata. `automata/model.py` remains the display
format.

`AutomataCampaign._tick_machines()` is called from
`_tick_organizations()`: the machines of factions, subfactions and all organs
receive a context (`faction`, leader, `turn`, organ/subfaction) and one
transition per tick. States and history enter the snapshot under the key `machines`;
old saves without it are loaded from the initial states. The linter checks
`configs/campaigns/base/automata`.

#### Choosing an automaton

The choice is determined entirely by data and goes from the particular to the general:

| Object | Selection order |
|---|---|
| Faction | `faction.automaton` → `faction.default` |
| Subfaction | the subfaction's `automaton` field → `subfaction.default` |
| Organ | `organ.automaton_id` → `organ.<kind>` → `organ.default` |

`StateMachineCatalog.first(kind)` deliberately prefers the file with the id
`<kind>.default`: the common automaton is a compatibility contract, not the first file
in alphabetical order. Specialized files simply lie nearby and are selected
by reference. Thus adding `faction.empire.json` does not change the behaviour of old
presets and test fixtures that have no `automaton` field.

The production `lore_factions.json` defines:

* `faction.empire`, `faction.republic`, `faction.cult`, `faction.trade`
  for the four top-level automata;
* `subfaction.orthodox`, `subfaction.moderate`,
  `subfaction.revisionist` for the six internal factions of the Empire and
  the Republic;
* `organ.command`, `organ.coercion`, `organ.intelligence`,
  `organ.legitimacy`, `organ.maintenance`, `organ.information`,
  `organ.care`, `organ.meaning`, `organ.exchange`, `organ.support`
  for organ archetypes.

The Empire and the Republic each received three subfactions with `share`, their own
assets (`influence`, `cohesion`, `grievance`, `legitimacy`) and
`organ_ids`. The shares inside a faction do not have to add up to one:
`share` is a weight of influence, not a rigid distribution of seats.

### 1.2. Subfactions

A faction may declare `subfactions`:

```json
"subfactions": [{
  "id": "orthodox",
  "label": "Ортодоксы",
  "share": 0.45,
  "assets": {"influence": 0.6, "grievance": 0.2},
  "automaton": "subfaction.default",
  "organs": ["inquisition", {"id": "censor", "name": "Цензура"}]
}]
```

`SubfactionRuntime` stores the share, its own assets and references to organs.
Rows in `organs` reference the faction's organs, objects add a new
organ and mark it with `subfaction_id`. Works and automata write assets
through `effects.subfactions.<id>.assets`, conditions read
`kind: subfaction`, metrics — `subfactions.<id>.<asset>` and
`subfactions.mean|max|min:<asset>`. Assets and the state of the automaton enter the
snapshot. The states of subfaction automata have `on_enter` effects, so a
state transition changes the faction's assets. Organization support and subfaction shares
remain in the runtime and the snapshot (`organization_snapshot`,
`subfactions`), but the main screen does not duplicate them: on the left there is now the world map
and information about the selected faction. Subfactions are checked as part of
`python -m campaign.content_lint`.

### 1.3. Semantic geometry

The world does not use a single absolute coordinate system. Organs form a
**metric graph**: nodes have no `x/y`, there are only edge lengths,
the cyclic order of neighbours and the turn angles between adjacent
half-edges. `layout` remains a projection for the editor and is not read by game
calculations.

The geometry is defined by the `geometry` block of a faction or by the top-level
`geometry.<side>` in `lore_factions.json`:

```json
"geometry": {
  "schema": 1,
  "model": "metric_graph",
  "dimension": 2,
  "composition": "shortest_path",
  "edges": [
    {"from": "imperial_staff", "to": "wehrmacht", "length": 1.7}
  ],
  "orientation": {
    "imperial_staff": [
      {"to": "abwehr", "turn": 1.2},
      {"to": "wehrmacht", "turn": 1.6}
    ]
  }
}
```

Far distances are not stored: they are the sum of the lengths of the shortest path.
A local angle is read from the order of neighbours, while a far direction
is unfolded along the canonical geodesic. Path ties
are resolved lexicographically, so the result is deterministic. In
cycles, different geodesics may yield different far angles; the core fixes
one canonical geodesic and documents this as the behaviour of stage B.

The campaign API:

```python
campaign.geometry("red")                       # MetricGraph
campaign.geometry_distance("red", "staff", "field")
campaign.geometry_path("red", "staff", "field")
campaign.geometry_angle("red", "staff", "field", "rear")
campaign.geometry_bearing("red", "staff", "field", "rear")
```

Work conditions understand `kind: distance` (`from`, `to`, `op`, `value`) and
`kind: angle` (`node`, `from`, `to`, `op`, `value`). The linter checks
both kinds and the geometry itself. Without the `geometry` block a compatible
mode works: topology from `links`, unit lengths, equal angles.

The `duration` of an edge is accepted and added to `travel_time`, but for now it is not
physical time. Local bases, holonomy, clocks and
causality are the next stages; the full description is in
[`AUTOMATA_GEOMETRY.md`](AUTOMATA_GEOMETRY.md).

The same `MetricGraph` describes the world of factions. The `map` block at the top level
of `lore_factions.json` defines the sides as nodes and neighbourhood edges with lengths;
`campaign/automata_support.py` builds `world_map` from it. The map nodes on
the screen are laid out in rings away from the player — this is a drawing projection, not
campaign data. The player opens a node only with a visible piece of news and not
before its `release_at`; a report that has been read changes one metric but does not
open the node.

## 2. Launch and saving

`AutomataCampaign` in `campaign/automata.py` is the facade; the implementation is decomposed
along seams into `campaign/automata_core.py` (initialization, factions, geometry,
clock and time), `automata_actions.py` (actions and interactions),
`automata_processes.py` (processes, slots and effects), `automata_ai.py`
(AI and autoplay), `automata_characters.py` (agency and goals),
`automata_orders.py` (faction orders), `automata_reports.py` (reports,
decisions, intercepts) and `automata_snapshot.py` (snapshot and audit). Common
constants and helpers are in `automata_support.py`; the public API and aliases
`interact_*`/`to_dict` are preserved. The player's knowledge layer is a separate
`campaign/intel.py`: it stores only known metrics and map nodes and
does not read live assets.

Storylines are stored in `configs/storylines/<faction>_campaign.json`. Lore
storylines have `identity_editor: true`: after choosing a role and faction,
`IdentityEditorScreen` opens. The player sets a name, gender, origin,
vocation, value, weakness and main character trait; the screen shows
a full description of each option and its influence on needs and traits.
"Start campaign" passes the profile to `App.start_storyline()`, which
applies it to the preset through `CampaignPreset.apply_player_identity()`.

At start `App.start_storyline()` sees `scenario.mode = "automata"`,
creates `AutomataCampaign` and opens `AutomataScreen`. The screen shows:

* a map of the known world: faction nodes and distance edges, opened
  by news;
* information about the faction selected on the map — only those assets that
  the player has already learned from read reports;
* the player's available works, the executing organ, the price, the target and the cooldown;
* a description of the selected work in a separate "Selected work" block: the text of
  the effect, the organ and its integrity, the target;
* a detailed log: chance, roll, success/failure, attack and defense;
* the campaign outcome and a button to accept it;
* a "Network" button — a grid of the own faction's organs with automaton actions;
* a "Codex" button — "Characters" and "Automata" tabs with scrolling.

The player knows the starting assets of the own faction immediately; this is the initial point, not
an update from the simulation. After that a metric changes only when the
player has read a report or opened an intercept, and only for the asset
that this report concerns. If the budget was not reported, the budget on
the screen does not change. The map follows the same rule: a node is opened by a
visible piece of news after `release_at`, while a read report does not open the node.

In the screen header one can see the goal from `scenario.outcome`, the rate of the ruling
subfaction, the defeat thresholds, the progress of both sides, the risk warning
and the balance bar. The story is not defined by scenes or choices in the data:
every work, interaction and decision on a report leaves a fact in
`AutomataCampaign.narrative`. `campaign/chronicle.py` groups these facts
into episodes by an explicit cause (`id`/`cause_id`) and assembles the text from the fields of
the record with language templates
`configs/campaigns/base/chronicle_phrases.json`; the screen feed shows the
chronicle together with background news without duplicates. The starting summary and the finale
(`chronicle.briefing_slides` / `ending_view`) are also computed from
the state. The invariant is in
[`NARRATIVE_INVARIANT.md`](NARRATIVE_INVARIANT.md), open works —
in [`TODO.md`](TODO.md).

"Continue" in the main menu selects only compatible saves: a snapshot of
automata, strategies or the world. Legacy military snapshots without these branches are not
opened and cannot return the player to the "Valley-1" map; in the saves menu
they are marked as incompatible.

The codex is built from the already assembled preset: it shows all characters
(faction, post, biography, leading traits and needs), faction
automata and organs with their states and transitions. If the campaign is running,
the record of the **own** faction can be strengthened right in the codex: for a character
promotion, reward, reassurance and interrogation are available, for an organ — reinforcement,
reform, purge and resupply. The action occupies the initiator's personal slot and
is applied when the process completes; records of other factions remain only
for viewing. Political actions on the own character are forbidden: the codex does not
allow applying `promote`, `reward`, `reassure` or `interrogate` to oneself
until the interaction explicitly allows `allow_self`. The exception is
personal care `feed`/`rest`/`treat`: they are created for oneself. The set of actions is defined in
`character_interactions` and `organ_interactions` of the preset.

The screen `view/screens/automata_network.py` shows the same campaign as a
**grid** of egalitarian organs. The root card is the player's faction, below
the nodes are laid out in a grid, and the lines are drawn from the `links` data; the selected
node highlights itself and its neighbours. The network displays **only the own
faction**: organs and characters of other factions cannot be selected or strengthened,
`select_faction()` returns `False` for another side. A click on an organ
from the "PERSONNEL" tab switches the screen back to "INFLUENCE", so
strengthening an organ does not throw the player into the personnel list.

The right panel switches between the "AUTOMATA", "INFLUENCE" and
"PERSONNEL" tabs:

* "AUTOMATA" — commands of the selected organ to other automata of its network.
  After choosing a command, the target is selected by clicking on a node of the graph. The basic
  set (`coordinate`, `transfer`, `directive`, `escalate`) is defined by
  `automaton_interactions`: `relation` restricts the targets (`any`,
  `linked`/`neighbor` — neighbours in the network, `same_kind` — nodes of the same type;
  the old `subordinate`/`superior`/`peer` are read as network links), while
  `source_integrity` and `target_integrity` describe the exchange of integrity;
* "INFLUENCE" — the player's interactions with the selected organ (`reinforce`,
  `reform`, `purge`, `resupply`), its integrity and state;
* "PERSONNEL" — a list of the faction's characters with post, organ and morale;
  for the selected person `promote`, `reward`, `reassure`,
  `interrogate`, `transfer` are available (the set is defined by `character_interactions`).
  For a transfer the target organ is selected by clicking on a node of the graph.

The campaign runs in **real time**. It has no "end turn" button:
the game clock (`advance_time(dt)`) continuously moves time, launches the
AI response and the tick of organizations. The `1×` scale equals a physical second; the
"Speed up" button raises the multiplier to the next value from `realtime.speeds`
(by default `1, 2, 4, 8, 16, 32`), while a separate "Slower" button
cancels one acceleration. `slow_down()` returns the previous multiplier,
`reset_speed()` — to `1×`. It is impossible to go below `1×`, to pause or to
roll back time: `set_speed()` rejects values below the minimum
level. For long waits there is a separate **emulation**: the player chooses a step
(hour, day, week, month, year), and `advance_simulation()` skips this
game time without a speed multiplier. The simulation can be paused and
continued from the same place; the organizational tick is then triggered
several times during a long step, while work, AI, events and processes are computed
over the whole interval.

The intervals are also set in `campaigns/base/automata_defaults.json`:

| Parameter | Default | Meaning |
|---|---|---|
| `cycle_seconds` | `86400` | campaign cycle (`turn` counter), physical day; the old key `turn_seconds` is read as an alias |
| `ai_interval_seconds` | `43200` | AI step of other factions (12 game hours) |
| `organization_interval_seconds` | `86400` | tick of organizations and outcome check |

The pace is deliberately slow: in the first seconds after the screen opens
assets should not change dramatically. Each character has personal
slots, not a common pool of side actions: work occupies the executor's slot
for the entire duration of the process, the cost is charged at launch, the effect is
applied at completion. `effect_scale` in lore templates equals `0.12`
(and `asset_relax` — `0.03`), so one work shifts an asset by a few
hundredths, not by percentages. Accelerating the campaign changes only the speed of
observation: `1×` still equals a physical second, and the intervals
remain game intervals.

The capacity of personal slots is defined by data: a post in `lore_factions.json` may
specify `slots`, otherwise `action_process.character_slots`
is used (default `1`). The leader and the chief of staff in lore templates have two
slots each, other posts — one. A side no longer has a common pool:
`slot_state(side)` returns a summary by characters (sum of capacities,
occupancy and cards), while `character_slot_state(character_id)` — the slots
of a specific executor. Work is started through
`start_action(side, action_id, executor_id=...)`; without an explicit executor
the best character with a free slot is chosen. If there are no free slots,
the work does not start.

Slots are visible in `slot_cards(side, character_id=None)`: an occupied card
contains the process, the remainder and the progress, a free one — only the number. The player
can cancel an active process through `cancel_action(side, process_id)`:
the slot is freed, `action_process.cancel.penalty` withholds a share of the price,
the rest is returned, the reason and `forfeited` enter the process record.
Automatic cancellation due to changed conditions still returns the
price in full. Completions with equal `finish_at` are processed by
`(finish_at, seq)`, so the order does not depend on lexicographic
comparison of `process-10` and `process-2`; old snapshots without `seq` receive a
number from `id`.

The action budget no longer exists: `actions_left`, `actions_per_cycle`,
`actions_per_turn` and `action_interval_seconds` are removed from the state, snapshot,
templates and UI. The canonical names of time are `cycle_seconds` and
`cycle_limit`; `turn_seconds` and `max_turns` remain aliases for
old snapshots. Works, automaton commands, influence on organs, influence on
characters and transfer occupy the initiator's personal slot and **do not end the
cycle**. The AI at every `ai_interval_seconds` starts
`ai_model.works_per_tick` works (one by default) in free slots
of its characters; long works complete together with the player's works.
The `works_per_tick` limit prevents the AI from occupying the whole staff in one interval.

An order given in chat follows the same path as a click on a work:
`ActionBridge` calls `start_action`, chooses an executor with a free
personal slot and creates a process. The hero does not substitute the executor
automatically; an order to a subordinate occupies the slot of exactly that
subordinate. The instant `perform` remains only a legacy path for
old calls and tests.

### 2.1. File audit of statistics

The campaign writes a detailed log to `campaign_stats.log` in the project root.
It is JSON Lines: one object per line, without output to the console. The log is needed
to analyse why assets grow or fall, instead of guessing from a single
number on the screen. The file is rotated at 16 MB (two archive copies), so
a long game does not occupy the whole disk.

The settings are in the `debug` section of the file
`configs/campaigns/base/automata_defaults.json`:

```json
"debug": {
  "stats": true,
  "stats_path": "campaign_stats.log",
  "stats_formulas": true,
  "stats_characters": true,
  "stats_actions": true,
  "stats_effects": true,
  "stats_outcome": true,
  "stats_verbose_report": false
}
```

Environment variables take precedence over the config: `OZVERIN_STATS=0` disables the audit,
`OZVERIN_STATS_LOG=/path/to/file.log` changes the path. Tests do not write
the audit by default; checks of the log itself enable it explicitly.

Log events:

* `campaign_start` — seed, sides, faction composition, model, content;
* `tick` — a slice after the organizational tick of each faction: assets
  `assets_before`/`assets_after`, `asset_deltas`, context, organization,
  character summary and `breakdowns` — the decomposition of each asset into
  metric, weight, value and contribution;
* `bdi` — the life of one character per tick: `interval_seconds` (how much
  game time has passed), `simulated_seconds` (how much of it the BDI actually
  lived through), the `routine` block (service, covered needs, sleep time),
  morale, force and energy with maxima, needs, states and deltas;
* `work` — the chance formula (`base`, `slope`, attack, defense, difference,
  `relation_shift`, logit, chance, roll), modifiers (`readiness`,
  reuse, executor), price, applied projections and
  asset deltas of both sides;
* `effect_pulse` — a pulse of a deferred effect: pulse number, share,
  circumstances multiplier, final scale and applied projections;
* `process_start`/`process_finish` — a process of work or interaction:
  slot, duration, target, price, status and a brief summary;
* `ai_choice` — the work chosen by the AI, weights of alternatives and free slots;
* `report_issued` — a report of the source: side, recipient, character and
  post, topic asset, true and perceived value, confidence,
  band and its place (`band_index`/`band_count`), frame, intention/motive
  and text;
* `report_choice` — a decision on a report: choice, correctness of the source, forgery,
  truth band, changes of BDI/relations and the final text; there are no direct
  asset changes here;
* `memory_spread` — a rumour about the outcome of a report reached another leader:
  side, source, outcome, strength of the rumour, true values and a distortion
  flag;
* `news_issued` — city news: type, headline and delivery time;
* `promise_made`/`promise_fulfilled`/`promise_overdue`/
  `promise_atoned` — a promise from a report: source, debtor, term, asset
  and removal of the overdue trace after fulfilment;
* `intercept_available`/`intercept_opened`/`intercept_used`/
  `intercept_retaliated`/`intercept_expired` — someone else's dispatch in an
  intercept: faction, source, asset, countermeasure, noticed response
  and term;
* `outcome` — outcome check: thresholds, current values, streaks and decision.

Parsing examples:

```sh
# последний дневной срез игрока и вклад формул в энергию
jq -c 'select(.event=="tick" and .side=="red") |
  {turn, asset_deltas, energy: .breakdowns.energy.terms}' \
  campaign_stats.log | tail -1

# кто сильнее всех теряет мораль и энергию за такт
jq -c 'select(.event=="bdi" and .side=="red") |
  {name, delta}' campaign_stats.log | tail -12

# последние работы: шанс, бросок и применённые эффекты
jq -c 'select(.event=="work") |
  {turn, action_id, chance: .chance_formula.chance,
   roll: .chance_formula.roll, success: .chance_formula.success,
   applied: .applied.assets}' campaign_stats.log | tail -5
```

If `jq` is not available, the same file is read with ordinary Python:

```python
import json

rows = [json.loads(line) for line in open("campaign_stats.log")]
last = [row for row in rows if row["event"] == "tick"][-1]
print(last["asset_deltas"])
print(last["breakdowns"]["supply"]["terms"])
```

The audit does not affect the simulation: it only reads values that have already been computed.
With `stats` disabled, BDI snapshots and asset decompositions are not built, so
the hot path remains unchanged.

### 2.1.1. Daily routine of the BDI

The organizational tick equals a day, so `campaign/routine.py` lives through
it entirely. Needs grow in units of `needs_unit_seconds = 21600`
(four BDI ticks per day), morale is counted once per day, and for the last
`sleep_share = 0.34` of the day the character sleeps. The `bdi_routine` section defines
the floors of supply and readiness (`supply_floor`, `support_floor`), the norm
`targets`, the coverage rate `rate`, the recovery of force and energy
(`force_recovery`, `energy_recovery`), as well as morale multipliers
(`morale_stress_scale`, `morale_drift_scale`).

The routine covers basic needs — food, water, sleep, health, safety, communication
and rest. Higher desires (status, knowledge, creativity, mastery)
remain motivators of actions and organization, and are not handed out as rations.
`Character.tick_needs()` accepts the scales `seconds_per_unit`,
`morale_seconds_per_unit`, `morale_stress_mul`, `morale_drift_mul`;
by default they preserve the combat behaviour. `stress_floor` in
`configs/characters/traits.json` prevents chronic fear below the threshold
from counting as a disaster.

The routine does not write to the faction's assets: it moves only the character's BDI, while
assets remain derived. An analysis of the formulas and a control run are in
[`CAMPAIGN_EVENTS_BDI.md`](CAMPAIGN_EVENTS_BDI.md), §2.5.

### 2.2. Reports of sources

`campaign/dispatch.py` (the facade) and the modules `campaign/dispatch_*.py` every
`dispatch.interval_seconds` choose a topic and a
source from `dispatch.source_by_asset`. The source is a character with a BDI, not an
omniscient narrator: it sees an asset with an error that depends on discipline,
curiosity and fear, and chooses a tone by loyalty, ambition and fear.
For one asset, sources alternate between suitable posts, so
two different people may cover the same asset differently.
The text contains a name and a post, a qualitative band ("on the edge",
"sagging", "holding", "solid") and a verbal confidence. The report does not
explain which band this is out of how many, how far it is to the failure threshold and
how the situation has changed since last time: this information belongs to the
campaign, not to the source. The player sees only the reported band and
confidence, so the hint does not bypass partial observability.

The player can trust, check or ignore a report. Checking costs
nothing: there is no action budget any more, and a report can be checked
immediately. Some messages arrive as an anonymous rumour: it is less confident,
distorts the band more strongly, and checking does not yield the truth — instead
a new claim appears with a `derived_from` reference. If two reports on
one asset diverge, the second is marked as a dispute: the player resolves it
with one choice, and both reports are closed together. The decision is written into
the source's morale, needs, beliefs and relations; there are no direct writes to
assets. Derived assets may shift slightly, because
morale and needs enter their formulas. The queue of reports enters the
campaign snapshot, so it survives saving. The detailed design of the layer is in
[`CAMPAIGN_EVENTS_BDI.md`](CAMPAIGN_EVENTS_BDI.md).

Reports are received by the leaders of **all living factions**. Someone else's report does not enter
the player's queue: the leader decides on his own, relying on trust in the source, his
loyalty, fear, anxiety, discipline and memory of past messages.
The consequences are written into the leader's BDI, morale, needs and relations, while
`ai_model.beliefs.rules` turns new beliefs into weights of the faction's works.
The player's actions are not spent on this.

The source remembers the outcome of past reports: trust, checking, ignoring and
lateness. Records are kept separately for each recipient, so the
player's decision does not change another leader's trust in the same person. In
the next message a line appears "last time you…". The outcome may spread as a rumour
among other leaders: with the chance `memory.spread.chance`
(higher with common acquaintances) they receive a weakened record
`memory.spread.weight`, but without the personal memory line. On the way the
rumour may be distorted: `memory.spread.distortion` flips the outcome,
strengthens the weight or attributes the rumour to another person of the same side. Thus
the source's reputation spreads through the city without turning into telepathy.
If the source asks for support and the player trusts him, a promise is created in
`ObligationLedger`; the next message reminds of it, and lateness
lowers trust and raises fear. Lateness leaves in the leader's BDI the belief
`has_broken_word`, and the rule `ai_model.beliefs.rules` raises
the weight of works that restore support: support packages, rewards, repairs and
resupply of organs. When the leader closes the last overdue debt,
the belief is removed and the weights return. Audit events —
`promise_overdue` and `promise_atoned`. In the daily world the same lateness
additionally hits the creditor's relations with the debtor, the chance of negotiations
and the strength of a coalition pair (`obligations.overdue`,
`coalitions.overdue_penalty`); this is a separate layer, not a write to assets.
An honest mistake and a deliberate
manipulation are distinguished: a forgery has a motive (`ambition`, `loyalty`,
`fear`, resentment), and a check may reveal it. A decision of another faction
becomes news with a delivery delay (`dispatch.news.delay_seconds`)
and enters the information feed without a choice. Once per
`dispatch.news.interval_seconds` the city also sends its own news:
a summary of where things are thin and where they are solid, market prices by `supply` and
street rumours about a strong belief of a random faction. These three types
(`city`, `prices`, `street`) do not change assets, require no choice and
arrive with the same delay. The chief of staff gives a
qualitative summary: where things are thin, what awaits a decision, what weighs on the leader and
which promises are not closed. He also compares the first and second half of
resolved reports over `dispatch.briefing.trend_days` and briefly says
which assets have been rising or sagging in recent days (up to
`trend_max_assets` items). With too short or too old a sample, the trend
line is not displayed.

Someone else's dispatch can be intercepted. With the chance
`dispatch.interception.chance` (it grows with the player's `influence` but does not
spend the asset) the dispatcher saves a copy of the transmission. First the intercept is "in
transit" (`delay_seconds`), then it can be opened in the same "REPORTS" window. Before opening only
the faction and the fact of transmission are visible; after that — the source's text, band, confidence and
the leader's decision. An intercept is not a decision event: emulation does not stop
because of it, and overdue records are closed
(`expire_seconds`). An opened dispatch can be spent on a countermeasure
(free of charge): warn one's own leader (belief `sees_as_threat` and
a small morale increase) or undermine the rival's trust in the source
(`feels_betrayed_by` and lower relations), if the check has already revealed
the motive of the forgery. Countermeasures change only BDI, relations and morale.

The opponent may notice the substitution. The response chance is set in
`dispatch.interception.retaliation`: it is different for each countermeasure and
depends on the influence of both factions. A noticed countermeasure instils in the sender's leader
`sees_as_threat` towards the player's faction and lowers relations, while
the response line enters the "EVENTS" feed. The rule
`ai_model.beliefs.rules` raises the weight of forceful works under such a threat,
so the response influences the faction's further actions without touching assets
directly. The response is stored in the intercept record and enters the snapshot.

### 2.3. Events for information and decision events

`story_events` without a choice are background and news that the player takes into
account. For them there is **no separate window**: the right panel of the main screen
is called "EVENTS" and shows a feed of such records instead of the former
work log. A short summary of the last work also remains there, but
the detailed history of works no longer occupies the main screen.

Events with a choice are a different layer. Reports of sources open in
`ReportsOverlay` with the "REPORTS" button. While a decision has not been made,
`AutomataCampaign.decision_pending()` returns `True`. Time emulation
checks this after every slice and **stops urgently**:
the current step does not continue, "Continue" is blocked until a decision is made, and
the message names the source. Next to the block a button appears
"TO REPORTS", which immediately opens the decision window. Thus an event cannot be
ignored or postponed by scrolling through a month or a year.

Production campaigns no longer have a hard turn limit: `cycle_limit`
(alias `max_turns`) equals `None`, and the campaign does not break off at
a fixed cycle. The outcome is determined by the state of the factions, while `run(turns=...)`/`advance()` remain
the simulation horizon for tests, experiments and calibration. Game screens
use `advance_time(dt)` and do not show "End turn"; there are no manual
turn-ending methods in the campaign.

Saving automata writes the full snapshot `AutomataCampaign.save_snapshot()`:
assets, cooldowns and cycle activity, game time `elapsed`,
speed `speed`, accumulated progress of actions/AI/round, AI config
(`ai_model`, including `npc_policy`), the log, learned RL preferences
(`rl_preference`) and the unclosed RL episode (`rl_pending`) when
`npc_policy.rl` is enabled,
events, the obligation ledger (`obligations`), the state of organizations
(needs and morale of participants, tick counters), integrity and
cooldowns of organs, needs/morale/cooldowns of characters,
states and history of faction/organ automata (`machines`) and
the RNG state. Starting obligations are taken from
`post.leverage`/`character_defaults.leverage`; an old save without
`obligations` clears them, just like the daily world. Assets for the save
are stored without interface rounding, so after loading the campaign continues from the same
game time, with the same speed, with the same precision and with the same
deterministic sequence.

## 3. Faction work

> **Implemented:** campaign work is a capability template.
> The record no longer contains `effects`/`failure`: the effect is computed by the
> recipient's handler by `form` from `configs/campaigns/base/handlers/`.
> Pipeline: `build_work` → `handlers.receive` → `WorkReport` →
> `apply_report`. An optional `chance` block sets the success coefficients;
> `essence` is a hint, while `trace.essence` is taken from the report.

Every work in JSON has:

```json
{
  "id": "imperial_edict",
  "label": "Опубликовать имперский эдикт",
  "organ_id": "justice",
  "target": "rival",
  "cost": {"influence": 0.06},
  "cooldown": 1,
  "once": true,
  "requires": {"self": {"legitimacy": {"min": 0.3}}},
  "ai_priority": 1.4,
  "template": {
    "form": "information",
    "duration": 4.0,
    "procedures": [
      {"id": "hearing", "label": "Слушание", "hours": 12.0},
      {"id": "seals", "label": "Печати", "hours": 12.0},
      {"id": "publication", "label": "Публикация", "hours": 12.0}
    ],
    "routes": {
      "standard": {"procedures": "all"},
      "shortcut": {
        "label": "В обход процедур",
        "skip": ["hearing", "seals"],
        "duration_factor": 0.55,
        "consequences": {
          "self": {
            "assets": {"legitimacy": -0.05, "cohesion": -0.03},
            "needs": {"anxiety": 0.04}
          }
        }
      }
    }
  },
  "hints": {
    "essence": "legitimize",
    "intention_essence": "legitimize",
    "intention_target": "self"
  },
  "chance": {
    "base": 0.1,
    "slope": 2.0,
    "attack": "legitimacy",
    "defense": "legitimacy"
  }
}
```

If a template has `procedures` and `routes`, the duration is fixed at
start from the base `duration`, the hours of the selected procedures and the coefficients
`action_process.route_model` (executor competence, lack of
supply, urgency). The `shortcut` route skips the specified procedures,
speeds up the work and applies `consequences` at completion; on cancellation
no penalty is charged. The process stores `route`,
`skipped_procedures` and `duration_breakdown`. Without these fields the
`duration` number is counted exactly as before.

The success chance is computed as a sigmoid of the difference between the attacking and defending
assets; the coefficients are taken from the `chance` block (the old fields `base`,
`slope`, `attack_asset`, `defense_asset` remain only as a fallback):

```
chance = sigmoid(chance.base + chance.slope * (attack_value - defense_value))
```

The outcome (success or failure) is passed to `handlers.receive(...,
success=...)`; the rule chooses the `receiver`/`sender` branch or
`failure.receiver`/`failure.sender`. The price is always charged. If the price
is unaffordable or the work is on cooldown, it is unavailable.

The AI chooses an available work by the base `ai_priority` and multipliers from
`automata_defaults.json::ai_model`: the need arising from
`hints.essence`, the leader's current intention, his beliefs, the faction's doctrine
(`doctrine.forms/essences`), the integrity of the organ and the defense of the target.
Therefore the same set of works behaves differently in the Empire,
the Republic, the cult and the corporation without editing Python; diagnostics —
`ai_action_weights(side)`.

The `ai_model.comeback` block adds to the lagging side a pull towards self-support
and attack: the greater the lag in progress, the higher the weight of works that
restore its own assets (`self_weight`) and press the rival's target
(`attack_weight`). The `threshold` prevents triggering on random
noise, while the multiplier grows smoothly and saturates as the lag increases. Thus
the opponent does not "fold" after the first failure and the campaign does not
turn into a one-sided walk.

`cooldown` is counted in cooldown turns: `cooldown = 1` means that after
use the work skips the next turn and is available again after one.
The value is checked in the same way for the player and for automatic selection; in
lore data a cooldown is set for every work, so the same
technique cannot be repeated two turns in a row.

Repeatability and availability are defined by data:

| Field | Meaning |
|---|---|
| `once: true` | the work is performed once per campaign; `imperial_edict` is unavailable after the first issuance |
| `repeatable: false` | synonym of `once: true` |
| `max_uses: N` | no more than `N` successful attempts per campaign; after the limit the reason is "exhausted (N of N)" |
| `repeat_effect_decay: k` | each next attempt multiplies the effect by `k`; the result is `k ** uses_before` |
| `requires.min_turn: N` | the work opens no earlier than cycle `N` |
| `requires.used_actions: [...]` | the listed works must be performed first |
| `requires.not_used_actions: [...]` | the work is incompatible with already performed works |
| `requires.self` / `requires.target` | conditions on assets: `min`/`max` or strict `gt`/`lt` |
| `requires.when` | typed conditions: needs, traits, states, beliefs, intentions, organs, flags, cycle, history; groups `all`/`any`/`not` |

Conditions on assets are written as `{"legitimacy": {"min": 0.3}}` or
shorter `{"legitimacy": 0.3}`. The check happens before choosing a work, so
an unavailable work remains in the list with an explanation of the reason, while
`available_actions()` does not return it. The use counter
(`FactionRuntime.action_uses`) enters the snapshot and is saved together with the
campaign; it increases with every performed attempt, regardless of
success or failure. Lore data use `once` for strategic
acts (edict, mobilization, court, radio, schools, Sanhedrin) and
`repeat_effect_decay` for regular works, so that a repeat does not give the same
result for free.

`requires.when` is read by the engine `campaign/conditions.py` and does not change
the state. Example:

```json
"requires": {
  "when": [
    {"kind": "need", "key": "fear", "op": ">=", "value": 0.5},
    {"kind": "belief", "predicate": "is_legitimate"},
    {"any": [
      {"kind": "flag", "key": "amnesty_offered"},
      {"kind": "turn", "op": ">=", "value": 10}
    ]}
  ]
}
```

The effect of a work is defined by the recipient's rule in
`configs/campaigns/base/handlers/<form>.json`. The rule is selected by
`when` (`id`, `payload_kind`, `form`, `target`, `organ`, `requires`) and
contains `receiver` (what the target does), `sender` (what the sender
receives), an optional `failure` branch and `trace.essence`.
`receiver.effect` is a ready dictionary or a conditional form
`{"if": {...}, "then": {...}, "else": {...}}`; the keys `$organ_id`,
`$character_id`, `$target_organ_id`, `$source_organ_id` are expanded from the
interaction context.

The report is applied by `campaign/effects.py::apply_report` through the projection
engine `apply_effects`: assets, needs, traits, states,
beliefs, intentions, organs, subfactions and flags. The flat format
(`{"legitimacy": 0.02}`) is supported alongside the extended one
(`assets`, `needs`, `traits`, `conditions`, `beliefs.add/remove`,
`intentions.push/clear`, `organs`, `flags`). Events do not enter this engine:
they apply nothing.

`organ_id` connects a work with an organ from the same faction file. The preset
adds the `organ` signature to the work and assembles a separate automaton for the organ
with a unique id of the form `automaton_organ_<side>_<organ>`. If `organ_id` is not
specified, the work is attached to the first organ of the faction; in the absence of
organs the previous behaviour without a signature remains.

The `description` field is optional, but the preset always fills it: first it
takes the explicit text, then (for old data) `effects.text`/`failure.text`,
and in the extreme case assembles a signature from the name of the work and the organ. Thanks to
this the interface shows a description even for outdated records.

The integrity of the organ affects the work: the multiplier
`organ_effect_floor + (1 - organ_effect_floor) * integrity` (by default
the lower bound is `0.55`) scales the effect. Success strengthens the organ, failure
weakens it, and a successful attack on a defensive asset damages the target's organs.

### 3.0. Work model: a single pipeline

**Canon.** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) §2.1/§2.2/§3.3/§5
requires: all interaction is the sending of work; a work has no built-in
effect; the result is determined by the recipient's handler from the context; `form`
is a channel, not a signature; energy is one; context matters more than impact.

**Implementation.** "65 works" are **65 capabilities** in `actions` of the four
factions. The record remains addressable (`id`, organ, target, price, cooldown,
limit, requirements, `template`, `hints`, `chance`), but does not contain
`effects`/`failure`. It is executed by a single pipeline:

```text
capability (JSON)
  └─ build_work()            campaign/work.py: WorkPlan → core41.types.Work
      └─ handlers.receive()  campaign/handlers.py: правило по form + when
          └─ WorkReport      accepted/success/amount/efficiency/
                             stored/loss/entropy/effect/projections/trace
              └─ apply_report()  campaign/effects.py: projections → состояние
```

* `amount` — from `template.amount`, otherwise the conversion of `cost` through
  `conversion_quote` (an explicit loss); `cost` is charged to the sender.
* `form` — the key of the file `handlers/<form>.json`; an unknown form gives a
  neutral report, not a crash.
* `payload` — from `template.payload`, normalized by `make_payload`; a schema
  error enters `payload_error` and does not bring the work down.
* `WorkReport.stored + loss + entropy == amount` (checked by
  `campaign/work_trace.py::balance_error`).
* `trace.essence` is taken from `report.trace` (the handler's rule), while
  `hints.essence` is only a hint for the UI/dialogue.
* Interactions (organs, automata, characters) follow the same path through
  `build_interaction_work`; `form` is `organ_interaction`/
  `automaton_interaction`/`character_interaction`, the branch is chosen by
  `meta.interaction_id`.

Publication of the intention `(target, essence)` into the leader's BDI happens only
on success and takes `essence` from the trace (§3.0.1). The price, cooldown, limit and
wear of the organ are spent regardless of the outcome.

**What remains.** The daily world (`Core41WorldEngine`) runs on `core41`
automata 4-2-1; the transitional facades (``free_facade``,
``free_characters``, ``free_time``) have been removed, while the compatible
``WorldEngine`` (`world.py` + `world_*.py`) and the ``world_campaign.py``
adapter remain for ``CampaignEnv``, parity tests and ``free_start_entry``.
The main free-mode flow uses `Core41WorldEngine`, the quick campaign from the
menu — `CampaignEnv`/`WorldEngine`. Coalitions are cancelled as a
free-mode layer; LOD is deferred indefinitely; storyline chapters are not
implemented. There are no finale scenes (win/lose/neutral) — project
invariant. The
quintuples
`configs/naming/interactions` are not connected (GAP-12); the chance is still
computed from a pair of assets from the `chance` block plus a relation shift
(GAP-05, partially). The registry `PAYLOAD_KINDS` is already read from
`configs/content/payload_kinds.json` (GAP-09 is closed).
The current status is in [`WORK_MECHANIC_GAP.md`](../history/WORK_MECHANIC_GAP.md) §0.1,
[`WORK_MECHANIC_PLAN.md`](../history/WORK_MECHANIC_PLAN.md) §2.

**Why not "one work from context".** The transition to fully computed
work requires a planner that explains the choice, and calibration;
this is done after P7/P8 (AI and relations). The target model of the canon is not
"one work instead of 65", but "one pipeline `Work` + recipient
handlers"; the number of capabilities may remain large.

### 3.0.1. Why failure does not create an intention automatically

Publication of the duplet `(target, essence)` into the leader's BDI happens only
on success. An intention is treated as an **accepted future obligation**,
not a log of attempts: otherwise any failure would fill the BDI and stop
distinguishing a programme of actions from the fact of failure. Failure is not
"free" in this case: the price, cooldown and limit are spent, the organ may be
damaged, and if the rule defines `failure`, its branch is applied.

A rule may create an intention after failure explicitly, through
`failure.sender.intentions.push`. An automatic rule "failure also
gives birth to an intention" would require a field of the form
`intention.when: "failure"` and edits to Python; this is deliberately postponed.

## 3.1. The hero's identity

Identity is a separate layer of data: `configs/characters/identity.json` and the
loader `campaign.identity.load_identity_catalog()`. It is not a replacement for a role:
the role gives a mandate and a faction, identity describes the person who holds this
mandate.

Sections of the file: `genders`, `origins`, `vocations`, `values`, `flaws` and
`traits` (the main trait is chosen from the 12 traits of `configs/characters/traits.json`).
An option has `label`, `summary`, `text`, as well as optional
`needs` and `traits` — shifts towards the character's needs and traits.

```json
"origins": {
  "frontier": {
    "label": "Пограничная дорога",
    "summary": "Заставы, проводники и привычка не верить обещаниям.",
    "text": "Вы выросли там, где власть заканчивается у заставы.",
    "needs": {"health": 0.04, "fear": 0.03},
    "traits": {"courage": 0.05, "endurance": 0.04}
  }
}
```

Identity is applied to the already generated preset. The name, gender,
biography, signature of the faction and organization leader, the values of needs and
traits of the player character change. The seed, faction composition, posts, assets and works do not
change, so the campaign remains deterministic. Together with gender
the title also changes: `apply_player_identity()` chooses
`role_title_female`/`leader_title_female` and updates the faction's `role_title`,
so the automata screen and the scenes use the female form.

## 3.2. Network state of organs and influence

`campaign/fractal.py` makes organs self-similar nodes of a network, rather than a
decorative list. Each organ has `integrity` (integrity
`0..1`), `links`, `status` and its own interaction cooldowns.
The model parameters are in `ORGAN_MODEL_DEFAULTS` and can be overridden
through `scenario.model`:

| Key | Default | Meaning |
|---|---:|---|
| `organ_downscale` | `0.6` | amplitude with which the faction's state sets the organ's target |
| `organ_recovery` | `0.12` | speed of the organ's movement towards the target |
| `organ_upscale` | `0.02` | reverse flow of the organs' state into the faction |
| `organ_support_decay` | `0.01` | daily decay of the permanent support `support` |
| `organ_action_gain` | `0.08` | integrity gain for a successful work |
| `organ_action_loss` | `0.06` | integrity loss for a failure |
| `organ_damage` | `0.05` | damage to the target's organs on a successful attack |
| `organ_spread` | `0.18` | share of an organ's change that passes to the faction |
| `organ_effect_floor` | `0.55` | lower bound of the work strength of a weakened organ |

The tick of organs goes after the update of the characters' BDI and the organization. The
organ's target is a reduced copy of the faction: 60% of the profile asset of the organ's type and
40% of the general pressure (`legitimacy`, `cohesion`, `morale`, `supply`,
`influence`). The reverse flow does not write the asset directly: it adds a
short-lived contextual impulse from `integrity - 0.5` of each node.
Derived assets read both the context and the integrity of the network. Therefore
a weakened node gradually weakens the faction, while a strong faction
restores its organs.

Interactions are defined in the faction's `organ_interactions` (see
`configs/campaigns/base/lore_factions.json`): `reinforce`, `reform`,
`purge`, `resupply`. Each has `cost`, `integrity`, `faction`,
`support` and `cooldown`. If a faction describes its own variant of an
interaction, the missing fields (for example, `support`) are inherited from
`automata_defaults.json::organ_interactions` by the same `id`. Connections of
organs are defined by the `links` field; the campaign API:

```python
campaign.organ_options("red")
campaign.organ_interaction_options("red", "imperial_staff")
campaign.perform_organ_interaction("red", "imperial_staff", "reinforce")
campaign.advance(organ_action={"organ_id": "imperial_staff",
                               "interaction_id": "reinforce"})
```

`perform_organ_interaction()` occupies the initiator's personal slot and does not
end the cycle; `advance()` — a deterministic driver for tests and
experiments: it advances the organizational cycle, autoplays free personal
slots, ticks sides and organs, and checks the outcome. Game screens run in
real time through `advance_time()` and do not call `advance()`.

A change of an organ spreads to the faction through `organ_spread` as a
contextual impulse, not as a write to a separate wallet. The snapshot preserves
integrity, links, cooldowns and `used_turn` of organs, the context and its
base; `audit()` checks the range, the uniqueness of ids and the correctness of the `links`
network.

### 3.3. Characters and influence on people

Each character is attached to a post and, through `posts[].organ_id`, to an organ of the
faction. Interactions with people are in `character_interactions` (the common
set in `lore_factions.json` can be overridden by a faction). By default
the following are available:

| id | Meaning | Main effect |
|---|---|---|
| `promote` | promotion | status ↓, loyalty ↑, morale ↑, organ integrity ↑ |
| `reward` | reward | status and fatigue ↓, morale ↑ |
| `reassure` | reassurance | fear, anxiety and loneliness ↓, morale ↑ |
| `feed` | personal ration | hunger and thirst ↓; hero only |
| `rest` | personal rest | fatigue and anxiety ↓; hero only |
| `treat` | personal care | health and fatigue ↓; hero only |
| `interrogate` | interrogation | fear and anxiety ↑, loyalty ↓, knowledge ↑ |
| `transfer` | transfer | the person changes organ, the former post is freed |

An interaction has `cost`, `needs`, `personality`, `morale`,
an optional `organ_integrity` and `cooldown`. The action changes the
needs and traits of the **selected** character, his morale and, if specified,
the integrity of his organ. The fields `allow_self` and `self_only` separate
personal care and political actions: `feed`/`rest`/`treat` are marked
`self_only` and are not offered for other characters. The needs of the others
are covered by the everyday routine `run_routine_day()` at the expense of `supply` and
the readiness of people; the player manages these resources rather than feeding each
person manually. API:

```python
campaign.character_options("red")
campaign.character_interaction_options("red", "<character_id>")
campaign.perform_character_interaction("red", "<character_id>", "promote")
```

A transfer differs in that it requires a target organ: the option has `target:
"organ"` and a list of `targets` with reasons for refusal. The duration is taken from
`action_process.interaction_durations.transfer` (two days), and on completion
`campaign_organ_id`, `campaign_post_id` and `campaign_post` change; the old
post enters `vacancy_board(side)`. A convenient wrapper:

```python
campaign.character_transfer_options("red", "<character_id>")
campaign.perform_character_transfer("red", "<character_id>", "justice")
```

Posts may declare personal roles `patron`, `rival`, `debt` — the id of another
post of the same faction. At campaign start they are resolved into character ids,
transferred to `RelationStore` and `ObligationLedger` and saved in the snapshot.
`_choose_executor` takes the roles into account: work in the organ of a patron or
creditor receives a bonus, in the organ of a rival — a penalty. The weights are in
`ai_model.character_agency.personal_relations`.

Like influence on an organ, this occupies a personal slot and does not end the turn.
A character's cooldown is counted separately from the organ's cooldown and
is saved in the campaign snapshot.

### Orders "faction → character"

`automata_defaults.json::order_model` defines the interval, the limit and the list of
`orders`. The AI issues orders on the organizational tick for non-player
factions; the player calls the same API manually:

```python
campaign.order_options("blue")
campaign.issue_order("blue", "reassure", character_id="char_blue_003")
```

An order checks `when`/`requires` and the price, chooses the addressee
(`priority`, `leader`, `all`, `lowest_morale`, `highest_morale` or an id),
applies `effects` through `apply_effects` with the substituted
`character_id`, writes `relations` and sets a cooldown. `recipient: all`
applies needs to everyone, while assets — once. Orders, their
cooldowns and the last order enter the snapshot; the schema is
`configs/schemas/order.schema.json`.

## 4. Organization and derived assets

Each faction is connected to an `OrganizationRuntime`. Once per turn the organization
computes `willing_share`, `active_count`, the phase and the modes of needs. These
quantities become contextual impulses that, together with the characters' BDI
and the integrity of the network, form `cohesion`, `legitimacy`,
`fear`, `morale` and `supply` of the faction. In addition, `willing_share` together
with the derived `supply` sets the service of the daily routine: the lower the readiness
of people and the supply, the worse their needs are covered and the slower
force and energy are restored. The organization parameters
(`parameters`, `satisfaction_per_tick`, `contribution_cost`,
`coercion_factor`, `leader_morale_bonus`, `allow_rejoin`) are read from
`organization.runtime` of the template.

**A faction has no separate wallet of assets.** `legitimacy`, `cohesion`,
`supply`, `fear`, `morale`, `influence` and `energy` are derived
projections of three sources:

1. characters' BDI: satisfaction of desires, traits, morale, `force` and
   `energy`;
2. integrity of the network's organs by their types (`command`, `coercion`,
   `intelligence`, `information`, `maintenance`, `legitimacy`, `care`,
   `meaning`, `exchange`, `support`);
3. short-lived context of interactions: works, orders, influences,
   events and the reverse flow of organs.

The formulas and drivers are in `faction_state` of the file
`configs/campaigns/base/automata_defaults.json`. Each asset is a sum of
weighted metrics; `drivers` describes how a change of an asset
decomposes back into the needs/traits/states of characters,
the integrity of organs and the context. `campaign/faction_state.py` implements
only the reading of formulas, the calculation, the decay of context and compatible helpers
`asset()`, `set_asset()`, `add_asset()`. `FactionRuntime.assets` —
a live representation (`DerivedAssets`), not a storage dictionary: a write to
it changes BDI, organs or context, after which the value is computed by the formula again.

`outside_jitter` adds to each participant a deterministic correction to the
external utility. The correction is computed from SHA-256 of the organization's salt and
the participant's identifier, so it does not depend on the process, platform and
loading order, stores no hidden state and survives saving.
Without jitter the decision "participate / leave" is almost synchronous across the whole group and
produces a cliff; with jitter `willing_share` changes gradually.

`willing_share` and `active_count` are normalized to the initial composition of the faction,
not to the current pool. Otherwise, after half of the participants leave, the share would again become
`1.0`, and the organization would continue to support legitimacy as if
nothing had happened. With `allow_rejoin = true` former participants may
return when their assessment becomes positive again.

Income and upkeep are defined in the faction's `income` and `scenario.upkeep` and
also work as contextual impulses. At start the `assets` values of the
preset tune the base context so that derived assets
begin with the template's data; `baseline_assets` remembers this state
for `progress()`. There are no "magic" independent scales in the campaign code:
needs, prices, effects, incomes and goals come from JSON.

## 5. Campaign outcome

Defeat can be set by asset thresholds:

```json
"defeat": {
  "red": {"legitimacy": 0.06, "cohesion": 0.05},
  "blue": {"legitimacy": 0.08}
}
```

If the threshold holds for `streak_turns` turns, the campaign ends. If
nobody has collapsed, the outcome by progress is checked every turn after
`score_after`: the side must hold an advantage greater than
`score_margin` for `score_streak` consecutive turns:

```json
"outcome": {
  "score_basis": "progress",
  "score_margin": 0.010,
  "score_bias": 0.120,
  "score_after": 48,
  "score_streak": 6,
  "score_window": 16
}
```

`score_window` — how many recent turns are averaged before the threshold is
checked. With `1` the outcome is decided by the instantaneous difference (the previous behaviour).
A larger window smooths noise and requires the advantage to be
sustainable: with a window of `16` the campaign ends by the average
advantage over the last sixteen turns, if it holds for six
checks in a row, rather than by a random spike.
The value is template data; by default it is `1`, so old presets
behave as before.

Here `score_bias` is the Empire's example; each template has its own value,
compensated for its starting strength.

`score_assets` of each faction defines the weights of its goals. With
`score_basis = "progress"` what is compared is not absolute strength but advancement
from the start: this allows the Republic, the cult and the corporation to win through
their goals even if the Empire remains richer. `score_basis = "assets"`
is kept for campaigns where the absolute result is what matters. For the Empire the weights
include `myth` (`0.22`), and the defeat threshold reads it on a par with
legitimacy and cohesion: the collapse of the myth ends the campaign.

`score_bias` shifts the difference in favour of the player (a positive value) or
the opponent (a negative one). It compensates the unequal starting strength of
lore factions, rather than replacing the outcome. `score_after` prevents the campaign
from ending on the first random spike, `score_streak` requires that
the advantage be sustainable, and `score_window` smooths the difference over
the recent turns. Calibration on 10 seeds × 80 turns with `score_after = 48`,
`score_streak = 6` and `score_window = 16` (mode `--npc-policy off`: without
`NeedPolicy` and without Soar faction selection, pure legacy heuristics) gives:

| Template | `score_bias` | `score_margin` | Wins | Losses | Draws |
|---|---:|---:|---:|---:|---:|
| Empire | `+0.120` | `0.010` | 4 | 5 | 1 |
| Republic | `-0.135` | `0.015` | 5 | 3 | 2 |
| Cult of Earth | `+0.060` | `0.015` | 5 | 5 | 0 |
| Trade Planet | `-0.230` | `0.020` | 4 | 2 | 4 |

This is a distribution on a small sample, not a guarantee for every particular
run: `score_bias` centres the side around a zero difference, while
`score_margin`, `score_window` and `score_streak` decide how much
sustainable advantage is needed. Draws are campaigns that did not finish within 80 turns;
in production they continue without a hard limit until a defeat threshold or a
sustainable advantage triggers. That is why the Trade Planet has more
draws: its broad progress goal less often produces a sustainable lead.

The values are in the campaign templates and are not hard-coded. They can be checked
with a script:

```bash
venv/bin/python experiments/calibrate_automata_outcomes.py \
    --seeds 1-10 --horizon 80 --npc-policy off \
    --no-outcome --history --out /tmp/opencode/hist.json
venv/bin/python experiments/calibrate_outcome_grid.py \
    --inputs /tmp/opencode/hist.json --template empire \
    --window 16 --streak 6 --target 5,4,1
```

`calibrate_outcome_grid.py` selects `score_bias`/`score_margin` from the recorded
trajectories without a repeated simulation. The calibration cycle advances days
and completes processes: otherwise works would be started but not reach
the effect, and the table would measure only the starting assets. Reports, story
events and AI are not run in this cycle — the outcome depends on the effects of works and
the organizational tick.

For the cult the legitimacy defeat threshold was lowered from `0.05` to `0.02`:
green legitimacy normally sags to `0.02–0.07` during the early crisis and
recovers to `0.11–0.15`, so a threshold of `0.05` ended the campaign
on a temporary failure (10 of 20 seeds). Now it is an emergency threshold, and the outcome
is decided by a sustainable advantage.

The script also prints the health of the run: the first turn with the loss of a character,
the turns of faction collapses and the spread of final scores. A control run of
72 turns × 4 templates × seed `7, 13, 29` produced no faction collapses; the first
character dies on the 11th turn (a rank-and-file member of the weakest faction). The spread of
scores by turns is `0.04–0.19`, the final gap `0.19–0.24`. A faction collapse
on the 3rd turn is considered a calibration error, not an acceptable
outcome.

The calibration was re-recorded for personal character slots and processes: works
occupy the executor's slot, the cost is charged at launch, the effect —
at completion. An automatic run performs `ai_model.works_per_tick`
works per tick per side; a live player can play stronger than the automation,
while `reinforce`/`resupply` and influences on characters change the balance.

## 6. Model diagnostics

`AutomataCampaign.audit()` checks the finiteness of values, the range of
assets, `willing_share` and work chances. A detailed run:

```bash
venv/bin/python experiments/exp_automata_lore.py
venv/bin/python experiments/exp_automata_lore.py --out /tmp/automata_lore
```

The script writes step-by-step CSV files on assets and works, `summary.json` and a list of
anomalies. Comparison of the original behaviour and the current settings
(H2b jitter + H4a cooldowns) on 4 templates × 20 seeds, horizon 72 turns
(the table was recorded before the transition to personal slots and describes the effect of jitter and
cooldowns, not the current balance):

| Metric | Before | After |
|---|---:|---:|
| `willing_share` changes | 0 / 320 | 287 / 320 |
| Spread of `willing_share` (average) | 0.000 | 0.272 |
| Unique `active_count` (average) | 1.0 | 3.9 |
| Maximum streak of one work | 3.56 | 1.00 |
| Entropy of work choice | 0.967 | 0.976 |
| Share of turns with a resource < 0.1 | 14.0% | 12.9% |
| Defeat threshold reached | 0 / 80 | 0 / 80 |

What this means:

* participation stopped being a constant: jitter made the decision of each
  participant individual, so `willing_share` and `active_count`
  change without a mass collapse;
* repetition of works is eliminated: the cooldown does not allow the AI and the player to use
  the same work two turns in a row, the maximum streak equals `1.0`;
* the resource deficit remains: `influence`, `supply` and `energy` in a number of
  factions are still often below `0.1`. This is a separate circuit — prices, incomes and
  `upkeep` (H1), not participation;
* the `legitimacy` and `cohesion` thresholds are still almost unreachable: assets
  physically reach low values but are not held for `streak_turns`
  consecutive turns. This is a task of the defeat metric (H3), not of participation
  calibration;
* the success calibration remains close to the calculated one: about `0.50` actual
  successes with an average chance of `0.49`, that is, the discrepancy is not in the rolls.

These points are not hidden UI errors but measured limitations of the model. They are
left in the report so that balancing and the next layer of rules rely on
numbers, not on impressions.

## 7. Tests

```bash
venv/bin/python -m pytest -q tests/test_automata_campaign.py
venv/bin/python -m pytest -q
```

`tests/test_automata_campaign.py` checks:

* four lore templates, with four factions and organizations in each;
* organ-automata, their unique ids and the `organ_id` references of works;
* the `links` network, bilateral connections, node degrees and allowed cycles;
* personal character slots: capacity from the post, occupancy by the executor,
  refusal when there is no free slot and preservation of slots;
* interactions with selected characters, their price, morale, needs,
  cooldown and spread to the organ;
* the hero's identity: profile assembly, transfer to the preset and the editor screen;
* female forms of the title on the preset and in the automata screen;
* the campaign codex: characters, factions and organ-automata;
* direct actions from the codex on a character and an organ of the own faction,
  occupation of a personal slot and prohibition of actions for another faction;
* the automata network screen, prohibition of another faction, return from "PERSONNEL" to
  influence on an organ and application of an interaction with an organ and a character;
* derived assets: a change of BDI/organs changes the projection, while a write to
  `assets` decomposes into context, not into separate storage;
* automaton commands to each other: `relation`, target selection in the graph, exchange of
  integrity and occupation of a slot;
* "Continue": selection of only compatible saves and refusal to open the
  legacy RTS "Valley-1";
* descriptions of all works and the "Selected work" block;
* the network tick of organs and the contextual response into the faction;
* interactions with organs, their price, cooldown and spread;
* determinism and the detailed log of every work;
* refusal of a work without resources;
* the data of `score_assets` and `organization.runtime`;
* the deterministic salt of `outside_jitter`;
* normalization of participation to the initial composition of the faction;
* the return of participants with `allow_rejoin = true`;
* cooldown of works and prohibition of repetition two turns in a row;
* one-time works, `max_uses` limits, diminishing returns
  `repeat_effect_decay` and `requires` conditions on oneself and the target;
* acceleration, cancellation of acceleration and prohibition of going below `1×`;
* preservation of `action_uses` in the campaign snapshot;
* the shift of the outcome through `score_bias`;
* saving and restoring the snapshot together with the RNG and organs;
* the absence of scene documents and legacy formulations in lore scenes.

## 8. Competing hypotheses

The anomalies were checked not with a single fix, but by comparing alternatives.

### 8.1. Participation: the `willing_share` cliff

* **H2a — just tweak the parameters** (`outside_base`, `service_base`,
  `satisfaction_per_tick`). Rejected: between "nothing changes" and
  "the organization collapses entirely" a narrow cliff remains, while a gradual
  reaction is needed.
* **H2b — deterministic jitter for each participant**. Accepted: the decision
  stops being synchronous, the state is not stored, save/load
  reproduce exactly.
* **H2c — hysteresis/Schmitt trigger**. Rejected: it requires memory of the decision,
  complicates saving and passes short threshold failures worse than jitter.

### 8.2. Repetition of works

* **H4a — work cooldown**. Accepted: the rule is stateless, the same for
  the player and the AI, the streak of repetitions drops to one turn.
* **H4b — diminishing returns from repetition**. Accepted and implemented:
  `FactionRuntime.action_uses` stores the number of attempts, `repeat_effect_decay`
  multiplies the effect by `k ** uses_before`, and the counter enters the snapshot.
  This does not replace the cooldown: it limits the frequency, while the decay —
  the value of the repetition.
* **H4c — penalty to the AI weight for repetition**. Rejected as the main mechanism:
  it does not forbid repetition to the player and does not explain the reason in the interface. Instead
  the AI sees the same `once`/`max_uses`/`requires` as the player.

### 8.3. Resource deficit (`influence`, `supply`, `energy`)

* **H1a — lower prices/raise income**. The data already allow this
  through `cost`, `income`, `scenario.upkeep`; it was not done because this is
  a balance decision, not a model error.
* **H1b — add a recovery work**. It requires a new type of work and
  changes the action space; it has not been introduced yet.
* **H1c — soft failure when a resource is insufficient**. It may encourage spamming
  cheap works and distorts the probabilistic model, so it was rejected.

### 8.4. Unreachable defeat thresholds

* **H3a — lower the thresholds to the observed minima**. Data-only, but
  defeat becomes arbitrary and almost indistinguishable.
* **H3b — compute the average over a window instead of `streak_turns`**. It changes the meaning of
  defeat and the save rules; it requires a separate decision.
* **H3c — escalation of the crisis as the threshold is approached**. It gives feedback,
  but adds a new mechanic and recalibration.

At present the path "measure first, change later" is chosen: H1 and H3 are left in the
report as open questions, because this is balance and the semantics of defeat, not
hidden code errors. All their parameters have already been moved to JSON.
