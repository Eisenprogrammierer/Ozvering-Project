# World model core: 4-2-1

**Status:** design document. The core semantics, one universal energy,
BDI/non-BDI, real time and the display of old scales are agreed. Implementation
started with the vertical slice `core41` and the `agents` layer; the full world
migration is not complete. Health/death and disease are implemented; health and
initial disease are calibrated for the duel slice (§2.3.1–2.3.3). Units, thresholds,
logistics coefficients, conversion rules and handlers are closed in
§2.6/§2.11/§2.12; the current list of open items is §7.0.

**Date:** 2026-10-28

**Related documents:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md),
[`WORLD.md`](WORLD.md), [`../history/WORLD_MODEL_REVIEW.md`](../history/WORLD_MODEL_REVIEW.md).

---

## 0. Why this document

The discussion established that the world core is not a set of private simulators
("society", "economy", "nature", "characters"), but one ontology:

> **4-2-1:** four subsystems, two metrics, one process.

This means that `WorldEngine` in its current form is not the core but a **special case**
for organizations and positions. It should be treated as one of the layers that
must later be derived from the general model, not as the foundation to
which nature and objects are "bolted on".

The document records:

1. the adopted decisions;
2. the working formalization of 4-2-1 and the adopted decisions;
3. an extended treatment of questions 3 and 4 from `../history/WORLD_MODEL_REVIEW.md`;
4. open questions that must be closed before full implementation.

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

## 2. Adopted decisions after the discussion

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

Dismissal, change of position and access to work are closed in §2.3.4 and §7 No. 29.
Open are partial organization collapse and a clearer indication of fragility in the UI;
the economy of collapse — §7.0.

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

Calibration is a reproducible experiment
`experiments/exp_health_calibration.py`: by default 50 matches of 2000
ticks, at least 100 for checking the bands; QTable versus BDI, without a
checkpoint, deterministic seeds. This is calibration of the duel slice, not of
policy balance: RL still wins most matches, and that is a separate task.

Calibration 2026-11-03 (N=200, steps=2000, QTable versus BDI).
After slice A9 (simultaneous tick, cheap reconnaissance, fog) it turned out
that capture displaces death and timeout: energy dominance
accumulated too quickly, and starvation gave a disproportionately large share of
damage. The calibration was re-measured and rebuilt: `HEALTH_DAMAGE_RATIO` reduced from
`0.50` to `0.25`, `HEALTH_STARVE_DECAY` — from `1.25` to `0.20`,
`CAPTURE_STREAK` raised from `20` to `36`. Bands:

- **control arm** (`with_env=False`): death 35–60%, capture 15–35%,
  timeout 10–35%, median 300–900 ticks, starvation 15–35% of damage;
- **active play** (`with_env=True`): death 55–90%, capture 10–35%,
  timeout 0–20%, median 300–900 ticks, starvation 15–35% of damage.

Meaning: health is a real cause of defeat; capture remains a secondary
outcome, not fully displaced by death; there is a way out of the critical state.
In active play the environment reinforces work almost constantly, so the
duel is more decisive: timeout was observed 0–1 times per 200 matches, and the lower
bound of the band was lowered to 0. The upper bound still catches degeneration
of a match into an infinite timeout.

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

Both configurations pass their bands. The diagnostic arm without fog
(`--no-fog`, N=100) gives `53.0 / 24.0 / 23.0` without the environment (within the bands) and
`61.0 / 39.0 / 0.0` with the environment: the active-play capture goes beyond the upper
bound of 35%, because without fog the policy chooses the moment of
dominance more precisely. This is a known sensitivity of the diagnostic arm;
the combat mode uses fog (`fog=on`). The values are reproduced by
the commands from the "Verification" section; `exp_health_calibration.py` prints the
fog mode, `goal`/`collapse` as separate counters and does not mix them with
capture. An exact breakdown of the tick and features is in
[`ALGORITHMS.md`](ALGORITHMS.md), §8.5.

Changes relative to the previous calibration (2026-11-02):

- `HEALTH_DAMAGE_RATIO`: `0.50 → 0.25` — direct overflow into health
  no longer kills in a few hits, so death and timeout again
  share outcomes with capture;
- `HEALTH_STARVE_DECAY`: `1.25 → 0.20` — starvation remains noticeable, but its
  share of damage returns to the 15–35% band instead of dominating combat;
- `CAPTURE_STREAK`: `20 → 36` — the cheap reconnaissance of A9 allowed energy dominance
  to accumulate too quickly; a long streak makes
  capture a secondary outcome;
- `HEALTH_REST_REGEN` left at `0.78`: from `0` to `100` about 128 ticks,
  from the critical `25` to `100` — about 96 ticks;
- `HEALTH_ATTACK_FLOOR` (`0.50`) — an A9 limitation: a living fighter does not completely lose
  the ability to act.

Verification:

```bash
python3 experiments/exp_health_calibration.py --baseline
python3 experiments/exp_health_calibration.py --seeds 100
python3 experiments/exp_health_calibration.py --seeds 100 --with-env
python3 experiments/exp_health_calibration.py --sickness 0.5 --with-env
python3 experiments/exp_health_calibration.py \
    --sickness-rl 0.5 --sickness-ai 0.2
python3 experiments/exp_health_calibration.py --seeds 100 --no-fog
python3 experiments/exp_health_calibration.py \
    --set HEALTH_DAMAGE_RATIO=0.25,HEALTH_STARVE_DECAY=0.20
python3 experiments/exp_health_calibration.py \
    --set SICKNESS_HEALTH_DECAY=1.2,CONTAGION_CHANCE=0.5
```

`CALIBRATABLE` includes not only `HEALTH_*` but also `SICKNESS_*` (including
`SICKNESS_WORK_PENALTY`/`SICKNESS_WORK_FLOOR`), `TREAT_ENERGY_FRACTION`,
`CONTAGION_*` and `CAPTURE_STREAK`: they can be changed via `--set` for the duration of a
batch of matches. With slices A1/A2, `WOUND_*` (acute duel wounds:
generation/healing in `core41.model`, hit severity `WOUND_HIT_SEVERITY`
in `core41.arena`) and `ENV_BONUS` (increase of work success when the environment's vulnerability
window is open — an own interest of `ArenaEnvironment`) were added. Slice A9
added new combat constants to `CALIBRATABLE`: `HEALTH_ATTACK_FLOOR`,
`INTEL_ATTACK_BONUS`, `INTEL_DAMAGE_BONUS`, `FORCE_WORK_RATIO`,
`INFO_COST_FACTOR`, `CHARGE_DAMAGE_BONUS` and `INFO_PRESSURE_PER_WORK`.
Overrides are looked up in `core41.model`, `core41.arena` and
`core41.environment`, so the constants of capture, wounds, reconnaissance and the environment
are calibrated in the same way as health.

Slice A1/A2 (2026-10-31, N=30, steps=2000) recorded earlier behavior:
with the active environment and wounds the bands were passed (47/27/27%, median 660).
The semantics of 2026-11-01 (`goal` — a background event) and slice A9 of 2026-11-02
(simultaneous tick, fog, reconnaissance) made these numbers inapplicable.
The current calibration is in the table above (N=200). For checks after the slices
use `--seeds 200`, `--with-env` and `--no-fog` for the arm with exact
knowledge.
Initial disease is set symmetrically (`--sickness`) or separately for the
sides (`--sickness-rl`/`--sickness-ai`); combining the shortcut with the separate
flags is not allowed.

Calibration must be repeated after a change of policies, checkpoint, rewards, damage
formulas, environment schedule/seasonality or observation features: the bands above
apply only to the current duel slice.

#### 2.3.3. Disease and treatment

Disease is a separate state `sickness ∈ [0, 1]`, not another kind of energy
and not a constant multiplier. It changes over time and affects health, damage
and rest (constants — `core41/model.py`):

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
| `CONTAGION_CHANCE` | `0.35` | infection chance at `sickness = 1` per successful contact |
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

`illness` enters the dynamics of the disease (progress, rest, treatment), but does not
multiply damage from already accumulated `sickness` again: otherwise a character with
`illness = 2` would receive both a more severe process and doubled damage for the same
severity, that is, a quadratic penalty. Damage from the disease depends on the current
`sickness` and age fragility `aging`; `illness` remains a static
sensitivity of the process and a general multiplier of damage overflow
(`aging · illness · (1 + SICKNESS_DAMAGE_BONUS · sickness)`), where it is
applied once.

Acute disease also reduces work success: `work_effectiveness()` is a separate
multiplier in the `success_probability` logit. It does not rewrite the stored
`skill`, does not make `E` more expensive and does not depend directly on
`health_factors.illness`: `illness` acts on work only through a higher `sickness`.
Therefore at `sickness = 0` the previous calibration is preserved, and a sick
character achieves success less often but can still choose `REST`/`TREAT`.

`REST` reduces `sickness` by `SICKNESS_REST_RECOVERY · care / max(0.25,
illness)`. Treatment is also available as an API: `Automaton.treat(amount)` /
`ArenaAgent.treat(amount)` removes `amount · care / max(0.25, illness)`;
`infect(severity)` sets the disease and does not lower an existing one. At
`sickness = 0` the formulas do not change the previous health calibration.

The source of disease in the first slice is an explicit initial state `--sickness`,
`infect()` or an object/scenario through the API. Transmission is contact-based and
asymmetric: after a **successful** `WORK form="force"` the source can
infect the recipient (`CONTAGION_CHANCE · sickness`), transmitting
`CONTAGION_SEVERITY · sickness`. `info` work, a dead recipient and an already
maximal disease give no transmission; `infect()` does not lower an existing
disease. The environmental disease reservoir and acute wounds are closed by the first slice
§2.3.5, campaign transmission — by contact in a single node (§2.3.4); persistent
wounds and the full environment economy — the next layer.

Treatment is the sixth action `TREAT` in `CORE_ACTIONS` (`REST` + `TREAT` + four
works `force`/`info`). `TREAT` costs `TREAT_ENERGY_FRACTION = 0.10` of
`max_energy`, removes `SICKNESS_TREAT_RATE = 0.08` of disease and at
`sickness = 0` is useless. The policy sees `self_sickness`/`opponent_sickness`
in `Observation`; BDI adds disease features and `is_treat`, QTable includes
disease in the state key. `ArenaAgent.actions()` and
`DuelWorld.legal_actions()` offer `TREAT` only at `sickness > 0`,
so a healthy duel keeps the previous set of five actions. Initial
disease is set via `--sickness 0..1` in training, with the arguments
`ArenaMatch(sickness_rl=..., sickness_ai=...)` or
`BattlefieldModel(sickness=...)`.

Persistence is separated explicitly:

- match state — `F`, `E`, time, pressure, capture counters and history;
- character state — health `H` and disease `sickness`; it is carried over
  via `ArenaAgent.condition_state()`/`load_condition(state)`;
- `reset_state()` — a hard reset of the match: it returns `H = 100` and
  `sickness = 0`; to carry disease between matches use
  `condition_state()`/`load_condition()`, not `reset_state()`;
- there are no client-side arena saves anymore; in training, policies
  are restored from a checkpoint or created anew, as before.

Calibration with disease (N=100, steps=2000, `--with-env`, the same policies):

| `--sickness` | death | capture | timeout | median | starvation damage |
|---|---|---|---|---|---|
| `0.00` | 66% | 33% | 1% | 333 | 16.3% |
| `0.25` | 75% | 25% | 0% | 354 | 15.9% |
| `0.50` | 71% | 29% | 0% | 362 | 15.9% |
| `0.75` | 66% | 34% | 0% | 358 | 19.4% |

The table was re-measured after the recalibration of 2026-11-03
(`HEALTH_DAMAGE_RATIO=0.25`, `HEALTH_STARVE_DECAY=0.20`,
`CAPTURE_STREAK=36`). All rows — N=100, steps=2000, `--with-env`, fog
on, the same policies.

All bands of §2.3.2 remain within tolerance: death and capture inside the active
bounds, timeout in active play practically absent (0–1% at N=100 and
N=200), starvation damage — 15.9–19.4%. Disease does not give a monotonic shift:
at `0.25` death is maximal, then decreases with growing initial disease,
capture grows, and starvation damage fluctuates around 16–19%. The penalty to work
success reduces the sick character's aggression, so rest and treatment remain
a working way out. At N=50 individual runs give borderline values,
so use at least 100 matches to check the bands.

This is the first working slice, not final physiology. The environmental reservoir of
disease and acute wounds are closed by the first slice §2.3.5, campaign transmission —
by contact in a single node §2.3.4; persistent wounds are closed by slice §2.3.4
(`wound` as a separate state with `TREAT_WOUND` treatment); intraday
campaign actions are closed by A5 (2026-11-03), recalibration on
campaign policies remains open.

#### 2.3.4. Disease and death in the campaign

The campaign `WorldEngine` received the first slice of the same physiology, but with a
daily step (`campaign/world_day.py` for mechanics,
`campaign/world_support.py` for constants; public entry —
`campaign.world.WorldEngine`):

| Parameter | Value | Meaning |
|---|---|---|
| `CAMPAIGN_HEALTH_REGEN` | 1.0/day | recovery of a healthy character |
| `CAMPAIGN_SICKNESS_PROGRESS` | 0.01/day | disease progression |
| `CAMPAIGN_SICKNESS_HEALTH_DECAY` | 6.0/day | damage at `sickness = 1` |
| `COLLAPSE_POWER` | 0.05 | organization force threshold |
| `COLLAPSE_COHESION` | 0.05 | organization cohesion threshold |
| `COLLAPSE_GRACE_DAYS` | 2 | how many days in a row below the threshold before collapse |
| `COLLAPSE_LEGITIMACY` | 0.02 | deep fragility signal (does not end the game yet) |
| `DISMISSAL_STANDING` | 0.05 | reputation at which a role change occurs |
| `DISMISSAL_LEGITIMACY` | 0.08 | structure legitimacy at which a role change occurs |
| `ROLE_CHANGE_COOLDOWN_DAYS` | 5 | period after a role change during which a repeat is impossible |
| `LEGITIMACY_RECOVERY` | 0.02/day | legitimacy recovery over calm days (not below the collapse threshold) |
| `DECAY_STRAIN_COHESION` | 0.010/day | cohesion erosion when legitimacy is below `DISMISSAL_LEGITIMACY` |
| `DECAY_STRAIN_POWER` | 0.005/day | force erosion when legitimacy is below `DISMISSAL_LEGITIMACY` |
| `DECAY_CRISIS_COHESION` | 0.020/day | cohesion erosion when legitimacy is below `COLLAPSE_LEGITIMACY` |
| `DECAY_CRISIS_POWER` | 0.010/day | force erosion when legitimacy is below `COLLAPSE_LEGITIMACY` |
| `DECAY_BROKE_WEALTH` | 0.10 | treasury threshold below which cohesion erosion intensifies |
| `DECAY_BROKE_COHESION` | 0.010/day | additional erosion with an empty treasury |
| `DECAY_RECOVERY_LEGITIMACY` | 0.45 | legitimacy at which scale recovery begins |
| `DECAY_RECOVERY_COHESION` | 0.005/day | cohesion recovery of a healthy structure |
| `DECAY_RECOVERY_POWER` | 0.005/day | force recovery of a healthy structure |
| `CAMPAIGN_ENERGY_MAX` | 100.0 | capacity of the daily action budget (`campaign/actor.py`) |
| `CAMPAIGN_INFLUENCE_INCOME` | 0.04/day | base influence income |
| `CAMPAIGN_INFLUENCE_PER_AUTHORITY` | 0.21 | influence addition per position authority |
| `CAMPAIGN_FAVOR_INCOME` | 0.03/day | base connections income |
| `CAMPAIGN_FAVOR_PER_STANDING` | 0.20 | connections addition per reputation |
| `CAMPAIGN_SKILL_GAIN` | 0.03 | domain skill gain for a successful action |
| `CAMPAIGN_SKILL_FAILURE_GAIN` | 0.01 | gain for failure (practice also teaches) |
| `CAMPAIGN_SKILL_CAP` | 0.90 | saturation of skill from practice |
| `CAMPAIGN_WOUND_MAX` | = `WOUND_MAX` (0.5) | ceiling of a persistent wound (arena state) |
| `CAMPAIGN_WOUND_HEALTH_DECAY` | 4.0/day | health damage at `wound = 1` wound share |
| `CAMPAIGN_WOUND_REGEN_PENALTY` | 0.5 | rest multiplier with a wound (`(1-p·wound)^2`) |
| `CAMPAIGN_WOUND_TREAT_AMOUNT` | 0.25 | standard dose of wound treatment (action/UI) |
| `CAMPAIGN_WOUND_DODGE_SKILL` | `command` | skill that reduces wound risk on failure |

The campaign character (`CampaignActor`, `campaign/actor.py`) now lives on the same
4-2-1 core as the arena:

- `E` — the character's single energy; in the daily slice this is the action budget:
  one action costs `CAMPAIGN_ENERGY_MAX / actions_per_day`;
- `F` — `standing` in `[0, 1]`; writing `player_resources["standing"]` through
  `_PlayerResources` synchronously changes `F`, so reputation and position force are
  one state, not two copies;
- `H`/`sickness` — health and disease as BDI states/conditions; death
  occurs at `F <= 0`, and exhaustion or disease zero out `F` earlier
  than this becomes a separate death threshold (disease penalty through
  `work_effectiveness`);
- `wound` — a persistent wound: the same state `[0, CAMPAIGN_WOUND_MAX]` as
  in the arena, but separate from disease (`injure_player` does not touch `sickness`,
  `treat_wound_player` does not touch the disease). Every day the wound removes
  health (`CAMPAIGN_WOUND_HEALTH_DECAY · wound`) and cuts rest recovery
  (`(1 - CAMPAIGN_WOUND_REGEN_PENALTY · wound)^2`). The source in the
  campaign is the failure of a risky action: only moves with `wound_risk`
  in the world config or from the `WOUND_RISKY_ACTIONS` list (`duel`, `sabotage`,
  `enforce_order`, `martial_law`, `embargo`, `strike`) wound with chance
  `CAMPAIGN_ACTION_WOUND_CHANCE`; severity is reduced by agility
  (`CAMPAIGN_WOUND_DODGE_SKILL = command`), the roll is deterministic from the seed
  (`_roll`). Treatment — the `TREAT_WOUND` adapter in `CampaignEnv`: one action
  of the day removes `CAMPAIGN_TREAT_WOUND_AMOUNT = 0.25` of the wound; `action_cost`
  can set `"wound"` for its own price. In the reward, `campaign_reward`
  penalizes wound growth as health loss (`CAMPAIGN_REWARD_WOUND`),
  and wound treatment is rewarded symmetrically to disease treatment. A wounded character
  is visible to policies: slot 20 of `campaign_features` is `wound` (checkpoint
  version does not change), the observation `CampaignObservation.wound` and
  the metric `"wound"`, the wound is part of `to_dict()`/`load_snapshot()` (old
  saves without the field receive `0.0`);
- `actions_left` — not a second counter, but a projection of
  `floor(E / energy_per_action)`; the setter recomputes `E`. Old UI,
  saves and tests keep working, and the campaign observation returns
  `energy/max_energy/force/max_force` (in the absence of fields the features
  fall back to `actions_left`/`standing`);
- `to_dict()`/`load_snapshot()` save `energy` and `force` together with
  the conditions; old saves without them are restored from `actions_left`.

**Skill growth.** The profile is no longer static: `WorldEngine.execute()`
calls `_grow_player_skills()` after the action is resolved. The domain is taken from
the target (`inspect`/`build_network` are available in all domains, and it is the addressee
that determines what the hero masters), otherwise — from `actor.domains` of the action.
Success gives `CAMPAIGN_SKILL_GAIN`, failure — `CAMPAIGN_SKILL_FAILURE_GAIN`;
the gain is split between the domain's skills and decreases as it approaches
`CAMPAIGN_SKILL_CAP`. `aptitudes` are recomputed as a derivative, and
`_refresh_items()` re-opens items by `min_skills`. This allows
the starting profile (0.12) to grow to `seek_promotion` (0.18) and higher
positions (0.28+), without editing the profile manually. In `CampaignEnv` career
actions are excluded from `legal_actions()` by default: the policy trains
skills, but promotion remains a player/UI decision; the flag
`career_actions=True` opens them for career policy calibration.

**Action economy.** Influence and connections are a political projection of `E`, not a
second budget. `_apply_daily_income()` every day returns
`CAMPAIGN_INFLUENCE_INCOME + CAMPAIGN_INFLUENCE_PER_AUTHORITY * authority`
of influence and `CAMPAIGN_FAVOR_INCOME + CAMPAIGN_FAVOR_PER_STANDING * standing`
of connections, only while the hero is alive and holds a position. Without this, the cost of
actions ate the resource in 2–3 turns, and the policy ended the day for most of the month:
the calibration measured idleness, not the game. Income grows with
position and reputation, so a high role acts more often, but the daily
budget `E` remains the constraint.

**Story finales.** The `storyline` block in the world config sets the chapter:
`min_day`, `deadline_day`, `win.standing_at_least`, `lose.standing_at_most`
+ `lose.days` and texts. `WorldEngine._check_storyline()` checks the rules at the
day boundary: early failure — several days in a row below the trust threshold; on
`deadline_day` the chapter ends with victory, defeat or `neutral`
(the deadline expired, there is no failure). Without the `storyline` block the world remains infinite.
`configs/storylines/world_demo.json` now refers to the outcome through
`world_outcome`, so the UI and `CampaignEnv` see the same finale.
The automatic career of the policy remains an open question §7.0 (No. 29).

- the hero and every character have `health`, `sickness`, `alive`;
  initial values are read from the config (`condition.health/sickness` of the world
  and `health/sickness` of the character), API — `infect_player`/`treat_player`,
  `infect_character`/`treat_character`;
- `end_day()` progresses the disease and deals damage; a healthy character
  restores health;
- the hero's death (`health <= 0`, including after exhaustion or disease)
  ends the campaign with defeat; a character's death marks them
  `alive = false` and forbids actions with them;
- organization collapse (§7 No. 28) — `power` or `cohesion` of the hero's node at or below
  `0.05` for `COLLAPSE_GRACE_DAYS` days in a row; a full zero of both scales
  collapses immediately. The counter is updated at most once a day
  (`_collapse_day`), so a repeated call of `_check_dismissal()` from
  `execute()` and `end_day()` does not turn one day into two.
  `organization_status()` returns `strain`, `pressure`,
  `collapse_days`, `collapse_in` and `deep_risk` (legitimacy below
  `COLLAPSE_LEGITIMACY` with `strain` already present);
- dismissal (§7 No. 29) — a role change, not defeat: at
  `standing <= DISMISSAL_STANDING` or structure legitimacy
  `<= DISMISSAL_LEGITIMACY`, `_dismiss()` removes the position, tries to grant
  another available role in the same structure and otherwise leaves the hero
  `attached=False`; `resign` uses the same path without auto-transfer.
  `dismissed`/`dismissal_count`/`career_history` record the event, and the campaign
  continues. A role change occurs no more than once a day
  (`_dismissal_day`) and no more than `ROLE_CHANGE_COOLDOWN_DAYS = 5` days
  (`last_role_change_day`): after a transfer the structure gets time to
  stabilize. `_apply_legitimacy_recovery()` returns
  `LEGITIMACY_RECOVERY = 0.02` legitimacy over calm days, but not below
  the collapse threshold; this slows daily churn.
  `_apply_organizational_drift()` closes the economy of collapse: at
  legitimacy below `DISMISSAL_LEGITIMACY` cohesion falls, below
  `COLLAPSE_LEGITIMACY` — force as well, an empty treasury accelerates erosion, while
  healthy legitimacy and treasury restore both scales. `deep_risk` from
  `organization_status()` ceases to be only a signal. A separate flag
  `collapsed` distinguishes collapse from the hero's death. In `CampaignEnv`, loss of position without a replacement is a terminal
  neutral outcome (`terminal_reason="dismissed"`), not a zombie episode;
- infinite frame (§7 No. 30): `WorldEngine.infinite=True` by default,
  passing `days` only marks `horizon_passed`; `end_storyline()`
  sets `ending` (`win`/`lose`/`neutral`), and `neutral` gives no
  terminal bonus of either victory or defeat. In `CampaignEnv` there is
  an adapter `TREAT_SELF` (not a world-config action): one action of the day removes
  `CAMPAIGN_TREAT_AMOUNT = 0.20` of disease, otherwise the policy has no countermeasure
  against deterministic delayed death. `target_mode="all"` opens
  actions for all available addressees, `target_mode="first"` preserves
  the previous narrow mode;
- `to_dict()`/`load_snapshot()` save the hero's and characters' conditions, day,
  career, `dismissed`/`dismissal_count`/`last_role_change_day`/`collapsed`/
  `collapse_days`/`ending`;
  old saves without the fields receive safe defaults;
- `WorldScreen` shows `H` and disease in the header, the battlefield panel — a disease
  bar; at `attached=False` the button leads to choosing a new position, and
  the world screen reuses the existing `WorldEngine`.

**Planner.** The first slice of the real-time planner is `campaign/planner.py`:
`WorldEngine.schedule_intent()`/`IntentQueue` postpone events to future
days, `_run_intents()` executes them at the start of `end_day()` before the AI move, and the queue
is part of the world snapshot. Kinds — `message` (log) and
`contact` (the character reaches out themselves). A character with `autonomous: true` schedules contacts themselves; by
default autonomy is off. Intraday ticks are closed by A5, priorities and
cancellation of intents — by slice 2; the production planner of the player's
end-to-end loop remains open.

**BDI on the campaign slice.** The arena weights of `BDIPolicy` encourage rest
(`+0.8` on the `END_DAY` slot) and penalize work (`-0.4`), so the baseline
always ended the day: legal actions were not visited, skills did not grow, and
the calibration measured idleness. `campaign_weights_from()` builds a separate
campaign prior (`END_DAY` `-0.6`, ordinary action `+0.6`, action code
`+0.3`); `score()`/`observe()` choose the weight set by the observation type,
so the arena does not change, and the campaign weights are trained and saved in the
checkpoint (`campaign_weights`). An old checkpoint without the field receives the prior
on top of the saved arena weights.

**Node autonomy.** Each node chooses at most one action per day:
`_ai_action()` iterates actions with `ai != false`, discards those unavailable
by actor/cost/requirements and maximizes the weighted sum of the node's
`interests`, relations with the target, the bonus of its polity and
a deterministic draw. Slice A5 distributes moves across intraday
slots (`_node_slot()`): `tick(max_slot=...)` runs nodes whose slot has already
arrived, and `end_day()` plays out the remainder. `node_action_day` records
the fact of the move and is part of the world snapshot, so `tick()` and `end_day()` do not
duplicate an autonomous action, and saving in the middle of the day does not repeat it.
Long-term node strategies are already read from JSON and affect
`_ai_score()` (A10, §2.3.6); automatic generation of goals and
plans without authored JSON is open.

**Campaign calibration.** `experiments/exp_campaign_calibration.py` measures
what the policy does over the horizon, not only how the fight ends. Run
N=50, days=30, warmup 5 episodes, held-out seeds 100000+ (slice A5,
2026-11-03, after the role-change cooldown, legitimacy recovery and
the economy of collapse):

| Policy | agent | opponent | neutral | trunc | median days | standing | median skill | role changes |
|---|---|---|---|---|---|---|---|---|
| `bdi` | 56% | 4% | 40% | 0% | 30 | 1.00 | 0.66 | 26 |
| `qtable-campaign` | 42% | 0% | 58% | 0% | 30 | 0.56 | 0.38 | 19 |
| `mlp` | 68% | 0% | 32% | 0% | 30 | 0.81 | 0.68 | 23 |

All sanity goals pass: the chapter finishes within the horizon, there is no
truncation anymore (`trunc = 0%`), and outcomes are split into victory, defeat and
`neutral`. `neutral` is mainly `deadline_day` without reaching the threshold and
loss of position without a replacement. There are no organization collapses or deaths, the median
disease is `0.00`: the daily slice is still determined by `standing`/
position, not by `H`/`sickness`. The median maximum skill `0.38–0.68`
shows that the policies really practice.

A separate signal for the next calibration: for `bdi` the median `standing`
reaches `1.0`, and `27/50` episodes hit the ceiling. This is not collapse and
not a mechanics error, but saturation of a successful line: a stable organization
allows choosing actions with positive `standing` more often. The `DECAY_*` thresholds
and the recovery rate should be tuned together with the deadline so that the
ceiling is not reached so often.

Before A5, role changes were a daily automaton: `bdi` — `108` per 20 episodes
(up to `13` per episode), because actions with `cost.node.legitimacy` dropped
structure legitimacy below `DISMISSAL_LEGITIMACY = 0.08` faster than it
recovered. `ROLE_CHANGE_COOLDOWN_DAYS = 5` and
`LEGITIMACY_RECOVERY = 0.02` reduced churn to `0.4–0.5` per episode.
The economy of collapse adds feedback: below `DISMISSAL_LEGITIMACY`
the structure loses cohesion, below `COLLAPSE_LEGITIMACY` — force, an empty treasury
accelerates erosion, while healthy legitimacy and treasury restore the scales. This
makes `deep_risk` a real process, but does not replace the collapse threshold:
`collapse_days` still counts days below `COLLAPSE_*`, and at N=50
there are no collapses. N=20 gives the same qualitative picture (`bdi` victories `10/20`,
collapses `0`). The thresholds and deadline remain a first slice, not a fit to
the desired result; exact calibration of the rate and the full set of finales —
open question §7 No. 28.

**Disease transmission.** `WorldEngine._spread_contagion()` checks living
actors in one node: if exactly one is sick, the recipient with chance
`CAMPAIGN_CONTAGION_CHANCE · sickness` adds
`CAMPAIGN_CONTAGION_SEVERITY · sickness` of the source. The roll is deterministic
(`_roll("contagion:...")`), the `infection` event goes to the log and to
`changes`, and transmission happens after the daily progress — the infected person will start
being sick from the next day. Without initial disease transmission is inert, so
old worlds and campaign calibration do not change. Tests —
`tests/test_world.py::test_campaign_contagion_*`.

#### 2.3.5. The arena environment actor

The `with_env` flag is no longer dead: `core41/environment.py` contains
`ArenaEnvironment` — an external actor that does not fight and belongs to neither
side. With `with_env=True` it ticks together with the match, and its
schedule is visible to the policy.

| Parameter | Value | Meaning |
|---|---|---|
| `ENV_EVENT_INTERVAL` | 17 ticks | exhaustion period |
| `ENV_RELIEF_INTERVAL` | 31 ticks | respite period |
| `ENV_ILLNESS_INTERVAL` | 500 ticks | period of the environmental disease source |
| `ENV_WOUND_INTERVAL` | 700 ticks | acute wound period |
| `ENV_ENERGY_DRAIN` | 2.0 | `E` loss on exhaustion |
| `ENV_HEALTH_DRAIN` | 0.2 | `H` loss on exhaustion |
| `ENV_ENERGY_RELIEF` | 3.0 | `E` return on respite |
| `ENV_HEALTH_RELIEF` | 0.1 | `H` return on respite |
| `ENV_SICKNESS` | 0.04 | `sickness` gain at the disease source |
| `ENV_WOUND_DAMAGE` | 3.0 | direct `H` damage from an acute wound |
| `ENV_DEFENSE_MATCH` | 0.70 | share of pressure when the work channel matches `defense` |
| `ENV_SEASON_LENGTH` | 240 ticks | season length |
| `ENV_SECONDARY_SHARE` | 0.5 | share of the effect for the second side |

Seasons (`SEASONS`) set the multiplier of event strength: `calm` — `0.60`, `lean` —
`1.00`, `harsh` — `1.30`, `recovery` — `0.80`. Asymmetry
(`asymmetric=True`, by default) chooses the primary side of an event
by deterministic alternation: it receives the full effect, the second —
`ENV_SECONDARY_SHARE`. With `asymmetric=False` events are symmetric again, which
is used by control tests.

Besides exhaustion and respite, the environment gives two rare sources of state:
`illness` (`ENV_ILLNESS_INTERVAL`) raises the target's `sickness` by
`ENV_SICKNESS` with a seasonal multiplier, and `wound` (`ENV_WOUND_INTERVAL`)
deals direct `H` damage of `ENV_WOUND_DAMAGE`. Both events respect
asymmetry and do not act on a dead side. The frequencies are chosen so that
over 2000 ticks there are several events: the environment remains a background, not a second
fighter, and does not replace explicit `--sickness`/contact transmission. These are
**acute** wounds (external damage), not a separate persistent wound state.

**Environment defense.** The environment has its own resource cycle (`force`,
income/upkeep) and seasonal defense. `ArenaEnvironment.defense` returns
`force` in seasons with a multiplier `>= 1.0` and `info` in calm seasons; `in_open`
— a synonym of `window_open()` compatible with the canonical agent. A side's work
enters the environment via `ingest(work, form)`: if the channel matches the current
`defense`, pressure is multiplied by `ENV_DEFENSE_MATCH` (`0.70`), so
spamming one channel is weaker than alternating `force`/`info`. `ArenaMatch` passes
`work.form`; old calls `ingest(work)` are treated as `force`. This closes the
`force/defense/in_open` slice: the environment is no longer only a schedule, it has an
observable stance that a different work channel can be opposed to.

`ArenaEnvironment.public_state()` returns the observable schedule:
`season`, `season_multiplier`, `strain` (0 right after an event, →1 before the
next), `relief`, `illness`, `wound`, `next_event`, `next_relief`,
`next_illness`, `next_wound`, `last_target`, `asymmetric`, `defense`,
`in_open`. `ArenaMatch` transfers `strain`/`season_multiplier` into
`Observation.env_pressure`/`Observation.env_season`; BDI/MLP/QTable receive
these two features (the vector grew from 19 to 21; later slot 22 was added
`env_window`, and the arena `duel-mlp` was expanded to 30 features). With
`with_env=False` the features are
neutral (`0.0`/`1.0`), so the control arm does not change.

`ArenaEnv` (the training environment) uses `with_env=True` by default — so
train/serve match the active game; `--no-with-env` in the CLI and
`with_env=False` in the API enable the control arm. `ArenaMatch` keeps
its own default `with_env=False` for backward compatibility of direct
calls; `BattlefieldModel` sets `env` as a real object, and environment events
go to the battlefield log. This is a working slice of
seasonality, asymmetry, the environmental disease source, acute wounds and
`force/defense/in_open`. The multi-phase environment plan is closed by A12 (2026-11-04):
`plan`/`plan_path` set a sequence of seasons, an intermediate phase
does not end the duel but moves the background to a new horizon. What remains open is the
full migration of organizational scales, the connection of campaign node strategies
with the arena plan and a full strategic environment policy (§7.0);
persistent wounds with a separate state and treatment
are implemented in the arena (A2) and the campaign (§2.3.4).

Calibration after the recalibration of 2026-11-03 (N=200, steps=2000,
`with_env=on`, fog): death `67.0%`, capture `32.5%`, timeout `0.5%`,
median `345` ticks, starvation damage share `17.2%` — all goals of §2.3.2 within
tolerance. Disease `0.00/0.25/0.50/0.75` (N=100) also passes the bands,
table — §2.3.3.

#### 2.3.6. Long-term campaign goals, labor market and migration (A10–A12)

**Node strategies.** `campaign/node_strategy.py` — the Data-Driven core of the
horizon: strategies are read from `world["strategies"]` or an external
`strategies_path`. Each entry sets selectors `nodes`/`target`
(`ids`, `domains`, `levels`, `kinds`, `polities`, `tags`), `goal.stat` with
`target`/`direction`, `horizon_days`, action weights `actions` and `bonus`. The bonus
decreases with progress and is added to `_ai_score()`; a completed or
expired strategy applies `completion`/`expiry.stats` once and
writes a `kind="strategy"` event. Progress lives in
`node_strategy_state` of the snapshot, the public view — `strategy_progress()`.
Example — `configs/worlds/agora_strategies.json` (four strategies:
order, knowledge, care, exchange).

**Labor market.** Settings — `world["labor_market"]`:
`rivals`, `refresh_days`, `structure_quota`, `quota`, `weights`
(`skill`/`standing`/`connection`), `rival_base`, `rival_spread`,
`rank_bonus`. The queue is stable within a `day // refresh_days` block and
rotates between blocks; `structure_quota` limits the number of
candidates from one structure, `quota` — the number of places for a node/domain.
`vacancy_board()` returns a flat list of vacancies; `office_options()`
keeps the `competition` field and adds `generation`/`refresh_in`.

**Saves.** `SAVE_VERSION = 4`. `migrate_save()` additively moves
version 1 → 2 (`node_strategy_state`, `environment_plan`), 2 → 3
(match dialogue memory) and 3 → 4 (`CAPABILITY_SCHEMA_VERSION = 2`,
`WORK_TRACE_VERSION = 1`), and returns an unknown
future version as is with a warning. `save_game()`
always writes containers of the current version; `load_game()` migrates an old
file before handing it to `view.app`.

**Story arcs.** `agora_crisis`, `agora_reform`, `agora_legacy` —
separate JSON files in `configs/storylines/` with their own scenes and
`world_outcome` conditions. New content is added without editing code:
the main file refers to `world_path`, `character_creation` and `scenes`.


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
  intraday slots and an intent queue (hybrid §7.1 No. 6);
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

A **hybrid planner** is adopted (§7.1 No. 6):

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
automata. `core41/composite.py` defines exactly the rules that
§7.1 No. 7–8 lacked.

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

## 3. Question 3 in detail: what a BDI automaton maximizes

### 3.1. BDI and non-BDI

There are no three types of automata. There are two modes:

- **BDI automata** — have beliefs, desires and
  intentions. They choose work based on expectations, memory,
  goals and relations. BDI is possessed by all entities with individual or
  collective consciousness: characters, organizations and similar
  entities. The player is a BDI automaton under human control.
- **Non-BDI automata** — work through fixed handlers, thresholds and
  reflexes. A tank, a car, an ordinary tool, a river and weather are non-BDI.
  Objects have no consciousness, so they have no BDI; at the same time an object can
  act autonomously through its handlers.

BDI is not a separate ontology and not a third type. It is a property of the handler and
state:

- **beliefs** — everything the automaton considers knowledge about the world, itself and others.
  Objective truth is not directly available to it; a belief has a source
  (observation, speech, rumor, reading, inference), confidence and, if necessary,
  a lifetime. Writing "world → belief" bypassing the prism of perception is forbidden:
  the channel can distort, filter, delay or fail to pass
  information;
- **desires** — goals, values, interests, needs;
- **intentions** — adopted plans, obligations and the work queue.

**The prism of perception.** The world belongs to the campaign, but a character does not read it
directly. Any observation passes through an individual channel: sense
organs, position, attention, traits, state, relations and expectations. At the
output — not a copy of the fact, but a belief with provenance. Hence three different
questions that must not be conflated: "what happened in the world", "what did the agent
perceive" and "what does it think about it". Lies, rumor and a promise live in the layer of
conversation and do not become facts of the world; a promise becomes a fact only
through fulfillment or breach.

The first slice of this prism is `campaign/perception.py` (`Signal`,
`Perception`, `WorldView`). Visibility rules are in
`configs/dialogue/world.json` (`perception.relations`), and
`build_knowledge(..., view=...)` separates the perceived, beliefs and
what was said; without `view` the adapter preserves the previous compatible snapshot.

A non-BDI automaton can also have state and feedback, but does not
consider alternatives. A BDI automaton still obeys 4-2-1: it has
`I/O/H/S/F/E/W`, and it sends work to other automata.

### 3.2. What the goal is composed of

The goal of a BDI automaton does not have to be a single scalar "utility".
It can be layered:

```text
U_i =
    viability (health, integrity, energy, force)
  + role             (performance of a function/position)
  + interests        (order, meaning, profit, knowledge, care...)
  + relations        (trust, obligations, reputation)
  + values           (values, prohibitions, identity)
  + horizon          (future position)
```

The weight of the layers depends on state:

- at low energy/health viability dominates;
- under threat of collapse — preservation of the organization;
- at high force — long-term goals and expansion;
- at high legitimacy — reforms; at low — coercion or
  waiting.

This is more important than "one utility formula": the goal must be derivable from
4-2-1, not hang as a separate action rating.

### 3.3. Expected utility, risk and horizon

Candidate:

```text
EU_i(a) = Σ_o P_i(o | a) * U_i(S_i', S_j', R_ij', ...)
          - risk_penalty_i(a)
          - cost_i(a)
```

where:

- `P_i(o | a)` — subjective probability of the outcome; it can be logistic
  or Bayesian;
- `U_i` — the layered utility above;
- `risk_penalty` — variance, CVaR or a penalty for the worst outcome;
- `cost_i` — work/energy/force/time.

Risk:

- a well-fed and strong automaton avoids risk;
- a desperate one takes risks;
- an organization with a large cushion can afford an adventure;
- a character with low health may choose risky treatment.

Horizon:

- a person may discount the future more strongly than an organization;
- an organization can plan for years;
- values can be "hard constraints" rather than soft weights.

Memory and learning:

- update `P_i` after successes/failures;
- update relations and reputation;
- remember who helped/betrayed;
- take asymmetry into account: "I trust them" ≠ "they trust me";
- bounded rationality: softmax, choosing the first acceptable option
  (satisficing), limited attention, not a perfect `argmax`.

### 3.4. Betrayal and allies

Asymmetric relations mean that an alliance is not one variable but a
structure of mutual expectations. Betrayal must be **allowed**, but
have a price:

- loss of future work/help;
- loss of reputation;
- retaliatory work/revenge;
- loss of access to the ally's input/handler;
- internal conflict with values;
- risk of collapse of one's own organization.

Example: a minister may sacrifice an ally to save the government.
This is not a "moral bug" but a strategy with a price. If the price is not modeled,
a BDI agent will betray endlessly as soon as it becomes profitable.

Questions:

- is betrayal always allowed or only under certain states;
- is the price a relation, reputation, work or all at once;
- can values be a hard prohibition;
- how do allies coordinate work;
- how does a coalition arise and how does it collapse.

### 3.5. Examples

#### Example A. The clerk and the ministry

The clerk is an automaton with low energy, medium force (position), state
"overloaded" and an asymmetric relation: they fear the boss, the boss does not
notice them.

Actions:

- send a report (work: information);
- ask an ally to pass it on (work: request + information);
- stay silent/rest (internal recovery work);
- forge/embellish (work: information + risk).

Success of the report:

```text
p = sigmoid(
    β0
  + β_skill * administration
  + β_authority * clerk_authority
  - β_resistance * boss_handler_strictness
  - β_state * boss_distrust
)
```

If successful — the boss's input is accepted, the clerk receives the state "noticed",
and energy is spent. If it fails — the report is rejected, the relation worsens,
and the energy is still spent. The clerk can choose an ally if their
expected utility is higher, but this creates an obligation.

#### Example B. The merchant

For the merchant, energy = money/stock, force = market position/guards, state =
reputation/warehouse. Actions: sell grain, hold it back, smuggle it, give a bribe,
help the city.

Context:

- the city needs grain (input);
- the guild has a "friend/foe" handler;
- the guards have force and state;
- the partner has asymmetric trust.

The merchant can betray the partner for profit, but will lose future work,
reputation and, possibly, protection. If energy is low, they sell; if force is
high, they hold back; if desperate, they take risks.

#### Example C. The priest

Energy = attention/faith, force = moral authority, state = doubt.
Actions: sermon, help, intrigue, rest. The value "mercy" may
forbid intrigue; the value "faith" strengthens the sermon. Failure of a sermon
may not only give no work but also increase doubt.

#### Example D. The government

The government is a composite automaton. Energy = budget/political capital,
force = administrative/coercive capability, state = legitimacy/
cohesion. Actions: tax, reform, coercion,
negotiations. Child ministries process work but have their own
states and interests.
Failure of a reform may hit legitimacy, not only the budget.

#### Example E. Nature

A river does not maximize utility. It has a handler: water flow,
erosion, sediment transport. A person sends work (dam, discharge), the river
changes state and returns work (flood). This is not a BDI automaton but an
ordinary automaton with physical/biological handlers.

---

## 4. Question 4 in detail: the economy of work

### 4.1. Force, energy and work: the proposal

Adopted: **energy is one and universal**. There is no typed energy.

Minimal semantics:

- `E_i` — a non-negative scalar of universal energy. Work spends `E`;
  inputs can replenish or convert `E` through a handler; losses
  go into entropy/waste.
- `F_i` — a non-negative scalar of force/throughput/resistance.
  `F` is not energy: it limits the maximum work per interval
  and protects against incoming work; it can be damaged and restored.
- `W_ij` — the flow of work per interval: `{amount, form, payload, duration}`.
  `amount` is measured in units of energy; `form` — a channel/form of influence
  (physical, informational, monetary, coercive), but **not a separate
  type of energy**; `payload` — the useful load.
- `S_i` — state; `H_i` — handler; `I_i/O_i` — input and output.
- The effect of work is not a property of the work itself: it is determined by the
  recipient — their input, handler, state, force/energy and the participation
  of third automata.

Possible equations:

```text
E_i(t+1) = E_i(t) + input_energy_i(t)
           - cost_i(W_i(t))
           - maintenance_i(t)
           - loss_i(t)

F_i(t+1) = F_i(t) + growth_i(t) + repair_i(t) - damage_i(t)

W_ij(t) <= min(F_i(t), E_i(t)/dt, handler_rate_i, channel_capacity)

E_j += W_ij * efficiency(context)
loss  = W_ij * (1 - efficiency(context))

effect_j = H_j(S_j, I_j + W_ij, F_j, E_j, context)
```

`E_j += ...` describes only the energy balance. The direction of the effect —
treatment, damage, persuasion, enrichment, infection — is determined by `H_j`; work
can both add energy and take it away or damage `F`.

`efficiency` depends on the handler, state, force/energy of the recipient and
third automata. Losses do not disappear: they are aggregated as entropy,
waste, wear or a side effect. This is lossy aggregation:
a chain of conversions always loses part of the energy and can
change the state of the participants.

Work is not equal to energy: energy is the ability to perform work, work is a
process/transfer. Force is not conserved: it can be built, damaged or
lost. Money is a form of accounting/storage of universal energy or the right to
it; information is a signal whose processing costs energy; influence,
legitimacy and trust are states/relations, not energy.

### 4.2. One universal energy

Adopted: there will be no typed energy. This means:

- bread can turn into money through trade — this is admissible;
- but the transformation goes through a market/trade handler, requires
  a suitable input and state, and happens with a loss;
- without a market, a buyer or a suitable handler, bread will not become
  money; it can be eaten, given away, taken away or spoil;
- the same energy in different contexts gives different effects: food
  restores health, money buys work, a gift changes
  relations, a tax causes resistance;
- a direct "bread → political campaign" without a chain of exchanges and losses
  is impossible;
- force does not automatically turn into energy; this requires a
  handler (destruction, burning, sale of property) with a loss.

One universal energy does not mean the same effect. On the contrary,
context — input, output, handler, state and third automata — decides
what happens. This is not "magical conversion" but modeling of trade,
exchange and losses.

Losses and entropy, price formation, the `E` ceiling, the connection of `E` with `F` and
the display of the conversion chain are closed in §2.6 and §2.12. `F` does not turn into `E`
directly: it is restored by rest and structural response, while repair
is paid with `E`.

### 4.3. Sources, sinks, maintenance

Sources:

- nature: solar energy, water, soil, minerals, biomass;
- organisms: food, water, rest, health;
- economy: production, trade, money, credit;
- organizations: budgets, personnel, infrastructure, legitimacy;
- information: attention, trust, evidence, reputation.

Sinks:

- wear/damage of force;
- energy expenditure;
- waste/heat/pollution;
- loss of legitimacy/trust;
- aging/disease.

Maintenance:

```text
maintenance_i = f(F_i, S_i, level_i)
```

If `E_i` is below maintenance costs, the automaton degrades: force falls, state
worsens, work becomes more expensive. This creates economic pressure,
but does not turn everyone into paupers.

### 4.4. Cost and scale

The current model uses fixed `-0.05 wealth` and absolute effects.
In 4-2-1 the cost must depend on:

- the amount of work;
- the actor's force/level;
- the target's resistance;
- distance/channel;
- domain;
- preparation;
- state/wear.

For example:

```text
cost = c0
     + c_level * level_i
     + c_work * W
     + c_resistance * F_j
     + c_domain * domain_factor
```

The effect must depend on the delivered work and the target's handler, not be
a fixed `-0.08 legitimacy` for any target.

### 4.5. Examples

#### Example 1. The bakery

- inputs: grain, fuel, labor, water;
- outputs: bread, heat, waste;
- handler: baking;
- state: oven, stock, reputation;
- force: capacity of the oven/workshop;
- energy: fuel/labor/money;
- work: turning grain into bread and delivery.

If the fuel runs out — work stops. If the oven is damaged —
force/throughput decreases. If the bread is not sold — the state
"spoilage", energy/money is not returned. Bread is a form of universal
energy/goods; in the context of a market it can turn into money, but only
through a trade handler, with losses and with a buyer present.

#### Example 2. The clinic

- inputs: medicines, staff, patients;
- outputs: treatment, health, training;
- handler: medicine;
- state: trust, license, wear;
- force: beds/equipment;
- energy: budget/supplies;
- work: treatment.

If supplies are scarce — priorities have to be distributed rather than treating
everyone. If legitimacy is low — patients do not come. If staff trust
is low — slowdown. A patient's death is a loss of state/trust,
not just `standing -0.01`.

#### Example 3. The government

- inputs: taxes, information, demands, personnel;
- outputs: laws, services, order, coercion;
- handler: bureaucracy/politics;
- state: legitimacy, cohesion, corruption;
- force: administrative/coercive capability;
- energy: budget/political capital;
- work: governance.

Low budget → fewer services or more coercion. Low legitimacy →
coercion is more expensive, more resistance. Corruption → losses of work/energy.
Collapse — failure of handlers/loss of force/energy/legitimacy.

#### Example 4. The editorial office

- inputs: information, paper, labor, attention;
- outputs: articles, opinion, reputation;
- handler: editing/printing;
- state: trust, circulation, censorship;
- force: reach/brand;
- energy: money/attention;
- work: publication.

If trust is low — the reader's handler rejects it. If paper is expensive
— smaller circulation. If censorship is strong — work is distorted/blocked.

#### Example 5. The human

- inputs: food, water, rest, information, social influences;
- outputs: labor, decisions, emotions, help;
- handlers: metabolism, thinking, skills;
- state: health, mood, fatigue, memory;
- force: physical/mental capability;
- energy: calories/attention;
- work: actions.

If health is ignored — degradation and death. If energy is low —
one cannot work, one needs to rest/ask for help. Skills are handlers
that grow from work and training.

#### Example 6. The river and the forest

River: energy of the flow, force of the bed, work of erosion/transport, state of the level.
Forest: energy of sun/water, force of biomass/roots, work of growth/oxygen,
state of health/age. A person sends work (dam,
pollution, logging), nature returns work (flood, crop failure,
climate change). This is not the economy of money, but the same 4-2-1 scheme.

### 4.6. How this fixes the current model

Now:

- BDI agents act for free;
- 43 nodes receive an action once a day;
- `wealth` drops to zero;
- cost is fixed;
- effects are absolute;
- the player has almost no influence.

In 4-2-1:

- every action is work, it has a cost and a channel;
- BDI agents pay from their own energy/force;
- actions are limited by energy/attention, not by "one slot";
- wealth is not the only scale; there is force, state, health;
- the effect depends on the delivered work and the handler;
- nature and objects are included in the same loop.

But this requires answers to the questions of section 7, otherwise the result will be an even more
complex but no less arbitrary model.

---

## 5. Mapping current scales onto 4-2-1 (adopted: projections)

| Current scale | Meaning in 4-2-1 | Note |
|---|---|---|
| `power` | projection of `F` + authority + relations | not a separate metric |
| `wealth` | monetary form of `E` | not a separate resource |
| `legitimacy` | state `S` | influence on input/handler |
| `cohesion` | state `S` | integrity of composition |
| `reach` | constraint of `O`/channel | not a metric |
| `capacity` | constraint of `H` | not a metric |
| `influence`, `favor`, `evidence` | states/rights/obligations | not energy |
| `standing` | state/reputation | not a victory condition |
| `health` | state/need | must be added |
| `items` | non-BDI automata | can act autonomously |
| `characters` | BDI automata | act on their own |

Adopted: the current six statistics become projections/special cases,
not the foundation of the core.

Target separation:

- the core stores `F`, `E`, `S`, relations and automata;
- old scales remain **projections/aliases** for the UI and content;
- `wealth` — monetary form of `E`, not a separate resource;
- `power` — projection of `F`, authority and relations;
- `legitimacy`/`cohesion` — states `S`;
- `reach`/`capacity` — constraints of `O`/`H`, not independent metrics;
- `standing` — state/reputation, not a victory condition;
- `influence`/`favor`/`evidence` — states, rights or obligations;
- `health` — a state/need that does not exist yet.

During migration, projections can be kept temporarily for old actions, but one cannot
leave two independent models: old scales must be computed from the core, not
live alongside it.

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

## 7. Registry of questions: closed decisions and open items

The section keeps the history of closing questions. Items marked **Closed** —
are adopted decisions and references to the implementation, not blockers. Before
planning work, see §7.0 and [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md)
§7.

### 7.0. What is really open (as of 2026-11-09)

1. **The economy of collapse and legitimacy (No. 28, partially).** Grace collapse
   (`COLLAPSE_GRACE_DAYS`), drift and legitimacy recovery
   are implemented; open are the exact economy of collapse and legitimacy as
   an independent criterion, not an amplifier of the `deep_risk` signal.
2. **The policy's career and coalition collapse (No. 29, partially).** The manual labor
   market, candidate queue and negotiations with a rival are implemented;
   open are the automatic career of the policy without a player move and the full
   economy of coalition collapse.
3. **Rate and finales (No. 30, partially).** The infinite horizon, storyline
   `win/lose/neutral` and skill growth are implemented; open are calibration
   of the rate, the full set of story finales and the economy of collapse/legitimacy.
4. **Node strategies (§2.3.6).** Long-term strategies are read from JSON
   (`campaign/node_strategy.py`, A10) and affect `_ai_score()`; open is
   automatic generation of goals and plans without authored JSON.
5. **Connection of campaign strategies with the arena plan (§2.3.5).** Open.
6. **Full migration of organizational scales (§2.8).** The character is already on
   `E/F/H`, but `power/cohesion/...` remain legacy projections of the world;
   their full migration is open.
7. **Influence of relation axes on input/handler/output (§2.10, partially).**
   `affinity` affects autonomy and `_ai_score()`, `relation_effect()`
   limits the reception of work; open is the full influence of `trust/fear/respect`
   on the handler and output.
8. **Production planner (see [`AGENTS.md`](AGENTS.md) §5).** The intent
   queue, slots and `tick()` are implemented (A5); open is the player's end-to-end game
   loop on top of these primitives.
9. **Strategic environment policy (see [`AGENTS.md`](AGENTS.md) §5).**
   The multi-phase plan (`force/defense/in_open`) and environment goals work as
   background; open is a full strategic policy that chooses
   the environment's line, not only follows the config.

Intraday ticks, priorities/cancellation of intents, obligations, display of
asymmetry, persistent wounds, LOD and the log are **closed** — see items 14–20,
27–32 and 36–42.

### 7.1. Core semantics

1. **Closed (§2.6).** `E` is measured in normalized points `[0,
   max_energy]` (`max_energy = 100` for a character); work is paid
   in points, `E = 0` — exhaustion, not death. The ceiling is set by
   `max_energy`, and the connection with `F` — through throughput
   (`F · duration · FORCE_WORK_RATIO`).
2. **Closed (§2.6).** `F` is both structural integrity and throughput
   capacity: damage is absorbed by `F` first, work is limited by `F ·`
   duration. Recovery — rest (`REST_FORCE`) and the structural
   response of successful work (`FORCE_FEEDBACK_SHARE`).
3. **Closed (§2.6).** Conversion efficiency, losses and entropy
   are accounted additively: `loss + entropy + stored = amount`; the world is open,
   so there is no full energy conservation — part of the work always dissipates.
4. **Closed (§2.6).** `Work = {amount, form, payload, duration}` —
   the minimal contract: `form` — channel, `payload` — typed
   load (`item/evidence/order/info/force`), `duration` — duration.
   `core41/payload.py` stores payload as an immutable tuple of pairs, checks
   the schema, adds default values and applies the load to the recipient's
   state. A payload without `kind` remains opaque to its own
   handler; a schema error does not cancel accepted work.
5. **Closed (§2.6).** Handlers are deterministic functions
   `(target, work, source, world)`; stochasticity only in the resolver via
   `world.rng`. `Automaton.set_handler()` replaces a handler explicitly during
   the automaton's lifetime, `None` returns `default_receive`.
6. **Closed (§2.5).** The planner is a hybrid: the arena at a fixed step
   `1 s` with limited catch-up, the campaign — a daily boundary plus
   intraday slots and an event intent queue. The snapshot stores
   the queue and day/slot, but not accumulated seconds; queue overflow
   is limited by `MAX_INTENTS = 64`.
7. **Closed (§2.7).** Aggregation of the parent's `F/E/S`: capacity (`F`, `E`)
   adds up, quality (`H`, skill, efficiency) — a weighted average of
   normalized shares by structural mass; work is distributed among the
   leaves without duplication (`loss + entropy + stored = amount`).
   A composite automaton is dead only when there are no living parts; the worst
   `sickness`/`wound` are propagated as `max`.
8. **Closed (§2.7).** "Part of an automaton" — nesting is arbitrary but
   acyclic and limited by `MAX_COMPOSITE_DEPTH = 8`; duplicate ids,
   self-nesting and cycles are rejected, re-adding moves the child
   from the old parent. Persistence saves the state and known
   children, but not handlers.

### 7.2. Display and compatibility

9. **Closed (§2.8).** Health — `H` (`S`), fatigue — the derivative
   `1 - E/E_max`, energy — `E`, skills — states/handlers of the automaton.
   `player_core_state()`/`WorldEngine.projection_view()` return raw
   `F/E/H` and shares.
10. **Closed (§2.8).** Old scales do not migrate into the new model but
    are declared projections of `F/E/S`/states; writing `standing` changes `F`,
    `actions_left` — a projection of `E`. The registry `campaign/projections.py` serves
    as the single point of correspondence for content and the UI.
11. **Closed (§2.8).** The UI shows both levels: raw `F/E`/`H` (and
    disease/wound) plus compatible chips `standing/influence/favor/evidence`
    and the number of actions. `describe_projection()` explains the meaning of each name.
12. **Closed (§2.8).** `standing` — an alias of `F`, `influence`/`favor` —
    states/rights, `evidence` — an obligation; none of them is a
    second action budget. `E` remains the only payment for work.
13. **Closed (§2.8).** Snapshots are versioned: `SCHEMA_VERSION = 3`,
    `schema_version` in `WorldEngine.to_dict()` and
    `AutomataCampaign.save_snapshot()`, old snapshots are read as v0,
    missing fields are filled with default values, and a snapshot from the
    future is rejected by `ensure_supported_snapshot()`. `migrate_snapshot()`
    marks an old snapshot with the current version in memory.

### 7.3. BDI

14. **Closed (§2.9).** The player manages BDI through explicit directives with a
    term: `autonomy`, `intentions`, `beliefs`, `desires`, `work_queue`.
    `autonomy` and `intentions` act on the planner, `beliefs`/`desires`
    do not rewrite trained weights, the work queue remains in
    `IntentQueue`. After `expires_day` the directive is removed, and autonomy
    returns.
15. **Closed (§2.9).** BDI is a property of the control loop, not of the type
    of organism. An organization is a composite BDI; an animal receives BDI when
    it has goals and observations; objects/nature — non-BDI without an explicit
    loop. Collective consciousness — the BDI of the shell plus the BDI of the parts.
16. **Closed (§2.9).** The goal is explicit utility (weights over features) plus
    named drives/needs; emergence is admissible as a
    consequence of interaction, but does not replace the evaluation function.
17. **Closed (§2.9).** Risk/horizon/memory/learning — discount, learning
    rate, epsilon, observations and the intent queue; bounded
    rationality — the action budget, not omniscience.
18. **Closed (§2.14).** Betrayal is allowed by default and has a price
    in relations/reputation/obligations. A hard prohibition is set only by an
    explicit `values` block on an action (`forbid`, `require_any`, `threshold`,
    `betrayal`); the world can declare a constraint for the betrayal flag
    via `values.defaults.betrayal`. The main value is stronger than
    the supporting one, old snapshots are matched by labels, and a node can
    have its own `values`. The check sits in `validate()` and the AI's
    action choice and does not replace the success roll.
19. **Closed (§2.14).** `campaign/coalitions.py` defines the mathematical
    form of a pair (average of mutual axes plus a bounded bonus of
    obligations), deterministic formation by `form_days` and collapse
    by `decay_days`/exit of a participant. Inside an active coalition
    `_ai_score()` adds a small bonus to cooperation, and the log,
    pressure and ids survive the snapshot. The `coalitions` block is off by
    default.
20. **Closed (§2.9).** BDI thinks by events/schedule
    (`autonomy_period`, slots, `IntentQueue`), not every frame; a separate
    planner already exists, and the player can suspend autonomy with a directive.

### 7.4. Economy

21. **Closed (§2.12).** The price is `E`; `conversion_quote()` gives an
    additive breakdown `loss/entropy/stored`, `price_for_effect()`
    computes the price as `effect / efficiency`, and `conversion_chain()` does not
    create work out of thin air. A bad channel is more expensive, not cheaper.
22. **Closed (§2.12).** Sources/sinks are reduced by `balance()`, maintenance
    is computed by `maintenance_cost(level, F, wound)` and paid from `E`;
    a deficit turns into wear of `F/H`, not into a minus. Waste —
    `waste_quote()`, repair — `repair_quote()`, the sink is applied at the
    day boundary by the `economy` block.
23. **Closed (§2.12).** `scaled_cost()` scales the price by level,
    force, resistance and domain; `scaled_effect()` — the effect by the
    delivered share and resistance. Default weights are zero, so
    old content preserves calibration.
24. **Closed (§2.12).** `poverty_status()` is a soft signal, not a prohibition;
    `END_DAY` is always available. Valves: rest (spends actions), help
    (trust + treasury + `favor`), credit (debt with a term and interest),
    repair (explicit `E`). There are no free actions.
25. **Closed (§2.12).** `E` is the only universal energy; money —
    stored energy/right (`wealth`), information — a signal,
    political capital — rights/states. `exchange_quote()` allows
    only the market exchange `wealth ↔ energy` with a loss; influence, connections and
    evidence are not converted into `E` directly.
26. **Closed (§2.12).** Nature is a non-BDI automaton: `nature_yield(season,
    fertility, labor, damage)` computes work from a seasonal source,
    passes it through the usual conversion and returns part to the node's treasury;
    damage reduces work. `nature_view()`/`economy.nature` enable this
    for a specific node.

### 7.5. Defeat, time and frame

27. Death: the first slice is closed in §2.3.1 (`H=100`, rest `+0.75`, starvation `-1`,
    damage overflow `0.70` after `F=0`, multipliers
    `aging/illness/stress/care`); duel calibration — §2.3.2. Disease as a
    process, the treatment API and the sixth action `TREAT` are closed in §2.3.3; death,
    disease, grace collapse of the organization, role change and the infinite horizon in
    the campaign — the first slice of §2.3.4; the campaign character is moved to `E/F/H`
    (`CampaignActor`), and the arena's `with_env` became a real actor
    (`ArenaEnvironment`, §2.3.5); background/offline catch-up — `campaign/clock.py`.
    The environmental disease reservoir and acute wounds are closed by §2.3.5; persistent
    wounds with a separate state and treatment are closed in the campaign (§2.3.4);
    the intraday campaign action is closed by A5 clock slots (§7 No. 31).
    27.1. Infection: **the first slice is closed** in §2.3.3 — explicit `--sickness`/
        `infect()` plus contact asymmetric transmission on a successful
        `force` contact. The environmental disease reservoir and acute wounds are closed
        by the first slice of §2.3.5; transmission in the campaign is closed by §2.3.4,
        persistent wounds with a separate state/treatment are closed in the campaign
        (§2.3.4).
    27.2. Observability and action: **closed** in §2.3.3. `sickness` is part of
        `Observation` (`self_sickness`/`opponent_sickness`), BDI and QTable
        see it, treatment is the sixth action `TREAT`, not a branch of `REST`.
    27.3. Persistence: **closed** in §2.3.3. `health`/`sickness` —
        character state, `condition_state()`/`load_condition()` carry
        it; `reset_state()` remains a hard reset of the match. The arena save stores
        the current `health_rl/ai` and `sickness_rl/ai`, not only the initial
        value. Policies are not part of the save and are loaded from the checkpoint.
    27.4. Double counting: **closed** in §2.3.3. `illness` sets the dynamics of
        the disease (progress, rest, treatment) and overall damage, but does not multiply damage
        from the current `sickness` again; `SICKNESS_*`,
        `TREAT_ENERGY_FRACTION` and `CONTAGION_*` are calibrated, initial disease is set
        separately for the sides.
    27.5. Influence on work: **closed** in §2.3.3. `sickness` reduces work
        success through `work_effectiveness` in the `success_probability` logit,
        without changing the stored skill and without adding an `E` cost;
        `health_factors.illness` does not duplicate the penalty and acts only through
        the severity of the disease.
28. Organization collapse: **the first slice is closed** in §2.3.4. The threshold of force and
    cohesion `0.05`, collapse — after `COLLAPSE_GRACE_DAYS = 2` days in a row
    below the threshold (a full zero — immediately); `organization_status()` returns
    `strain/pressure/collapse_in`, legitimacy below `0.02` for now only
    strengthens the `deep_risk` signal. Open are the exact economy of collapse and
    legitimacy as an independent criterion; coalition collapse is closed in
    §2.14.
29. Dismissal — transition to another role: **the first slice is closed**. At
    `standing <= 0.05` or structure legitimacy `<= 0.08` the hero loses
    the position and receives another available role in the same structure, otherwise
    remains out of service and chooses a role via the UI; `resign` — the same path without
    auto-transfer. Role change is idempotent within a day
    (`_dismissal_day`), and in `CampaignEnv` loss of position without a replacement is
    a terminal neutral outcome, not an infinite `END_DAY`. Personal
    resources are preserved on promotion/transfer: a successful move writes off
    only the cost of the action, while influence/connections/reputation pass into the new
    role. The baseline of the new position is applied on the initial `attach()` and
    after dismissal, when the hero starts in the new role from a clean slate.
    **Labor market — extension (2026-11-04):** `office_options()` returns
    `competition` — a deterministic queue that is refreshed in
    blocks of `refresh_days` and rotates between generations. The player's score —
    `skill_weight·skill + standing_weight·standing +
    connection_weight·connection`; the rival's score —
    `rival_base + rival_spread·roll + rank_bonus·(5-rank)`. The inter-structure
    quota (`structure_quota`) prevents one structure from occupying the entire queue,
    the vacancy quota (`quota` by node/domain) limits the number of places.
    If the best candidate is stronger, promotion/transfer are unavailable with a reason
    and **do not write off resources**. The queue depends on the seed, the block of days and the id
    of the position, so the UI and `execute()` see the same thing;
    `vacancy_board()` — the public API of the vacancy board. **Negotiations with
    a rival — the first slice (2026-11-06):**
    `labor_negotiation_offer(office_id, rival_id)` returns the cost
    (`influence`/`favor`), the chance and the reason for unavailability without writing off
    resources; `negotiate_rival()` costs one action of the day, success removes
    the rival's candidacy until the next generation of the queue
    (`labor_negotiations` in the snapshot), failure worsens the relation. The chance
    depends on the difference of scores, the relation and the number of attempts; external
    contenders (`external:*`) do not enter negotiations. Open are the
    automatic career of the policy and the full economy of coalition collapse.
30. Infinite RTS: **the first slice is closed**. `WorldEngine.infinite = True`
    by default, passing `days` only marks `horizon_passed` and does not
    give `win`; `end_storyline()` and `effects["ending"]` set
    `win/lose/neutral`, and `neutral` is a narrative finale without
    objective victory and without a terminal bonus. `CampaignEnv` treats
    `max_days` as training truncation (`truncated`, `winner=None`), not as
    defeat. In the arena the step limit is also truncation: a timeout no longer
    awards victory by the remainder of `(force, health)`. **Action economy and
    story finales are closed by the first slice:** `_apply_daily_income()`
    returns influence/connections by position and reputation, so `E` is again
    a real budget, not a mask of an empty treasury; the `storyline` block in the world
    config sets the chapter with `deadline_day` and `win`/`lose` rules, and
    `_check_storyline()` completes it with victory, defeat or `neutral`.
    Without the block the world remains infinite. **Skill growth is closed
    by the first slice:** `execute()` trains the skills of the target/action domain with
    saturation towards `CAMPAIGN_SKILL_CAP`, so the starting profile can
    grow to the requirements of promotion. BDI on the campaign slice uses
    separate `campaign_weights`, otherwise the arena rest prior made the baseline
    inactive. Career actions are excluded by default
    from `CampaignEnv.legal_actions()`, but `career_actions=True` opens them;
    the automatic career of the policy is part of the open calibration
    question. Open are calibration of the rate, the full set of finales and the economy of
    collapse/legitimacy.
31. Background and offline: **the first slice is closed**. `campaign/clock.py` converts
    real seconds into physical days (`SECONDS_PER_DAY = 86400`,
    `MAX_CATCHUP_DAYS = 7`); at `1x` one world day equals one real
    day. `WorldScreen.update()` performs background catch-up when the window is inactive,
    auto-pause triggers on death, critical `H`/`sickness`,
    a completed storyline and absence of a position. Offline catch-up after loading is limited by `saved_at` and
    `max_offline_days`; old saves and time from the future give zero.
    **Planner — slices 1–3 are closed** (`campaign/planner.py`):
    `WorldEngine.schedule_intent()`/`IntentQueue` postpone events to
    future days, execute them at the start of `end_day()` before the AI move and save them in
    the world snapshot; a character with `autonomous: true` schedules contacts themselves.
    Priorities and `cancel_when` were added by slice 2. **Intraday ticks
    are closed by A5 (2026-11-03):** `CampaignClock.slot` projects accumulated
    seconds onto slots `0..SLOTS_MAX`, and `WorldScreen.update()` calls
    `WorldEngine.tick(max_slot=clock.slot)` before the day transition. Nodes are also
    distributed across slots (`_node_slot()`), and `node_action_day`
    is saved in the snapshot; `end_day()` plays out the rest. **Long-term
    node strategies are closed by A10 (2026-11-04):** `campaign/node_strategy.py`
    reads JSON strategies, adds a bonus to `_ai_score()`, stores progress
    in `node_strategy_state` and returns `strategy_progress()`; completion and
    expiry are written to the log and can change the node's scales. Content —
    `configs/worlds/agora_strategies.json`; selectors support
    `domains/levels/kinds/polities/tags`.
32. **Closed (§2.13).** The critical event for auto-pause is death,
    collapse, dismissal, finale, critical `H`/`sickness` and kinds explicitly
    declared by content (`logging.pause`). State is checked by
    `campaign.clock`, events of the current day — by `WorldEngine.critical_pause_reason()`;
    an old record does not hold the pause forever. This is a stop of **background catch-up**
    by event, not a user pause. Campaign speeds are explicit
    multipliers `≥ 1x`; pause and slowdown below `1x` are forbidden.

### 7.6. Success and relations

33. **Closed (§2.11).** Logit predictors: `intercept`, attacker's skill ·
    work capacity · health, `authority`, defender's resistance,
    open window, environmental pressure, reconnaissance weak point and
    volume of work. `F/E/H` enter through skill, `authority`, disease/wound and
    resistance; relations — as a separate bounded shift. Third
    automata have no separate term: they influence through
    `authority`, `relations` and `resistance`.
34. **Closed (§2.11).** Coefficients are named
    (`DEFAULT_SUCCESS_COEFFICIENTS`); an action can override them in
    `success.coefficients`/`success_coefficients`, unknown keys are
    ignored, values are limited to `[-10, 10]`. Calibration —
    deterministic replay over seed and recorded margin.
35. **Closed (§2.11).** Success is binary (`roll < chance`), but the result
    carries `chance`, `roll` and `margin = chance − roll`. The margin is
    diagnostics and calibration material, not a second way to determine the
    outcome; by default it does not scale effects.
36. **Closed (§2.10).** An obligation is a record
    `{creditor, debtor, kind, amount, created_day, due_day,
    fulfilled_day, status, note}` in `ObligationLedger`; it is not energy and
    not a second budget. `kind ∈ {debt, favor, duty, evidence}`,
    `status ∈ {open, fulfilled, cancelled}`, overdue is computed, not
    erasing the debt. A separate `reputation` was not introduced: its role is played by
    `standing`, and `evidence` can create an obligation explicitly.
37. **Closed (§2.10).** The axes `affinity/trust/fear/respect` influence
    the reception of work through `relation_effect()` with explicit weights by forms
    `force`/`info` and a limit `0.20`; the direction is `R_target→actor`.
    The contribution enters `WorldEngine._action_chance()` before core mixing and
    does not replace `F/E`, skill and resistance.
38. **Closed (§2.10).** `asymmetry_rows()` returns both directions in a
    stable order of axes; the structure card shows
    `you → target`/`target → you` and compact axes. `character_relations()`
    still returns both directions for characters.

### 7.7. Scale

39. **Closed (§2.13).** `campaign/lod.py` defines three levels of detail along the
    `parent`/`children`/`links` hierarchy: LOD0 — the hero and the inner circle,
    LOD1 — near periphery, LOD2 — far. Distant nodes move less often but
    do not disappear: daily drift, the economy and health continue
    to act. LOD is off by default, so old worlds do not
    change behavior.
40. **Closed (§2.13).** Tick cost is observed via `tick_stats`
    (`ticks/intents/nodes_considered/nodes_skipped/nodes_acted/last_cost`);
    it is reduced by LOD skipping, profile caching and prohibition of re-querying
    a node on the same day. Separate batching is not needed: the campaign is already
    event-driven at the day and slot boundary.
41. **Closed (§2.13).** `logbook.log_view()` marks up and filters the log
    without mutation, `digest()` gives a summary by days/kinds, `summary_text()` —
    the HUD line. `compact()` keeps critical records and recent
    history, and is enabled by the `logging.compact` block; the `log_trimmed`
    counter survives the snapshot.
42. **Closed (§2.13).** The snapshot stores `log`, `log_trimmed` and
    `SCHEMA_VERSION`; LOD and `tick_stats` are derived and rebuilt
    after loading. Acceleration changes only the number of calls to
    `end_day()`/`tick()`, not the rules, so the background does not desynchronize.

---

## 8. Proposed order of further work

1. **Units, limits and losses of `E`/`F`.** Closed in §2.6: normalized
   scales, ceilings, the dual nature of `F`, additive accounting
   `loss/entropy/stored`, deterministic handlers, typed
   `payload` (`item/evidence/order/info/force`). Composite automata
   are closed in §2.7: aggregation of capacity/quality, distribution of work,
   nesting and persistence.
2. **Health, death, disease and organization collapse.** The first slice, disease,
   contact transmission, the sixth action `TREAT`, campaign death/disease/
   collapse, `CampaignActor` on `E/F/H` and the symmetric environment actor
   (`ArenaEnvironment`) are ready (§2.3.1–2.3.5); persistent wounds are closed in
   the campaign (§2.3.4); intraday campaign actions are closed by A5; what remains are
   the environment's own long-term goals, then recalibration on
   campaign policies.
3. **Player management of BDI.** Closed in §2.9: directives with a term
   (`autonomy/intentions/beliefs/desires/work_queue`), the priority of an explicit
   order and return to autonomy after expiry. Hard value
   constraints and the formation/collapse of coalitions are closed in §2.14
   (`obligation` is closed in §2.10).
4. **Conversions, prices and entropy.** Closed in §2.12: price as `E`,
   additive losses/entropy, maintenance/waste/repair, scale by
   level and resistance, poverty valves, projections of money/information/
   political capital and nature's work.
5. **Logistic success formula.** Closed in §2.11: named
   predictors and coefficients, per-action overrides, binary outcome
   with recorded margin for calibration.
6. **Asymmetric relations.** Closed in §2.10: axes influence the reception of
   work (`relation_effect`, limit `0.20`), obligations are kept by
   `ObligationLedger`, node asymmetry is shown in the structure card.
7. **Migration of old scales.** Closed in §2.8: registry of projections, raw
   `F/E/H` alongside legacy names in the UI, snapshot version. Organizational
   scales (`power/cohesion/...`) remain legacy projections of the world.
8. **Real-time planner.** Closed in §2.5 as a hybrid:
   `SimulationClock` for the arena, daily boundary + slots and `IntentQueue` for
   the campaign, limited catch-up and queue persistence.
9. **Integration of layers.** Skills, characters and nature (§2.12) are closed;
   objects and their economy remain the next layer.
10. **Scale, log and auto-pause.** Closed in §2.13: three-level LOD,
    observable tick cost, markup/summary/compaction of the log,
    auto-pause on critical events of the day and persistence without
    desynchronization.
11. **Implementation plan.** Only after closing items 1–9.

## 9. What not to do now

- Do not add 4-2-1 as another layer on top of the current six statistics:
  the result will be two incompatible models.
- Do not introduce typed energy: the decision is one universal energy with
  losses and contextual conversion.
- Do not divide automata into three types: there are BDI and non-BDI; that is enough.
- Do not bolt "health" and "energy" onto the existing `standing` without
  deciding what health/energy are. Health is a separate `S` (§2.3.1),
  energy is the universal `E`; old scales remain projections.
- Do not give a BDI automaton "utility" from the current `_ai_score`: it is a rating
  of actions, not the automaton's goal.
- Do not make objects "bonuses": if an object is an automaton, it has inputs,
  outputs, handlers, state, force and energy.
- Do not leave the daily move and "31 days" as a goal: the target model is an infinite
  RTS with real time.
- Do not leave victory "by inertia": the decision to abandon objective victory
  has already been made.

---

## 10. Summary

4-2-1 defines a strong and compact ontology. It can unite society,
nature, characters, organizations and objects in one computational loop.
But it requires discipline: every scale must be explained as `F`, `E`,
`S`, `I`, `O`, `H` or `W`; every action — as work; every result —
as a consequence of context. One universal energy, BDI/non-BDI and real
time set the frame in which this discipline can be verified.

The main risk of the next step is to rush into implementation and get a beautiful
formula that does not answer the questions "what is energy", "what is
force", "what is work" and "why did this change the state". Therefore first
the questions of section 7 must be answered, and only then should code be designed.
