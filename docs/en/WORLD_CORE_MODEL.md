# World model core: 4-2-1

**Status:** design document. The semantics of the core, one universal energy,
BDI/non-BDI, real time and projections of old scales are agreed. Implementation
started with the `core41` slice and the `agents` layer; the full world
migration is not complete. Health, disease, the campaign daily slice and the
arena environment actor are implemented. Current open items — §7.

**Date:** 2026-12-06.

**Related documents:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md),
[`FORMULAS.md`](FORMULAS.md), [`ALGORITHMS.md`](ALGORITHMS.md),
[`COGNITION.md`](COGNITION.md),
[`../history/WORLD_CORE_MODEL_DECISIONS_2026-12-06.md`](../history/WORLD_CORE_MODEL_DECISIONS_2026-12-06.md).

---

## 0. Why this document

The world core is not a set of private simulators ("society", "economy",
"nature", "characters"), but one ontology:

> **4-2-1:** four subsystems, two metrics, one process.

`WorldEngine` in its current form is not the core but a **special case** for
organizations and offices. It must be derived from the general model, not serve
as the foundation to which nature and items are "bolted on".

This document records the current target model and open items. The history of
calibrations and closed decisions is in
[`../history/WORLD_CORE_MODEL_DECISIONS_2026-12-06.md`](../history/WORLD_CORE_MODEL_DECISIONS_2026-12-06.md).

---

## 1. The 4-2-1 formula

### 1.1. Automaton

Every entity of the world is an automaton or part of an automaton:

```text
A_i = (I_i, O_i, H_i, S_i; F_i, E_i; W_i)
```

| Element | Meaning | Examples |
|---|---|---|
| `I_i` | inputs: which influences the automaton is able to receive | document queue, receptors, market, river bed |
| `O_i` | outputs: which influences it is able to send | order, goods, article, current, heat |
| `H_i` | handlers: rules for converting inputs into outputs/work | procedure, metabolism, photosynthesis, market mechanism |
| `S_i` | states: internal configuration and memory | health, legitimacy, wear, mood, water level |
| `F_i` | force: the ability to exert/withstand work | authority, strength, mass, reputation, military power |
| `E_i` | energy: the ability to perform work | calories, fuel, money, attention, political capital |
| `W_i` | work: the process of interaction | strike, delivery, order, publication, treatment, erosion |

Important: these are **not** six independent scales. `F`, `E`, `S`, `I`, `O`, `H`
are connected. Force and energy are metrics, state is configuration, work is process.
Not all automata have BDI: a river or a forest has handlers but no
beliefs, desires and intentions.

### 1.2. Interaction

Interaction is the sending of work:

```text
W_ij = work from i to j
```

The result depends not only on the amount of work but also on the context:

```text
result = f(
    sender output O_i,
    recipient input I_j,
    handlers H_i, H_j,
    states S_i, S_j,
    force and energy F_i, E_i, F_j, E_j,
    participation of third automata,
    context
)
```

Work has no built-in effect. The same bread can feed, become goods, a gift,
a bribe or evidence — depending on the input, the handler, the recipient's state and
the participation of third automata.

Working transition hypothesis:

```text
(S_i', O_i, W_i) = H_i(S_i, I_i, F_i, E_i, context)
I_j' = merge(I_j, W_ij)
(S_j', O_j) = H_j(S_j, I_j', F_j, E_j, context)
```

Cost of work:

```text
E_i' = E_i - cost_i(W_ij)
F_i' = F_i - damage_i(W_ij) + repair_i
```

The form of work is already adopted: it is the structured stream
`{amount, form, payload, duration}` (section 4.1). The specific rules for
`cost`, `damage`/`repair`, energy storage and behavior under a shortage of `E` are
closed in §2.6 and §2.12; the formulas above are an ontological scheme, not an open
question.

### 1.3. Composition

An automaton can be part of another automaton:

- a person — part of an organization;
- a workshop — part of a plant;
- a plant — part of the economy;
- an organ — part of an organism;
- a forest — part of a biome;
- an object — an autonomous automaton or part of a user's inventory.

Composition means that:

- the parent has its own `I/O/H/S/F/E`;
- child automata can process part of the work;
- the parent's force/energy can be aggregated from the children, but not necessarily
  by simple addition;
- the parent's state depends on the state of the children;
- "organization collapse" — in the target model, failure of composition, not simply
  `stat <= 0`; for a start the simplification "loss of force" is used.

### 1.4. Nature

Nature is described by the same automata, but with physical/biological
handlers and without subjective goals. This is important: there is no need to turn a river into
"an agent with interests". It has inputs (rain, heat, pollution), outputs
(drainage, erosion, evaporation), states (level, temperature), force (river bed,
head), energy (kinetic/potential) and work (transport of water and
sediments). A person can send it work (dam, discharge, water intake), and
it — to a person (flood, harvest, disease).

---

## 2. Current model

| Question | Decision | Status / where closed |
|---|---|---|
| Model core | 4-2-1 | §2.6: units and limits of `F/E/W`, `H/S` in §2.3 |
| Energy | one universal; conversion through context and handlers, with losses | §2.6 and §2.12: losses, entropy, prices, exchange |
| Success | logistic formula from premises: skills, authority, resistance | §2.11: predictors, coefficients, binarity and margin |
| Relations | asymmetric | §2.10: axes, storage, update, obligations; full influence of `trust/fear/respect` is open (§7.0) |
| Reasonableness | BDI / non-BDI; characters and organizations — BDI; tank and car — not | §2.9: player directives and autonomy boundaries |
| Time | infinite RTS with real time in seconds and acceleration like in Uboat | §2.5: hybrid of arena and campaign; production planner is open (§7.0) |
| Victory | there is no objective victory | §2.3.4: `win/lose/neutral`, infinite horizon |
| Defeat | character death at `health <= 0`; `force = 0` — loss of influence; organization collapse | §2.3.4: first slice; health/wounds/disease are BDI states; the economy of collapse is open (§7.0) |
| Organization collapse | for a start — loss of force; later — a deeper criterion | §2.3.4: threshold `0.05` and `COLLAPSE_GRACE_DAYS = 2`; criterion is open (§7.0) |
| Dismissal | transition to another role, not defeat | §2.3.4: role change and labor market; automatic career is open (§7.0) |
| Old scales | projections of the core, not independent resources | §2.8: registry of projections and snapshot; full migration of `power/cohesion` is open (§7.0) |
| Layers | integrated: skills grow, characters act, objects are automata | skills and autonomy are closed (§2.3.4, §2.9); objects are the next layer (§8 item 9) |
| Implementation | started with the `core41` and `agents` slice | remaining work — §7.0, not the whole of section §7 |

### 2.1. Logistic success

Minimal form:

```text
p = sigmoid(
    β0
  + β_skill * skill
  + β_authority * authority
  - β_resistance * resistance
  + β_context * context
)
```

where `resistance` is not only "the strength of the target", but also its handler/state/input:
the same influence can be accepted, rejected, reprocessed or
amplified. Context may include relations, the participation of third automata,
preparation, the amount of work.

These questions are closed in §2.11:

- one named formula with default coefficients and
  per-action override;
- success is binary (`roll < chance`), margin `chance - roll` — diagnostics;
- `F/E/H` enter through skill, `authority`, disease/wound and resistance;
- normalization — logit with bounded coefficients `[-10, 10]`;
- `β` is calibrated by replay over seed and recorded margin;
- "premise" — skill, authority, resistance, open window, environmental
  pressure, reconnaissance weak point and volume of work.

### 2.2. Asymmetric relations

For each pair, two directions are stored:

```text
R_ij ≠ R_ji
```

This applies to characters, nodes and the player. Help can raise
the recipient's trust but cause envy/suspicion in the sender;
coercion can increase fear in one and resentment in another.

Adopted dimensions of the first slice: `affinity`, `trust`, `fear`, `respect`.
`obligation` is not an axis: it is a separate ledger `ObligationLedger`
(§2.10), and `reputation` is `standing`/position.

Implementation (`campaign/world_relations.py`, public entry —
`campaign.world.WorldEngine`):

- the scalar legacy scale `node["relations"]` remains a projection of `affinity`;
  the full axes sit alongside in `node["relation_axes"][target]`, so old
  saves, `_ai_score()` and the UI do not break;
- `relation_axes(source, target)` and `set_relation_axes(...)` — public API
  for directed axes; `_shift_relation()` updates the forward and reverse
  directions separately;
- by default the reverse direction receives `RELATION_BACK_SHARE = 0.5`
  of the effect, and content can set `relation_back`, `relation_axes`,
  `relation_axes_back`, `node_relation_back` and `node_relation_axes` explicitly;
- for a character, the fields `affinity/trust/fear/respect` are its feelings toward the player,
  and `player_relations` — the player's attitude toward the character; the effect keys
  `player_affinity/player_trust/player_fear/player_respect` update
  the second direction and do not rewrite the character's nature;
- `character_relations()` returns both directions, `player_relation()` —
  the player's projection; the world snapshot stores the node axes and `player_relations`;
- the character card shows `fear`/`respect` if they are non-zero.

Obligation is closed in §2.10 (`ObligationLedger`), and node asymmetry
is shown in the structure card. What remains open is the full influence of the
`trust/fear/respect` axes on input/handler/output: currently `affinity`
is used in autonomy and `_ai_score()`, and `relation_effect()` — on
receiving work.

### 2.3. Defeat without victory

Removed:

- objective victory;
- the condition "survived to day 31 — won";
- a final `win` as a goal.

Only defeat conditions remain:

- character death at `health <= 0`; health, wounds and disease are
  BDI states; `force = 0` means loss of influence, not death;
- organization collapse.

This changes the genre: instead of "manage to accumulate standing" — an infinite RTS where
the player sustains life/the organization and achieves their goals, but the game does not
declare them an objective victory.

Dismissal is a **transition to another role**, not defeat. Defeat is only
death or organization collapse.

Dismissal, role change and access to work are implemented in §2.3.4. The
economy of collapse and a clearer fragility signal in the UI remain open —
§7.0.

#### 2.3.1. The first health model

Health is a separate state `S`, not another form of energy:

```text
health ∈ [0, max_health],  max_health = 100
death at health <= 0
```

Rules of the first slice (implemented in `core41/model.py` as constants):

> The threshold `health <= 0` applies both in the duel slice `core41` and in the
> BDI layer of the campaign (`campaign/agent_model.py`). Exhaustion and disease
> reduce health; `force = 0` means loss of influence, not death.

| Parameter | Value | Meaning |
|---|---|---|
| `HEALTH_MAX` | `100` | starting and maximum health |
| `HEALTH_CRITICAL` | `25` | critical threshold (auto-pause, HUD) |
| `HEALTH_REST_REGEN` | `0.78`/tick | rest at `E > 0` gives a gain |
| `HEALTH_STARVE_DECAY` | `0.20`/tick | at `E = 0` health drops |
| `HEALTH_DAMAGE_RATIO` | `0.25` | share of damage overflow going to health |
| `HEALTH_FACTOR_MAX` | `10.0` | ceiling of any state multiplier |
| `HEALTH_ATTACK_FLOOR` | `0.50` | lower bound of the health attack multiplier |

Damage is absorbed by force `F` first; the remainder after `F = 0` goes to health.
Therefore `F = 0` means loss of influence, but not death: the character can
rest and recover. `REST` returns `F`, `E` and a little health;
work at zero energy accelerates exhaustion.

State multipliers (`health_factors`) describe age, disease, stress and
care without introducing separate energy types:

```text
exhaustion     = aging · illness · stress
damage         = aging · illness
recovery       = care / max(0.25, illness)
```

Each multiplier is clamped to `[0, 10]`. Default values are `1.0`
(`DEFAULT_HEALTH_FACTORS`). In active scenes they can be set explicitly:
`--health-factors aging=1.5,illness=2,care=0.8` or
`ArenaAgent.set_health_factor(...)`.

It is important not to conflate two different concepts:

- `illness` in `health_factors` — **constitutional vulnerability** (age,
  chronic condition, resistance), a static multiplier;
- `sickness` — **current acute disease** as a process `[0, 1]` that
  progresses, is treated and deals damage over time (§2.3.3).

They coexist: `illness` sets sensitivity, `sickness` — the severity of the
process. To avoid penalizing the character twice, `illness` affects the
progress/recovery of the disease and overall damage, but does not multiply damage from
the current `sickness` (§2.3.3).

#### 2.3.2. Health calibration

Calibration is the reproducible experiment
`experiments/exp_health_calibration.py`: 50 matches of 2000 ticks by default,
at least 100 to check the bands; QTable versus BDI, no checkpoint,
deterministic seeds. This is calibration of the duel slice, not of policy
balance.

Active bands:

- **control arm** (`with_env=False`): death 35–60%, capture 15–35%,
  timeout 10–35%, median 300–900 ticks, starvation 15–35% of damage;
- **active play** (`with_env=True`): death 55–90%, capture 10–35%,
  timeout 0–20%, median 300–900 ticks, starvation 15–35% of damage.

Current calibration (N=200, steps=2000, QTable versus BDI):

| Metric | `with_env=False` | `with_env=True` |
|---|---:|---:|
| death | 58.5% | 67.0% |
| capture | 23.5% | 32.5% |
| timeout | 18.0% | 0.5% |
| median ticks | 439 | 345 |
| health damage per match | 216.7 | 120.5 |
| starvation damage | 22.9% | 17.2% |
| critical ticks/match | 40.4 | 43.5 |
| recoveries from critical/match | 0.14 | 0.21 |
| `goal` events | — | 120 / 200, median 311 |
| `collapse` events | — | 0 |

Meaning: health is a real cause of defeat; capture remains a secondary
outcome; there is a way out of the critical state. In active play the
environment reinforces work almost constantly, so the duel is more decisive:
timeout was observed 0–1 times per 200 matches, and the lower band bound was
lowered to 0.

The diagnostic arm without fog (`--no-fog`, N=100) gives
`53.0 / 24.0 / 23.0` without the environment (within the bands) and
`61.0 / 39.0 / 0.0` with the environment: active-play capture exceeds the
upper bound of 35%, because without fog the policy chooses the moment of
dominance more precisely. Combat mode uses fog (`fog=on`).

Verification:

```bash
python3 experiments/exp_health_calibration.py --baseline
python3 experiments/exp_health_calibration.py --seeds 100
python3 experiments/exp_health_calibration.py --seeds 100 --with-env
python3 experiments/exp_health_calibration.py --sickness 0.5 --with-env
python3 experiments/exp_health_calibration.py --seeds 100 --no-fog
```

`CALIBRATABLE` includes `HEALTH_*`, `SICKNESS_*`,
`TREAT_ENERGY_FRACTION`, `CONTAGION_*`, `CAPTURE_STREAK`, `WOUND_*`,
`ENV_BONUS`, `HEALTH_ATTACK_FLOOR`, `INTEL_ATTACK_BONUS`,
`INTEL_DAMAGE_BONUS`, `FORCE_WORK_RATIO`, `INFO_COST_FACTOR`,
`CHARGE_DAMAGE_BONUS` and `INFO_PRESSURE_PER_WORK`. Overrides are looked up
in `core41.model`, `core41.arena` and `core41.environment`, so capture,
wound, reconnaissance and environment constants are calibrated like health.

Calibration must be repeated after a change of policies, checkpoint, rewards,
damage formulas, environment schedule/seasonality or observation features:
the bands apply only to the current duel slice. Previous calibration history
is in the archive.

#### 2.3.3. Disease and treatment

Disease is a separate state `sickness ∈ [0, 1]`, not energy and not a constant
multiplier. It changes over time and affects health, damage and rest
(`core41/model.py`):

| Parameter | Value | Meaning |
|---|---|---|
| `SICKNESS_MAX` | `1.0` | ceiling of disease severity |
| `SICKNESS_CRITICAL` | `0.75` | severe disease threshold (UI, auto-pause) |
| `SICKNESS_HEALTH_DECAY` | `1.5`/tick | health damage at `sickness = 1` |
| `SICKNESS_DAMAGE_BONUS` | `0.5` | addition to damage overflow at `sickness = 1` |
| `SICKNESS_PROGRESS` | `0.004`/tick | passive progression without rest |
| `SICKNESS_REST_RECOVERY` | `0.01`/tick | reduction of disease by rest |
| `SICKNESS_TREAT_RATE` | `0.08` | removal of disease by the `TREAT` action |
| `TREAT_ENERGY_FRACTION` | `0.10` | share of `max_energy` that `TREAT` costs |
| `CONTAGION_CHANCE` | `0.35` | infection chance at `sickness = 1` per contact |
| `CONTAGION_SEVERITY` | `0.50` | share of the source's disease transmitted by contact |
| `SICKNESS_WORK_PENALTY` | `0.60` | reduction of work capacity at `sickness = 1` |
| `SICKNESS_WORK_FLOOR` | `0.40` | lower bound of the sick person's work multiplier |

Rules:

```text
disease damage        = SICKNESS_HEALTH_DECAY · sickness · aging
overflow multiplier   = 1 + SICKNESS_DAMAGE_BONUS · sickness
progress without rest = SICKNESS_PROGRESS · aging · illness · stress
recovery              = base · care / max(0.25, illness)
infection chance      = CONTAGION_CHANCE · source_sickness
transmitted severity  = CONTAGION_SEVERITY · source_sickness
work capacity         = max(SICKNESS_WORK_FLOOR,
                           1 - SICKNESS_WORK_PENALTY · sickness)
work success          = sigmoid(... + 2.2 · skill · work_capacity ...)
```

`illness` enters the dynamics of the disease (progress, rest, treatment) but
does not multiply damage from already accumulated `sickness` again: otherwise
a character with `illness = 2` would get both a more severe process and
doubled damage for the same severity. Disease damage depends on the current
`sickness` and age fragility `aging`; `illness` is applied once.

Acute disease reduces work success through `work_effectiveness()` — a separate
multiplier in the `success_probability` logit. It does not overwrite the
stored `skill`, does not make `E` more expensive and does not depend directly
on `health_factors.illness`. At `sickness = 0` the previous calibration is
preserved.

`REST` reduces `sickness` by `SICKNESS_REST_RECOVERY · care / max(0.25,
illness)`. Treatment is available as the API `Automaton.treat(amount)` /
`ArenaAgent.treat(amount)`; `infect(severity)` sets the disease and does not
lower an existing one.

The source of disease is an explicit initial state `--sickness`, `infect()` or
an item/scenario through the API. Transmission is contact-based and
asymmetric: after a **successful** `WORK form="force"` the source can infect
the recipient (`CONTAGION_CHANCE · sickness`), transmitting
`CONTAGION_SEVERITY · sickness`. `info` work, a dead recipient and maximal
disease give no transmission.

Treatment is the sixth action `TREAT` in `CORE_ACTIONS` (`REST` + `TREAT` +
four works `force`/`info`). `TREAT` costs `TREAT_ENERGY_FRACTION = 0.10` of
`max_energy`, removes `SICKNESS_TREAT_RATE = 0.08` of disease and is useless
at `sickness = 0`. The policy sees `self_sickness`/`opponent_sickness`; BDI
adds disease features and `is_treat`, QTable includes disease in the state
key. `ArenaAgent.actions()` and `DuelWorld.legal_actions()` offer `TREAT` only
at `sickness > 0`, so a healthy duel keeps the previous set of five actions.

Persistence is separated explicitly:

- match state — `F`, `E`, time, pressure, capture counters and history;
- character state — `H` and `sickness`; it is carried over through
  `ArenaAgent.condition_state()`/`load_condition(state)`;
- `reset_state()` — a hard reset of the match: returns `H = 100` and
  `sickness = 0`;
- there are no client-side arena saves anymore; policies are loaded from a
  checkpoint.

Calibration with disease (N=100, steps=2000, `--with-env`, fog):

| `--sickness` | death | capture | timeout | median | starvation damage |
|---|---|---|---|---|---|
| `0.00` | 66% | 33% | 1% | 333 | 16.3% |
| `0.25` | 75% | 25% | 0% | 354 | 15.9% |
| `0.50` | 71% | 29% | 0% | 362 | 15.9% |
| `0.75` | 66% | 34% | 0% | 358 | 19.4% |

Disease does not give a monotonic shift: at `0.25` death is maximal, then
decreases, capture grows, and starvation damage fluctuates around 16–19%. The
penalty to work success reduces the sick character's aggression, so rest and
treatment remain a working way out. Use at least 100 matches to check the
bands.

#### 2.3.4. Disease and death in the campaign

The campaign `WorldEngine` uses the same physiology with a daily step
(`campaign/world_day.py` — mechanics, `campaign/world_support.py` —
constants, public entry — `campaign.world.WorldEngine`):

| Parameter | Value | Meaning |
|---|---|---|
| `CAMPAIGN_HEALTH_REGEN` | 1.0/day | recovery of a healthy character |
| `CAMPAIGN_SICKNESS_PROGRESS` | 0.01/day | disease progression |
| `CAMPAIGN_SICKNESS_HEALTH_DECAY` | 6.0/day | damage at `sickness = 1` |
| `COLLAPSE_POWER` | 0.05 | organization force threshold |
| `COLLAPSE_COHESION` | 0.05 | organization cohesion threshold |
| `COLLAPSE_GRACE_DAYS` | 2 | consecutive days below the threshold before collapse |
| `COLLAPSE_LEGITIMACY` | 0.02 | deep fragility signal (does not end the game yet) |
| `DISMISSAL_STANDING` | 0.05 | standing at which a role change occurs |
| `DISMISSAL_LEGITIMACY` | 0.08 | structure legitimacy for a role change |
| `ROLE_CHANGE_COOLDOWN_DAYS` | 5 | cooldown after a role change |
| `LEGITIMACY_RECOVERY` | 0.02/day | legitimacy recovery on calm days |
| `DECAY_STRAIN_COHESION` | 0.010/day | cohesion erosion at low legitimacy |
| `DECAY_STRAIN_POWER` | 0.005/day | force erosion at low legitimacy |
| `DECAY_CRISIS_COHESION` | 0.020/day | cohesion erosion in crisis |
| `DECAY_CRISIS_POWER` | 0.010/day | force erosion in crisis |
| `DECAY_BROKE_WEALTH` | 0.10 | empty treasury threshold |
| `DECAY_BROKE_COHESION` | 0.010/day | extra erosion with an empty treasury |
| `DECAY_RECOVERY_LEGITIMACY` | 0.45 | legitimacy at which recovery starts |
| `DECAY_RECOVERY_COHESION` | 0.005/day | cohesion recovery of a healthy structure |
| `DECAY_RECOVERY_POWER` | 0.005/day | force recovery of a healthy structure |
| `CAMPAIGN_ENERGY_MAX` | 100.0 | daily action budget capacity (`campaign/actor.py`) |
| `CAMPAIGN_INFLUENCE_INCOME` | 0.04/day | base influence income |
| `CAMPAIGN_INFLUENCE_PER_AUTHORITY` | 0.21 | influence bonus per office authority |
| `CAMPAIGN_FAVOR_INCOME` | 0.03/day | base favor income |
| `CAMPAIGN_FAVOR_PER_STANDING` | 0.20 | favor bonus per standing |
| `CAMPAIGN_SKILL_GAIN` | 0.03 | skill gain for a successful action |
| `CAMPAIGN_SKILL_FAILURE_GAIN` | 0.01 | gain for a failure |
| `CAMPAIGN_SKILL_CAP` | 0.90 | skill saturation from practice |
| `CAMPAIGN_WOUND_MAX` | `WOUND_MAX` (0.5) | persistent wound ceiling |
| `CAMPAIGN_WOUND_HEALTH_DECAY` | 4.0/day | health damage at `wound = 1` |
| `CAMPAIGN_WOUND_REGEN_PENALTY` | 0.5 | rest multiplier with a wound |
| `CAMPAIGN_WOUND_TREAT_AMOUNT` | 0.25 | standard wound treatment dose |
| `CAMPAIGN_WOUND_DODGE_SKILL` | `command` | skill that reduces wound risk |

The campaign character (`CampaignActor`, `campaign/actor.py`) lives on the
same 4-2-1 core as the arena:

- `E` — the character's universal energy; in the daily slice it is the action
  budget: one action costs `CAMPAIGN_ENERGY_MAX / actions_per_day`;
- `F` — `standing` in `[0, 1]`; writing `player_resources["standing"]` through
  `_PlayerResources` synchronously changes `F`;
- `H`/`sickness` — health and disease as BDI states/conditions; death occurs
  at `F <= 0`, and exhaustion or disease zero `F` before it becomes a separate
  death threshold;
- `wound` — a persistent wound `[0, CAMPAIGN_WOUND_MAX]`, separate from
  disease. A wound removes health every day
  (`CAMPAIGN_WOUND_HEALTH_DECAY · wound`) and cuts rest recovery
  (`(1 - CAMPAIGN_WOUND_REGEN_PENALTY · wound)^2`). The source is a failed
  risky action: only moves with `wound_risk` in the world config or from
  `WOUND_RISKY_ACTIONS` (`duel`, `sabotage`, `enforce_order`, `martial_law`,
  `embargo`, `strike`) wound with chance `CAMPAIGN_ACTION_WOUND_CHANCE`;
  severity reduces `command`. Treatment — `TREAT_WOUND` in `CampaignEnv`: one
  day action removes `CAMPAIGN_TREAT_WOUND_AMOUNT = 0.25` of the wound;
  `action_cost` may set `"wound"` as its own price. In the reward, wound
  growth is penalized as health loss;
- `actions_left` — not a second counter but a projection of
  `floor(E / energy_per_action)`; the setter recalculates `E`. The campaign
  observation exposes `energy/max_energy/force/max_force`;
- `to_dict()`/`load_snapshot()` save `energy` and `force` together with
  conditions; old saves without them are restored from `actions_left`.

**Skill growth.** `WorldEngine.execute()` calls `_grow_player_skills()` after
resolving an action. The domain is taken from the target (`inspect`/
`build_network` are available in all domains, and the addressee determines what
the hero learns), otherwise from `actor.domains`. Success gives
`CAMPAIGN_SKILL_GAIN`, failure — `CAMPAIGN_SKILL_FAILURE_GAIN`; the gain is
split between the domain skills and decreases towards `CAMPAIGN_SKILL_CAP`.
`aptitudes` are recalculated as a derivative, `_refresh_items()` reopens items
by `min_skills`. The starting profile (0.12) can grow to `seek_promotion`
(0.18) and higher offices (0.28+). In `CampaignEnv` career actions are
excluded from `legal_actions()` by default; `career_actions=True` opens them
for calibration.

**Action economy.** Influence and favors are a political projection of `E`,
not a second budget. `_apply_daily_income()` returns
`CAMPAIGN_INFLUENCE_INCOME + CAMPAIGN_INFLUENCE_PER_AUTHORITY * authority`
influence and `CAMPAIGN_FAVOR_INCOME + CAMPAIGN_FAVOR_PER_STANDING * standing`
favors every day while the hero is alive and holds an office. Income grows
with office and standing, but the daily `E` budget remains the limit.

**Story finales.** The `storyline` block in the world config sets a chapter:
`min_day`, `deadline_day`, `win.standing_at_least`,
`lose.standing_at_most` + `lose.days` and texts.
`WorldEngine._check_storyline()` checks the rules at the day boundary: early
failure — several consecutive days below the trust threshold; on
`deadline_day` the chapter ends in victory, defeat or `neutral`. Without a
`storyline` block the world remains infinite. `world_outcome` links the
outcome to the UI and `CampaignEnv`.

- the hero and every character have `health`, `sickness`, `alive`; initial
  values are read from the config (`condition.health/sickness` of the world
  and `health/sickness` of a character), API —
  `infect_player`/`treat_player`, `infect_character`/`treat_character`;
- `end_day()` progresses disease and deals damage; a healthy character
  recovers health;
- hero death (`health <= 0`) ends the campaign in defeat; character death sets
  `alive = false` and forbids actions with it;
- organization collapse — `power` or `cohesion` of the hero's node is not
  above `0.05` for `COLLAPSE_GRACE_DAYS` consecutive days; a complete zero of
  both scales — immediately. The counter updates at most once a day
  (`_collapse_day`). `organization_status()` returns `strain`, `pressure`,
  `collapse_days`, `collapse_in` and `deep_risk`;
- dismissal is a role change, not defeat: at
  `standing <= DISMISSAL_STANDING` or structure legitimacy
  `<= DISMISSAL_LEGITIMACY` `_dismiss()` removes the office, tries to grant
  another available role in the same structure and otherwise leaves the hero
  `attached=False`; `resign` uses the same path without automatic transfer.
  `dismissed`/`dismissal_count`/`career_history` record the event, and the
  campaign continues. A role change happens at most once a day
  (`_dismissal_day`) and at most once per `ROLE_CHANGE_COOLDOWN_DAYS = 5`
  days; `_apply_legitimacy_recovery()` returns `LEGITIMACY_RECOVERY = 0.02`
  for calm days, but not below the collapse threshold.
  `_apply_organizational_drift()` closes the economy of collapse: at low
  legitimacy cohesion falls, in crisis force falls too, an empty treasury
  accelerates erosion, and healthy legitimacy and treasury restore the
  scales. In `CampaignEnv` an office loss without replacement is a terminal
  neutral outcome (`terminal_reason="dismissed"`), not a zombie episode;
- infinite frame: `WorldEngine.infinite=True` by default, passing `days` only
  marks `horizon_passed`; `end_storyline()` sets `ending`
  (`win`/`lose`/`neutral`), `neutral` gives no terminal bonus. In
  `CampaignEnv` there is a `TREAT_SELF` adapter (one day action removes
  `CAMPAIGN_TREAT_AMOUNT = 0.20` of disease); `target_mode="all"` opens
  actions on all addressees, `target_mode="first"` keeps the narrow mode;
- `to_dict()`/`load_snapshot()` save hero and character conditions, day,
  career, `dismissed`/`dismissal_count`/`last_role_change_day`/
  `collapsed`/`collapse_days`/`ending`; old saves without fields get safe
  values;
- `WorldScreen` shows `H` and disease in the header, the battlefield panel —
  a disease bar; at `attached=False` the button leads to a new office choice.

**Planner.** `campaign/planner.py`: `WorldEngine.schedule_intent()`/
`IntentQueue` postpone events to future days, `_run_intents()` executes them
at the start of `end_day()` before the AI turn, and the queue is part of the
snapshot. Kinds — `message` (log) and `contact` (the character initiates
contact). A character with `autonomous: true` schedules contacts itself;
autonomy is off by default. Intraday ticks are closed by A5, priorities and
intent cancellation — by slice 2.

**BDI on the campaign slice.** Arena `BDIPolicy` weights encourage rest
(`+0.8` for `END_DAY`) and punish work (`-0.4`), so the baseline always ended
the day. `campaign_weights_from()` builds a separate campaign prior (`END_DAY`
`-0.6`, an ordinary action `+0.6`, an action code `+0.3`); `score()`/
`observe()` choose the weight set by observation type. Campaign weights are
trained and saved in the checkpoint (`campaign_weights`); an old checkpoint
without the field gets the prior on top of the arena weights.

**Node autonomy.** Each node chooses at most one action per day:
`_ai_action()` iterates actions with `ai != false`, discards those unavailable
by actor/cost/requirements and maximizes the weighted sum of the node's
`interests`, relations with the target, polity bonus and a deterministic roll.
Slice A5 distributes turns over intraday slots (`_node_slot()`):
`tick(max_slot=...)` runs nodes whose slot has arrived, `end_day()` plays the
rest. `node_action_day` records the fact of a turn and is part of the
snapshot, so `tick()` and `end_day()` do not double an action. Long-term node
strategies are read from JSON and affect `_ai_score()` (A10, §2.3.6).

**Campaign calibration.** `experiments/exp_campaign_calibration.py` measures
what a policy does over the horizon. Run N=50, days=30, warm-up of 5 episodes,
held-out seeds 100000+ (A5): `bdi` — 56% agent / 4% opponent / 40% neutral,
`qtable-campaign` — 42/0/58, `mlp` — 68/0/32; median days 30, no truncations.
Median maximum skill `0.38–0.68`; no collapses or deaths. For `bdi` median
`standing` reaches `1.0`, `27/50` episodes hit the ceiling — saturation of a
successful line, not a mechanics error. Before A5 role changes were a daily
automatic; cooldown and legitimacy recovery reduced churn to `0.4–0.5` per
episode. Thresholds and the deadline remain the first slice, not fitting to a
desired result.

**Disease transmission.** `WorldEngine._spread_contagion()` checks living
actors in one node: if exactly one is sick, the recipient with chance
`CAMPAIGN_CONTAGION_CHANCE · sickness` adds
`CAMPAIGN_CONTAGION_SEVERITY · sickness` of the source. The roll is
deterministic (`_roll("contagion:...")`), the `infection` event goes to the
log and `changes`, transmission happens after daily progress. Without an
initial disease transmission is inert, so old worlds and calibration do not
change.

#### 2.3.5. The arena environment actor

`core41/environment.py` contains `ArenaEnvironment` — an external actor that
does not fight and belongs to neither side. With `with_env=True` it ticks with
the match, and its schedule is visible to the policy.

| Parameter | Value | Meaning |
|---|---|---|
| `ENV_EVENT_INTERVAL` | 17 ticks | strain period |
| `ENV_RELIEF_INTERVAL` | 31 ticks | relief period |
| `ENV_ILLNESS_INTERVAL` | 500 ticks | environmental disease source period |
| `ENV_WOUND_INTERVAL` | 700 ticks | acute wound period |
| `ENV_ENERGY_DRAIN` | 2.0 | `E` loss on strain |
| `ENV_HEALTH_DRAIN` | 0.2 | `H` loss on strain |
| `ENV_ENERGY_RELIEF` | 3.0 | `E` return on relief |
| `ENV_HEALTH_RELIEF` | 0.1 | `H` return on relief |
| `ENV_SICKNESS` | 0.04 | `sickness` gain at the disease source |
| `ENV_WOUND_DAMAGE` | 3.0 | direct `H` damage from an acute wound |
| `ENV_DEFENSE_MATCH` | 0.70 | pressure share when the channel matches `defense` |
| `ENV_SEASON_LENGTH` | 240 ticks | season length |
| `ENV_SECONDARY_SHARE` | 0.5 | effect share for the second side |

Seasons (`SEASONS`) set the event force multiplier: `calm` — `0.60`,
`lean` — `1.00`, `harsh` — `1.30`, `recovery` — `0.80`. Asymmetry
(`asymmetric=True`, default) picks the primary side of an event by
deterministic rotation: it receives the full effect, the second —
`ENV_SECONDARY_SHARE`. With `asymmetric=False` events are symmetric.

Besides strain and relief the environment gives two rare state sources:
`illness` (`ENV_ILLNESS_INTERVAL`) raises the target's `sickness` by
`ENV_SICKNESS` with the seasonal multiplier, and `wound` (`ENV_WOUND_INTERVAL`)
deals direct `H` damage of `ENV_WOUND_DAMAGE`. Both events respect asymmetry
and do not act on a dead side. These are **acute** wounds (external damage),
not a separate persistent wound state.

**Environment defense.** `ArenaEnvironment.defense` returns `force` in
seasons with a multiplier `>= 1.0` and `info` in calm seasons; `in_open` is a
synonym for `window_open()`. `ingest(work, form)` multiplies pressure by
`ENV_DEFENSE_MATCH` (`0.70`) if the channel matches the current `defense`:
spamming one channel is weaker than alternating `force`/`info`. `ArenaMatch`
passes `work.form`; old `ingest(work)` calls are treated as `force`.

`public_state()` returns `season`, `season_multiplier`, `strain`, `relief`,
`illness`, `wound`, `next_event`, `next_relief`, `next_illness`,
`next_wound`, `last_target`, `asymmetric`, `defense`, `in_open`.
`ArenaMatch` moves `strain`/`season_multiplier` into
`Observation.env_pressure`/`Observation.env_season`; BDI/MLP/QTable receive
these features (slot 22 — `env_window`, `duel-mlp` — 30 features). With
`with_env=False` the features are neutral (`0.0`/`1.0`).

`ArenaEnv` uses `with_env=True` by default — train/serve match active play;
`--no-with-env` and `with_env=False` enable the control arm. `ArenaMatch`
keeps `with_env=False` for backward compatibility of direct calls;
`BattlefieldModel` sets `env` to a real object. The multi-phase environment
plan is closed by A12: `plan`/`plan_path` set a sequence of seasons, an
intermediate phase does not end the duel but moves the background to a new
horizon. Calibration with `with_env=on` (N=200): death `67.0%`, capture
`32.5%`, timeout `0.5%`, median `345`, starvation damage `17.2%` — all
§2.3.2 targets within tolerance.

#### 2.3.6. Long-term campaign goals, labor market and migration

**Node strategies.** `campaign/node_strategy.py` reads strategies from
`world["strategies"]` or an external `strategies_path`. A record sets
`nodes`/`target` selectors (`ids`, `domains`, `levels`, `kinds`, `polities`,
`tags`), `goal.stat` with `target`/`direction`, `horizon_days`, `actions`
weights and `bonus`. The bonus decreases with progress and is added to
`_ai_score()`; a completed or expired strategy applies `completion`/
`expiry.stats` once and writes a `kind="strategy"` event. Progress lives in
`node_strategy_state`; the public slice is `strategy_progress()`. Example —
`configs/worlds/agora_strategies.json` (order, knowledge, care, exchange).

**Labor market.** Settings — `world["labor_market"]`: `rivals`,
`refresh_days`, `structure_quota`, `quota`, `weights`
(`skill`/`standing`/`connection`), `rival_base`, `rival_spread`, `rank_bonus`.
The queue is stable within a `day // refresh_days` block and rotates between
blocks; `structure_quota` limits candidates from one structure, `quota` — the
number of places for a node/domain. `vacancy_board()` returns a flat list of
vacancies; `office_options()` keeps `competition` and adds
`generation`/`refresh_in`.

**Saves.** `SAVE_VERSION = 4`. `migrate_save()` additively moves version
1 → 2 (`node_strategy_state`, `environment_plan`), 2 → 3 (party dialogue
memory) and 3 → 4 (`CAPABILITY_SCHEMA_VERSION = 2`, `WORK_TRACE_VERSION = 1`);
an unknown future version is returned as is with a warning. `save_game()`
writes containers of the current version; `load_game()` migrates an old file
before handing it to `view.app`.

**Story arcs.** `agora_crisis`, `agora_reform`, `agora_legacy` are separate
JSON files in `configs/storylines/` with their own scenes and `world_outcome`
conditions. New content is added without code changes: the main file refers to
`world_path`, `character_creation` and `scenes`.

### 2.4. Integration of layers

The layers are not separate simulators. They are different manifestations of one
4-2-1 ontology:

- **Skills** — handlers and states of the automaton. They grow from work,
  training and mistakes, affect the probability of success and the quality of work. A skill
  is not a cosmetic bonus to a number.
- **Characters** — BDI automata. They have their own `F/E/S`, beliefs, desires,
  intentions, memory and asymmetric relations. They act without the player and
  change the world; the player is not the center of the simulation.
- **Objects** — also automata. They have inputs, outputs, handlers,
  state, force and energy. They can help the user, harm them,
  require power/conditions or act autonomously. An object is not just
  `+stat` to a line.
- **Organizations** — composite BDI automata; nature — non-BDI automata with
  physical/biological handlers. A tank, a car and an ordinary
  tool are also non-BDI: they have handlers and state, but no
  beliefs, desires and intentions.
- **The player** — a BDI automaton under human control: they have health,
  energy, force, state, needs and relations. They are not an external
  observer moving pieces.

Consequences:

- one cannot add an object as a modifier, a character as a script, and a skill as a
  number without describing their work, cost and context;
- skill progression must be tied to real work, not to an
  arbitrary `+1`;
- autonomous characters must have their own goals and constraints, otherwise
  they will again become decoration;
- objects must have working conditions and a price, otherwise they will become free
  bonuses.

Skill growth from work with saturation `CAMPAIGN_SKILL_CAP` is closed in §2.3.4.
Open as the next layer (not blockers of §7.0, see §8 item 9): can an object
act against the user, whom does it obey, how does the player learn about the
actions of characters off-screen and can work be delegated to them.

### 2.5. Time and frame

Decision: **an infinite RTS with real time in seconds** and acceleration,
as in Uboat.

Adopted:

- the base simulation step is a second; actions have duration, and work
  can be continuous;
- speeds are explicit multipliers `≥ 1x`; pause, slowdown below `1x` and rewind
  are forbidden. The arena keeps its own legacy set
  `pause/1x/2x/4x/8x/16x`, but this is not the campaign time model;
- acceleration is automatically interrupted on critical events;
- the simulation continues when the game window is minimized; in the first slice
  of the campaign this is limited day catch-up via `campaign.clock`, and on full
  closing of the game progress between sessions is limited by `saved_at` and
  `max_offline_days`;
- BDI automata think about decisions by events/schedule, not every frame;
- non-BDI automata process inputs event-wise, without "thoughts";
- the current `WorldEngine` keeps the daily boundary, but receives
  intraday slots and an intent queue (a hybrid planner);
- defeat is possible at any moment, not at the end of a 30-day scenario;
- dismissal is a transition to another role, not defeat. Defeat is only
  death or organization collapse;
- for a start, organization collapse is considered loss of force; a deeper
  criterion remains in §7.0.

The first real-time slice is implemented in `core41/clock.py`
(`SimulationClock`) for the **arena**: base tick `1 s`, speeds
`0/1/2/4/8/16x`, accumulation of whole ticks, pause preserving the selected
speed, auto-pause on critical health and match completion,
catch-up limit `MAX_CATCHUP_TICKS = 64`. On loss of focus the arena
continues `update` but skips rendering, so the simulation runs in the
background. The campaign of automata and free mode live by physical time
`1:1` with a multiplier `speed ≥ 1x`, without user pause.

A **hybrid planner** is adopted:

- the arena runs at a fixed step of `1 s`; catch-up is limited, so the window does not
  hang after minimizing;
- the campaign remains daily at the move boundary, but receives intraday
  slots (`SLOTS_MAX = 3`) and an event queue `IntentQueue`: an intent
  is executed in the tick when its slot matures, and `end_day()` plays out
  the remainder of the day;
- the snapshot stores the intent queue and the day/slot of execution, but not
  accumulated seconds: after loading, time continues from the boundary, and
  offline catch-up does not duplicate already executed events;
- performance is limited by `MAX_INTENTS = 64` (the furthest events
  are discarded) and by tick idempotency: an executed intent is removed
  from the queue;
- BDI automata think by events/schedule, non-BDI process inputs
  event-wise, not every frame.

Residual questions are summarized in §7.0. The items below are closed by the first
slice and are not blockers: collapse threshold `0.05` and grace days,
saving the queue/day/slot in the snapshot, observable tick cost and
limited progress after fully closing the game.

### 2.6. Units `E/F/W`, limits and losses

A normalized scale is adopted: `E` and `F` are not types of energy, but two scales
of one ontology, both with a ceiling `max_*` (for a character — `100` points).
One point of `E` is the work an automaton can pay for; `E = 0` is
the exhaustion boundary, not death. One point of `F` is simultaneously a reserve of
structural integrity and throughput per tick: damage first
consumes `F`, and the volume of work is limited by
`F · duration · FORCE_WORK_RATIO`. `H` is a state `S` and a BDI condition, not
a third metric. In the duel slice `core41` death occurs at `H <= 0`;
the target semantics of a BDI character is death at `F <= 0`, while health, wounds and
disease press on force and energy.

Conversion of work always involves losses (`core41/model.py`):

```text
arrived = amount · efficiency(form)
stored  = arrived · ENERGY_STORAGE_SHARE
loss    = amount - arrived        # did not reach the target
entropy = arrived - stored        # dissipated inside
loss + entropy + stored = amount
```

`FORM_CONVERSION_EFFICIENCY` sets the efficiency of channels (`force = 0.55`,
`info = 0.75`), `ENERGY_STORAGE_SHARE = 0.35` — the share of accepted work
that becomes `E`; the rest is accounted as entropy. Refusal by the target
(`can_receive() == False`) — total loss, not conversion with channel efficiency.
`conversion_report()` returns an additive report, so losses do not
disappear from accounting and do not turn into hidden income. The arena resolver
writes the same report into the work result (`amount/arrived/stored/loss/
entropy/efficiency`), without changing the previous calibration: the numeric values of
`stored` remain the same.

`F` is restored by rest (`REST_FORCE`) and the structural response of
successful work (`FORCE_FEEDBACK_SHARE`); `E` — by rest (`REST_REGEN`) and
accepted work with saturation at `max_energy`. `Automaton.add_energy()`/
`add_force()` are the only saturation points, `force_ratio`/`energy_ratio`
give normalized projections for the UI and policies.

`Work = {amount, form, payload, duration}` remains the minimal contract:
`form` is a channel, not a type of energy; `payload` is a typed useful
load (`core41/payload.py`); `duration` is the duration of work.
Handlers are deterministic; stochasticity lives in the resolver via `world.rng`.
`Automaton.set_handler(form, handler)` allows replacing a handler during
the automaton's lifetime, `None` returns the channel to `default_receive`.
Aggregation of the parent's `F/E/S` and distribution of work between parts are closed
by the composite automata slice (§2.7).

**Typed payload.** `payload` is stored as an immutable tuple of pairs
`(key, value)` — this way `Work` remains frozen/hashable, and the snapshot does not
get hidden nested structures. The kind is set by the key `kind`; the registry of
kinds is read from `configs/content/payload_kinds.json` and available as
`PAYLOAD_KINDS`:

| `kind` | Required fields | Meaning |
|---|---|---|
| `item` | `item_id` | an item, its quantity and quality |
| `evidence` | `claim` | evidence: strength, subject, source |
| `order` | `action` | order: target, deadline, priority |
| `info` | `topic` | information: confidence, source |
| `force` | — | intention of coercion and its severity |

`make_payload(kind, **fields)` adds default values, converts
numeric fields to `float` and rejects an unknown kind or a typo in a field
name; `normalize_payload()` accepts a dictionary or pairs and returns the
canonical tuple. A payload without `kind` remains opaque to its own
handler — this is backward compatibility. `apply_payload()`
deterministically applies the load to `Automaton.state`: items
are added to `items`, evidence/orders — to length-limited
lists, information — to `knowledge`. The load does not change `E/F/H` and does not create
a second budget: its delivery has already been paid by `amount`, and the data itself is
the recipient's state. A schema error does not cancel accepted work, but goes
into the report as `payload_error`.

### 2.7. Composite automata: aggregation and distribution

An organization, a faction, a complex object is not one node, but an automaton of
automata. `core41/composite.py` defines the rules of aggregation and
distribution.

**Capacity and quality are different quantities.** Only resources can be added:

```text
total_force  = Σ F_i          total_energy = Σ E_i
force_ratio  = total_force / total_max_force
energy_ratio = total_energy / total_max_energy
```

Health and integrity are quality, each automaton has its own ceiling
`max_health`, so a sum would be meaningless. The aggregate is an average of
normalized shares weighted by structural mass `max_force`:

```text
health_ratio = Σ (H_i / max_health_i · max_force_i) / Σ max_force_i
```

A large but wounded organ influences more than a small one. A composite automaton
is dead only when not a single living part remains
(`H_i > 0`); the worst `sickness`/`wound` over the tree are propagated as `max`,
not as an average. Skill, work capacity, attack effectiveness and
resistance are computed over the leaves (shells only route) with the
same weight.

**Distribution of work does not create work out of thin air.** `Work.amount`
is divided among the leaves, the sum of shares equals the original volume, and the report
is additive per child: `loss + entropy + stored = amount`.
Strategies — `proportional` (by `max_force`, by default), `even`,
`weakest`, `strongest` and `round_robin`; the strategy is stored in
`state["distribution_strategy"]` and checked by `set_distribution_strategy()`.
`receive()` resolves work in the order: explicit shell handler → children →
the shell's own `default_receive`. An empty composite automaton behaves
like an ordinary `Automaton`, and refusal by all children is counted as pure loss,
not as conversion with channel efficiency.

**Nesting.** Parts can be nested arbitrarily, but the tree is acyclic and
limited by `MAX_COMPOSITE_DEPTH = 8` edges from the root. `add_child()`
rejects an empty id, duplicates in the whole tree, self-nesting and cycles;
re-adding the same child to another parent first detaches
it from the old one. `path_depth()`/`height()` give the node depth and subtree
height, `part()` searches a node by id, `iter_tree()`/`leaves()` traverse the tree
deterministically.

**Damage to a composite automaton** without `target_id` is distributed among the
living leaves in proportion to current `F`; with `target_id` it goes to a specific
part. This is important for the campaign: an attack on an organization hits its organs, not
an abstract aggregate.

**Persistence.** `composite_state()`/`load_composite_state()`
save the shell and known children (by id), restore mutable
fields and `state`, but do not serialize handlers: they remain runtime functions,
as in `Automaton`. `clone_for_tick()` copies the tree for simultaneous
tick resolution and resets handlers in the copies.

**Campaign projection.** `campaign.fractal.organ_composite()` builds a
`CompositeAutomaton` on top of `OrganRuntime` as a diagnostic representation:
the organ's `F` — `integrity · weight`, `E` — `readiness_scale(organ)`, `H` —
the same `integrity`. The source of truth remains `OrganRuntime`; the adapter
is needed for aggregates and work distribution, not to replace the campaign
model. Organs are set not by a `parent_id` tree but by a `links` network:
`organ_links()` returns bidirectional neighbors, `organ_degrees()` — degrees,
`network_density()` — density, `validate_organ_network()` — data
errors. All nodes of the network hang flat under the root, so `path_depth()` in the
campaign projection equals `1` and does not mean a level of subordination; links
remain in `OrganRuntime.links` and in the snapshot. Public entry —
`AutomataCampaign.composite(side=None)`; by default the player's side is taken.

**Derived assets.** A faction has no independent wallet
`legitimacy/cohesion/supply/...`: `campaign/faction_state.py` computes them as a
weighted projection of BDI characters, the integrity of the organ network and
short-lived interaction context. Formulas and drivers are in
`configs/campaigns/base/automata_defaults.json` → `faction_state`.
Writing through `FactionRuntime.assets` is decomposed back into BDI, organs
or context, rather than creating a second source of truth.

### 2.8. Projections of old scales and snapshot version

Old campaign names do not disappear and do not become a second model: each
of them is a projection, state, right or obligation of the core. The mapping
is fixed in `campaign/projections.py` (`PROJECTIONS`,
`describe_projection()`):

| Old name | Core | Kind | Meaning |
|---|---|---|---|
| `standing` | `F` | alias | the hero's position = force of the position |
| `power` | `F` | projection | `F` + authority + relations |
| `wealth` | `E` | projection | monetary form of energy |
| `actions_left` | `E` | projection | `floor(E / energy_per_action)` |
| `health` | `H` | state/BDI | death at `F <= 0`, health is a condition |
| `legitimacy`/`cohesion` | `S` | state | influence on input/handler |
| `reach`/`capacity` | `O`/`H` | constraint | not independent metrics |
| `influence`/`favor` | — | state/right | political resource, not `E` |
| `evidence` | — | obligation | requires separate mechanics |

`player_core_state()`/`player_projection_view()` (`WorldEngine.projection_view()`)
return simultaneously raw `F/E/H` (with shares and fatigue
`1 - E/E_max`) and legacy names, so the UI and policies read one snapshot.
Writing `standing` still changes `F`; `actions_left` is only a projection of
`E`, not a second counter.

The UI shows both levels: in the header — `F`/`E` as percentages, `H`, disease and
wound, below — the old chips `standing/influence/favor/evidence` and the number of
actions. This answers the question "raw or projections": raw values
explain cost and losses, projections preserve content compatibility.

The campaign snapshot is versioned: `SCHEMA_VERSION = 3` (v1 — relations,
wounds, intent queue, node strategies; v2 — avatar, `entity_ref`/
obligations, local scene; v3 — outcome smoothing window
`score_recent`), `stamp_snapshot()` adds
`schema_version`, `snapshot_version()` reads it (absence of the field — v0),
and `ensure_supported_snapshot()` rejects a snapshot from the future so as not to
lose unfamiliar fields. `migrate_snapshot()` marks an old snapshot with the
current version in memory. The version is present in `WorldEngine.to_dict()` and
`AutomataCampaign.save_snapshot()`; old saves without the field load as
v0, and missing fields are filled with default values.

### 2.9. Managing BDI: the boundary of autonomy

The player and a BDI automaton are not two different worlds. The player controls a character but
does not rewrite their personality; autonomy remains explicit and time-limited.
`campaign/control.py` introduces `DirectiveBook` — directives with a scope,
target, source and term:

| Scope | What it overrides | Behavior |
|---|---|---|
| `autonomy` | independent contacts | `{"enabled": false}` suspends autonomy |
| `intentions` | the next contact branch | `reconcile`/`rapprochement`/`probe`; an empty string removes it |
| `beliefs` | explicit beliefs for UI/debugging | does not rewrite the policy's trained weights |
| `desires` | explicit desire weights for UI/debugging | does not rewrite the policy's trained weights |
| `work_queue` | work queue | remains in `IntentQueue`; the directive only marks the mode |

A directive lives until `expires_day` (or `days` from the current day), after which
`prune()` removes it, and the character returns to their own policy. This is exactly the
boundary of autonomy: the player can order **now**, but cannot "get stuck" in
someone else's BDI forever. `WorldEngine.set_directive()`/`clear_directive()`/
`directive_view()`/`character_control()` provide the campaign API, and
`_schedule_autonomy()` and `_autonomy_intent()` read directives:
`autonomy` disables contact scheduling, `intentions` replaces the branch,
but does not cancel the success roll and does not cancel `cancel_when`.

Adopted answers to §7.3:

- **Consciousness.** BDI is a property of a control loop with beliefs,
  desires and intentions, not a special "magic" of an organism. An organization —
  a composite BDI automaton; an animal receives BDI if it has goals and
  observations; objects and nature — non-BDI until content explicitly gives them
  a loop. Collective consciousness is the BDI of the shell plus the BDI of the parts, not
  an averaging of everything indiscriminately.
- **Goal.** Explicit utility (linear weights over features) plus named
  drives/needs (`desires`). Emergence is admissible as a consequence of
  interaction, but does not replace an explicit evaluation function.
- **Risk, horizon, memory.** Discount, learning rate, epsilon,
  observations and the intent queue — the adopted first slice; bounded
  rationality is expressed by the action budget, not by omniscience.
- **Thinking rate.** BDI thinks by events/schedule (`autonomy_period`,
  slots, intent queue), not every frame; non-BDI processes inputs
  event-wise. The player can speed up/slow down this with a directive, but is not obliged
  to manage every decision.

Hard value constraints and the formation/collapse of coalitions are closed in
§2.14; the mathematical form of obligation — in §2.10.

### 2.10. Relation axes in work and obligations

**Axes influence the reception of work.** Before this slice, only `affinity`
influenced the outcome (through node `_ai_score()` and the choice of an autonomous contact).
`campaign/relations.py` sets explicit axis weights:

| Form | `affinity` | `trust` | `fear` | `respect` |
|---|---|---|---|---|
| `force` | `+0.02` | `-0.02` | `+0.10` | `+0.08` |
| `info` | `+0.06` | `+0.14` | `-0.04` | `+0.04` |

The shift equals `Σ weight · axis` and is limited by
`RELATION_EFFECT_LIMIT = 0.20`. The direction is `R_target→actor`, that is,
the attitude of the **target toward the acting automaton**, not the reverse: coercion
raises the target's fear, not their trust in themselves. For a character, their
legacy fields `affinity/trust/fear/respect` are taken (they store the character's feelings toward
the player), for a node — `relation_axes(target, actor)`. The contribution is added to
the author's chance before mixing with the core `success_probability`, so
relations shift the outcome but do not replace `F/E`, skill and resistance.
The single integration point is `WorldEngine._action_chance()`;
`relation_effect_view()` returns an explanation of the contribution for the UI and logs.

**Obligation.** `campaign/obligations.py` introduces a separate record of
a relation, not a second budget:

```text
obligation = {creditor, debtor, kind, amount,
              created_day, due_day, fulfilled_day, breached_day,
              status, note}
kind   ∈ {debt, favor, duty, evidence}
status ∈ {open, fulfilled, cancelled}
```

`creditor` — the one who is owed; `debtor` — the one who owes. `amount > 0`
sets the strength of the obligation and is not written off from `E`: fulfillment is a social
act. Overdue does not erase the debt: `overdue(day)` — an open obligation with
`due_day < day`, `due(day)` — one that has come due. `ObligationLedger` is deterministic
(`oblN`) and supports `add/get/open/due/overdue/for_party/fulfill/cancel/
summary/to_list/load/copy`.

`WorldEngine.add_obligation()`/`fulfill_obligation()`/`cancel_obligation()`/
`obligation_view()` — the campaign API. Fulfillment is recorded in the log and
raises the creditor's trust in the debtor: player ↔ character changes the character's
legacy fields and `player_relations`, node ↔ node — `relation_axes(creditor,
debtor)`; character ↔ character remains a log record while the model has no
full character→character scale.

The first day of delay is paid once: `breached_day` records
the date, and `obligations.overdue.relation` reduces the creditor's trust and affinity
toward the debtor through the same paths as fulfillment (only with a minus sign).
`negotiation_penalty` reduces the chance of negotiations with a rival
if there is an overdue debt to them, and a coalition pair loses
`overdue_penalty` for each such obligation. Assets do not change
because of this. The log and `breached_day` are part of the snapshot; old saves without the field
load with an empty log.

**Node asymmetry UI.** `asymmetry_rows(outgoing, incoming)` returns
`(axis, R_player→node, R_node→player)` in a stable order of axes. The structure
card shows both sides: the row `you → target` / `target → you` by
`affinity` and a compact row `axes you/target` for non-zero axes. This
closes No. 38 without a second relations model: the UI reads the same
`relation_axes`.

### 2.11. Predictors, coefficients and success margin

The campaign has no separate success formula. It uses the same logistic
`core41.success_probability` as the arena, and the campaign shell adds the
author's action chance and relations. The logit is named
(`DEFAULT_SUCCESS_COEFFICIENTS`):

```text
logit = intercept
      + skill      · skill(form) · work_eff · attack_eff
      + authority  · authority
      − resistance · resistance(form)
      + open       · [window open]
      + env        · env_bonus
      + intel      · [form = force] · weak_point
      − amount     · min(1, amount / max_force_defender)
```

| Coefficient | By default | Predictor |
|---|---|---|
| `intercept` | `-0.4` | base threshold |
| `skill` | `2.2` | skill, work capacity and health of the attacker |
| `authority` | `1.3` | authority/position force (`F` projection) |
| `resistance` | `1.8` | form resistance of the defender |
| `open` | `0.9` | open window |
| `env` | `1.0` | environmental pressure |
| `intel` | `0.80` | fresh weak point (only `force`) |
| `amount` | `0.5` | volume of work relative to the target's strength |

`campaign_success_chance()` mixes this with the author's chance:
`clamp(base + relation_shift + weight·(sigmoid(logit) − 0.5), 0.05, 0.95)`.
Relations enter as a separate bounded shift (§2.10), not as another
logit term, so as not to double the influence of `authority`.

**Each action has its own coefficients.** Content can put an object into
`success.coefficients` (preferred) or into `success_coefficients`.
`resolve_success_coefficients()` applies only known numeric
keys, ignores typos and limits values to `[-10, 10]`;
missing keys are taken by default, so old content preserves
calibration. Calibration is done by deterministic replay over seed and
recorded margin, not by "eyeballing".

**Success is binary, margin is diagnostics.** The branch is chosen strictly by
`roll < chance`; the result additionally carries `chance`, `roll` and
`margin = chance − roll` (positive — success). The margin shows
how far the roll was from the threshold, and is used for calibration and
logs, but by default does **not** scale effects: otherwise a
second hidden way to determine success would appear and the previous calibration would drift.
Content that needs gradation sets different branches/effects explicitly.

Third automata do not enter as a separate term: they influence through
`authority`, `relations` and the target's `resistance`. This is deliberate — otherwise the same
influence would be counted twice.

### 2.12. Campaign economy: sources, sinks and poverty

**One energy, explicit price.** `campaign/economy.py` does not introduce a second
budget. The price of work is `E`, and `conversion_quote(amount, form)` gives the
same additive breakdown as the core:

```text
arrived = amount · efficiency(form)
stored  = arrived · ENERGY_STORAGE_SHARE
loss    = amount − arrived          # did not reach the target
entropy = arrived − stored          # dissipated inside
waste   = loss + entropy
loss + entropy + stored = amount
```

`price_for_effect(effect, form) = effect / efficiency(form)`: to
deliver an effect, one must pay more with a bad channel. A bad channel does not
make work cheaper. `conversion_chain()` passes work through
several handlers; each subsequent step receives only the `arrived` of the
previous one, so the chain does not create work out of thin air.

**Sources and sinks.** `balance(sources, sinks)` reduces daily flows to
`source_total/sink_total/net`. This is a named log, not a second budget:
`net` is a diagnostic signal of imbalance, not a sum that can be
spent. `WorldEngine.economy_view()` shows:

- sources — position income (influence/connections), positive daily
  gains and nature's work;
- sinks — maintenance of the hero and structure, negative daily losses;
- `poverty` — a soft status (`strained/exhausted/needs_relief`);
- `work_unit` — the breakdown of one action, `repair` — the price of repair;
- `resources` — projections of `energy/wealth/influence/favor/standing/evidence`.

The sink is applied at the day boundary (`_apply_economy_day()`), not in every
frame. The `economy` block in the world config is empty by default, so old
worlds and saves keep the previous balance. Maintenance:

```text
maintenance = base + per_level·level + per_force·F + per_wound·wound
```

If `E` is insufficient, the deficit turns into wear of `F`/`H`, not into
negative energy. This way the economy presses but does not lock the game.
`repair_quote(wound, health_missing)` sets a separate repair price:
`wound · REPAIR_WOUND_ENERGY + health_missing · REPAIR_HEALTH_ENERGY`.

**Scale of price and effect.** `scaled_cost(base, level, force, resistance,
domain_factor)` computes the price as
`base · (1 + Σ weight·factor)`. `scaled_effect(base, delivered, amount,
resistance)` multiplies the effect by the delivered share and suppresses it by
resistance by no more than `max_suppression = 0.90`. Default weights are
zero: content enables scale explicitly, and the formula remains one for all
actions. `WorldEngine.action_economy_view()` returns the same estimate for
preview/UI.

**Poverty without free actions.** `poverty_status()` is a signal, not a
prohibition. `END_DAY` is always available and restores the daily `E`; besides
it there are three valves, and each transfers the price:

| Valve | What it gives | What it pays with |
|---|---|---|
| rest (`rest_player`) | `H`, a little `F`, reduction of the wound | spends the remaining actions |
| help (`request_help`) | `E` from an ally | the source's treasury + a `favor` obligation + trust threshold |
| credit (`take_credit`) | `E` from the structure | a `debt` with a term and interest |
| repair (`repair_player`) | removes the wound/lack of `H` | an explicit `E` expense |

Help requires `trust >= 0.20`, is limited by the source's reserve and creates
`favor`; credit creates `debt` with `due_day = day + CREDIT_DAYS` (by
default 7) and interest `10%`. Delay does not erase the debt — it is visible in
`ObligationLedger` (§2.10). Therefore no valve makes an action
free: rest costs time, help — relations, credit — the future.

**Money, information and political capital.** Only `E` is universal
energy. `resource_kind()` distinguishes:

- `energy` — the action budget;
- `wealth`/money — stored energy and the right to it;
- `influence/favor/standing` — political rights/states;
- `evidence/information` — signal/evidence.

`exchange_quote()` allows only the explicit market handler
`wealth ↔ energy` and always with a loss: buying `E` goes with efficiency `0.60`,
selling — `0.75`, so a round-trip exchange loses part. Influence, connections and
evidence are **not** converted into `E` directly: they change the price,
success, relations or create an obligation, but do not become a second
reserve of actions. Information is a signal; its processing costs `E`.

**Nature's work.** Nature is a non-BDI automaton with a source (season,
fertility), work (growth/harvest), losses and a sink (damage).
`nature_yield(season, fertility, labor, damage)` computes:

```text
work = base · season · (1 + fertility_weight·fertility)
     + base · labor_weight·labor
     − base·damage
```

then the usual conversion with `NATURE_EFFICIENCY = 0.65` follows; part of
`arrived` returns to the node's treasury (`wealth`). `nature_view()` and
`_apply_economy_day()` apply this to the node from the
`economy.nature` block; when the block is disabled, nature does not change the economy.
Nature can be both a source and a sink: the harvest replenishes the treasury, damage
(drought, logging, pollution) reduces work. This is the same 4-2-1 scheme
as for a character and an organization, not a separate "magic of nature".

### 2.13. Log, auto-pause and simulation scale

**The log remains simple, markup is derived.** A log entry is still
`{day, kind, text, ...}`; saving and comparing snapshots do not depend
on the UI. `campaign/logbook.py` adds a representation layer:

```text
severity = severity_for(kind)     # debug/info/notice/critical
entry'   = entry + {severity, critical, rank}
```

`log_view(min_severity, kinds, since_day, limit)` filters copies without changing
the source list; `digest()` reduces thousands of records into counters by day and
kind plus `last_critical`; `summary_text()` gives a short Russian string
for the HUD. Therefore the full log can be kept for history, while showing
only what is important.

**Auto-pause is composed of state and events.** `campaign.clock`
still checks death, critical `H`/`sickness`, a completed
storyline and absence of a position. Additionally `WorldEngine.critical_pause_reason()`
looks at the critical event of the **current day** via `logbook.pause_reason()`:
an old death or collapse does not hold a pause forever. Base reasons:

| Event kind | Pause reason |
|---|---|
| `death` / `player_death` | `dead` |
| `collapse` | `collapsed` |
| `dismissal` | `unattached` |
| `ending` | `finished` |
| `health_critical` | `health` |
| `sickness_critical` | `sickness` |

The `logging.pause` block adds kinds and reasons without editing code; the block
`logging.severity` overrides importance, `logging.critical` promotes a
kind to critical. Debt, contact and the economy are by default
`notice`/`info`: this is important to the player, but not a reason to stop the background.

**Log compaction.** `compact()` keeps all critical records (up to
`critical_keep`), then recent history (`recent_days`), then the newest
records up to `max_entries`; the order remains chronological. The source
log is not mutated, and `WorldEngine._trim_log()` applies the result at the
day boundary only when `logging.compact = true`. The number of compacted records
is stored in `log_trimmed` and survives the snapshot. This protects an infinite
simulation from linear save growth without losing the trace of catastrophes.

**Campaign LOD.** `campaign/lod.py` defines three levels of detail along the
`parent`/`children` hierarchy (and explicit `links`), not along current
relations: otherwise every contact would change the schedule and break
determinism.

```text
LOD0 — the hero, their subordinates and direct neighbors: move every day;
LOD1 — near periphery: once every intervals[1] days;
LOD2 — far periphery: once every intervals[2] days.
```

The offset within the interval is a deterministic hash of the id, so the periphery
does not move in one batch, and a re-run of the world reproduces the same
order. A node skipped by LOD is **not** marked as having moved: it does not lose its
next scheduled day. LOD2 is aggregation, not disappearance: daily drift of scales, the economy and recovery continue
to act for all nodes; only the full choice of an autonomous action is performed less often.
By default LOD is off (`lod.enabled = false`
or absence of the block), so old worlds and saves behave as before.

**Tick cost.** `WorldEngine.tick_stats` counts `ticks`, `intents`,
`nodes_considered`, `nodes_skipped`, `nodes_acted` and `last_cost`
(wall-clock). `scale_view()` combines LOD, tick and log into one slice for
debugging. Wall-clock is not part of the snapshot: it does not affect determinism.
Cost is reduced in three ways: LOD skipping of inactive periphery,
caching of the LOD profile per day/hero node and the fact that `node_action_day` does not
allow re-querying a node on the same day. Batching "for the future" is not
needed: the campaign is already event-driven at the day and slot boundary.

**Snapshot of an infinite simulation.** `to_dict()`/`load_snapshot()` store
`log`, `log_trimmed` and `SCHEMA_VERSION`; the LOD profile and `tick_stats` are
derived and rebuilt from scratch after loading. Therefore acceleration of the
background does not desynchronize the world: it changes only the number of calls to
`end_day()`/`tick()`, not the rules and not the saved state.

### 2.14. Values and coalitions

**Betrayal is allowed by default.** An action does not become
impossible because the hero has honor: it has a price in relations,
reputation and obligations, and hard constraints are enabled only where
content explicitly declares them. This is the same principle as with relations:
first the price is modeled, then incompatibility.

**Form of the constraint.** `campaign/values.py` reads the `values` block on an
action:

```json
"values": {
  "forbid": ["honor"],
  "require_any": ["order", "faith"],
  "threshold": 0.7,
  "betrayal": true,
  "reason": "honor does not allow betraying an ally"
}
```

- `forbid` — values whose presence makes the action impossible;
- `require_any` — at least one of the values is mandatory;
- `threshold` — value strength from which the prohibition applies;
- `betrayal` — a sign of betrayal; the world can set for it
  a default constraint (`values.defaults.betrayal`);
- `reason` — a Russian explanation for the UI instead of the standard one.

The profile stores `value_ids` (identifiers from `identity.json`) and legacy labels
`values`; old snapshots without `value_ids` are matched by labels. The main
value has strength `1.0`, a supporting one — `0.7`; the default threshold is
`0.7`. A node can also declare `values` as a map `id → strength`, so an
autonomous BDI node with honor does not choose betrayal even if it is
profitable. The check sits in `validate()` and in the AI's action choice; it does not
change the success of the roll — the action is either allowed or unavailable.

**A coalition is a link, not a new automaton.** `campaign/coalitions.py`
computes the strength of a pair:

```text
pair(a, b) = (avg_axes(R_a→b) + avg_axes(R_b→a)) / 2
             + obligation_bonus · min(obligations(a,b), 3)
             − overdue_penalty · min(overdue(a,b), 3)
```

`affinity` and `trust` are taken into account (the set of axes is set by config), and
obligations give a bounded bonus but do not replace relations.
An overdue debt gives no bonus and subtracts `overdue_penalty` until it is
closed. A coalition
forms when a pair stays at or above `form_threshold` for
`form_days` days. The link expands to `max_members` if a new member is
connected to each current one at or above the threshold. Collapse is mirrored: the average strength
of the link is below `decay_threshold` for `decay_days` days or a member
has left. Pairs are iterated by id, so a re-run of the world gives the same
composition and the same ids.

**Cooperation and coordination.** Inside an active coalition
`_ai_score()` adds a small `cooperation_bonus · strength` to
actions aimed at an ally. This does not cancel the node's interests and
strategy, but shifts the choice within them. Coalitions are not a second
budget: they give no free work, do not write off `E` and do not create
resources out of thin air.

**Opt-in and snapshot.** The `coalitions` block is off by default: old worlds
and saves receive neither coalitions, nor bonuses, nor log records. When
enabled, `coalition_view()` shows active and collapsed links, and
`to_dict()`/`load_snapshot()` save the log, pressure at the boundaries and
the id counter. Formation/collapse events are written to the log as
`kind="coalition"`.

---

## 3. BDI: what the automaton maximizes

### 3.1. BDI and non-BDI

There are not three types of automata. There are two modes:

- **BDI automata** have beliefs, desires and intentions. They choose work
  based on expectations, memory, goals and relations. Characters,
  organizations and entities with individual or collective consciousness have
  BDI. The player is a BDI automaton under human control.
- **Non-BDI automata** work through fixed handlers, thresholds and reflexes.
  A tank, a car, a tool, a river and weather are non-BDI. Items have no
  consciousness but can act autonomously through handlers.

BDI is a property of the handler and state, not a separate ontology. Beliefs
have a source (observation, speech, hearing, reading, inference), confidence
and lifetime. Writing "world → belief" bypassing the perception prism is
forbidden: the channel can distort, filter, delay or block information. The
first prism slice is `campaign/perception.py` (`Signal`, `Perception`,
`WorldView`); visibility rules are in `configs/dialogue/world.json`
(`perception.relations`), and `build_knowledge(..., view=...)` separates what
was perceived, what is believed and what was said.

### 3.2. Goal, risk and horizon

A BDI automaton's goal may be layered:

```text
U_i =
    viability      (health, integrity, energy, force)
  + role           (performing a function/office)
  + interests      (order, meaning, profit, knowledge, care...)
  + relations      (trust, obligations, reputation)
  + values         (values, prohibitions, identity)
  + horizon        (future position)
```

The weight of the layers depends on state: at low energy/health viability
dominates; at risk of collapse — preservation of the organization; at high
force — long-term goals and expansion; at high legitimacy — reforms, at low —
coercion or waiting.

A candidate evaluation:

```text
EU_i(a) = Σ_o P_i(o | a) * U_i(S_i', S_j', R_ij', ...)
          - risk_penalty_i(a)
          - cost_i(a)
```

`P_i(o | a)` is the subjective probability of an outcome; `risk_penalty` —
variance, CVaR or a worst-case penalty; `cost_i` — work/energy/force/time. A
fed and strong automaton avoids risk, a desperate one takes it; an
organization with a cushion can afford an adventure; a character with low
health may choose risky treatment. Horizon: a person may discount the future
more than an organization; an organization may plan for years; values may be
hard constraints.

Memory and learning: update `P_i` after successes/failures, relations and
reputation, remember who helped/betrayed, account for asymmetry ("I trust
him" ≠ "he trusts me"), bounded rationality — softmax, choosing the first
acceptable option, limited attention, not ideal `argmax`.

### 3.3. Betrayal and allies

Asymmetric relations mean an alliance is a structure of mutual expectations.
Betrayal is allowed but has a price: loss of future work/help, reputation,
retaliation/revenge, loss of access to an ally's input/handler, internal
conflict with values, risk of collapse of one's own organization. Example: a
minister may sacrifice an ally to save the government. This is not a "moral
bug" but a strategy with a price; if the price is not modeled, a BDI agent will
betray endlessly as soon as it becomes profitable.

---

## 4. The economy of work: summary

Energy is one and universal; there is no typed energy. `E_i` is a
non-negative scalar: work spends `E`, inputs replenish or convert it through a
handler, and losses go to entropy/waste. `F_i` is not energy: it limits the
maximum work per interval and protects from incoming work. `W_ij` is a work
flow `{amount, form, payload, duration}`; `amount` is measured in energy
units, `form` is a channel, not a type of energy.

The effect of work is not a property of the work itself: it is determined by
the recipient — input, handler, state, force/energy and participation of third
automata. `E_j += ...` describes only the energy balance; healing, damage,
persuasion, enrichment or infection is determined by `H_j`. Losses do not
disappear: they are aggregated as entropy, waste, wear or a side effect. Money
is a form of accounting/storage of universal energy or a right to it;
information is a signal whose processing costs energy; influence, legitimacy
and trust are states/relations, not energy.

Sources: nature, organisms, economy, organizations, information. Sinks: force
wear, energy expenditure, waste/heat/pollution, loss of legitimacy/trust,
aging/disease. Maintenance — `maintenance_i = f(F_i, S_i, level_i)`. If `E_i`
is below costs, the automaton degrades: force falls, state worsens, work
becomes more expensive. This creates economic pressure but does not turn
everyone into poor people.

Current price, maintenance, scale and poverty-valve formulas — in §2.12.
Current success formulas — in §2.11.

---

## 5. Projections of old scales: summary

The core stores `F`, `E`, `S`, relations and automata. Old scales are
projections/aliases for the UI and content:

- `wealth` — the monetary form of `E`;
- `power` — a projection of `F`, authority and relations;
- `legitimacy`/`cohesion` — states `S`;
- `reach`/`capacity` — limits `O`/`H`, not independent metrics;
- `standing` — a state/reputation, not a victory condition;
- `influence`/`favor`/`evidence` — states, rights or obligations;
- `health` — a state/need;
- `items` — non-BDI automata, can act autonomously;
- `characters` — BDI automata, act on their own.

During migration projections may temporarily remain for old actions, but two
independent models must not remain: old scales must be computed from the core.
The current registry and snapshot version are in §2.8.

---

## 6. Principles that follow from 4-2-1

1. **Context matters more than influence.** The effect of work is determined by the input,
   handler, recipient's state and third automata, not by the work
   itself.
2. **There are no direct changes of statistics without work.** Any change of state
   must have an input/work/handler.
3. **There are no free actions.** Work costs energy/force/time.
4. **One universal energy.** Conversions go through handlers, with
   losses and entropy; the same energy does not give the same effect.
5. **Force and energy are different things.** One cannot heal force with energy and vice versa
   without a handler.
6. **BDI and non-BDI.** Not all automata think; characters and organizations — BDI,
   a tank, a car and a river — not.
7. **Nature is not decoration.** It has its own handlers, states and
   work; it can be a source and a sink.
8. **Objects and characters are automata.** They are not "bonuses" to a line but participants
   in work.
9. **There is no victory.** There are goals of the player/scenario and defeat conditions.
10. **Asymmetry of relations.** The same act changes the sender and the recipient
    differently.
11. **Composition.** An organization is not one node but an automaton of automata;
    aggregation must be explained.
12. **Time is continuous.** Actions have duration; acceleration does not cancel
    causality and cost.
13. **Observability.** The player must see why work succeeded/failed,
    not only "success/failure".

---

## 7. Open items

The registry of closed decisions is no longer kept here: closed items and
their history are in
[`../history/WORLD_CORE_MODEL_DECISIONS_2026-12-06.md`](../history/WORLD_CORE_MODEL_DECISIONS_2026-12-06.md).
Below is only what is genuinely open.

### 7.0. What is really open (as of 2026-12-06)

1. **Economy of collapse and legitimacy.** Grace collapse
   (`COLLAPSE_GRACE_DAYS`), drift and legitimacy recovery are implemented;
   the exact economy of collapse and legitimacy as an independent criterion,
   not an amplifier of the `deep_risk` signal, remain open.
2. **Policy career and coalition collapse.** The manual labor market, the
   candidate queue and negotiations with a rival are implemented; an automatic
   policy career without a player turn and the full economy of coalition
   collapse remain open.
3. **Pace and finales.** The infinite horizon, storyline `win/lose/neutral`
   and skill growth are implemented; pace calibration, the full set of
   storyline finales and the economy of collapse/legitimacy remain open.
4. **Node strategies (§2.3.6).** Long-term strategies are read from JSON
   (`campaign/node_strategy.py`, A10) and affect `_ai_score()`; automatic
   generation of goals and plans without authored JSON remains open.
5. **Link between campaign strategies and the arena plan (§2.3.5).** Open.
6. **Full migration of organizational scales (§2.8).** The character is
   already on `E/F/H`, but `power/cohesion/...` remain legacy world
   projections.
7. **Influence of relation axes on input/handler/output (§2.10, partially).**
   `affinity` affects autonomy and `_ai_score()`, `relation_effect()` limits
   work intake; the full influence of `trust/fear/respect` on the handler and
   output remains open.
8. **Production planner (`AGENTS.md` §5).** The intent queue, slots and
   `tick()` are implemented (A5); the end-to-end player loop on top of these
   primitives remains open.
9. **Strategic environment policy (`AGENTS.md` §5).** The multi-phase plan
   (`force/defense/in_open`) and environment goals work as background; a
   policy that chooses the environment's line rather than only following the
   config remains open.

---

## 8. Boundaries of the next step

- Do not add 4-2-1 as another layer on top of the current six stats: that
  would create two incompatible models.
- Do not introduce typed energy: the decision is one universal energy with
  losses and contextual conversion.
- Do not divide automata into three types: there are BDI and non-BDI.
- Do not attach "health" and "energy" to `standing` without deciding what
  health/energy are. Health is a separate `S` (§2.3.1), energy is universal
  `E`; old scales remain projections.
- Do not give a BDI automaton "utility" from the current `_ai_score`: that is
  an action rating, not the automaton's goal.
- Do not make items "bonuses": if an item is an automaton, it has inputs,
  outputs, handlers, state, force and energy.
- Do not keep a daily turn and "31 days" as a goal: the target model is an
  infinite RTS with real time.
- Do not leave victory "by inertia": the decision to drop an objective
  victory has already been made.

---

## 9. Summary

4-2-1 defines a compact ontology that unites society, nature, characters,
organizations and items in one computational loop. It requires discipline:
every scale is explained as `F`, `E`, `S`, `I`, `O`, `H` or `W`; every action
is work; every result is a consequence of context. One universal energy,
BDI/non-BDI and real time set the frame in which this discipline can be
verified.
