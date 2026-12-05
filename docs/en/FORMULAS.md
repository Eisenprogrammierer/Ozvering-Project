# Project formulas: simply and step by step

**Status:** a reference of the current formulas. It explains **what exactly the
code computes**, not just the target model. If a formula diverges from the code,
the code and tests are right; the document must be fixed.

**Verification date:** 2026-11-09.

**Related documents:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) —
navigator and canon; [`ALGORITHMS.md`](ALGORITHMS.md) — the exact tick order,
features and training; [`history/MODEL.md`](../history/MODEL.md) — legacy
`simulation.py`; [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) — the campaign
flow.

**How to read.** Each formula is supplied with:

- notation and units;
- verbal meaning ("what this actually means");
- a numeric example;
- a reference to the function in the code.

The default numbers come from the code and `configs/`. Content may override
them; then the value from the config applies, not the table in this document.

---

## 0. Notation and units

| Symbol | Meaning | Unit |
|---|---|---|
| `E` | universal energy; in the day-based world campaign — the action budget | points, `0..max_energy` |
| `F` | force/throughput/resistance; in the campaign `standing` | points or share `0..1` |
| `W` | work: `{amount, form, payload, duration}` | `amount` in `E` units |
| `H` | health | points, `0..100` |
| `sickness` | severity of sickness | share `0..1` |
| `wound` | severity of a persistent wound | share `0..1` |
| `p` | probability | share `0..1` |
| `t` | arena tick | second (base tick) |
| `day` | campaign day | world day |

`form` is the work channel (`force`, `info`), and **not** a separate kind of
energy. The same `E` in different channels produces different effects and
losses.

Three different times must not be confused:

- **arena** — a tick of `1` second, speeds `pause/1x/2x/4x/8x/16x`;
- **automaton campaign** — physical time `1:1`: `cycle_seconds = 86400`
  in `configs/campaigns/base/automata_defaults.json`; works run as processes
  with their own duration and occupy the executor's personal slot;
- **free mode** — the same physical day: `seconds_per_day = 86400`
  (`campaign/free_clock.py`).

---

## 1. Energy, work and losses

### 1.1. Work conversion

**Code:** `core41/model.py`, `conversion_efficiency()` and
`conversion_report()`.

Work does not arrive at the automaton as a whole. Part is lost on the way, part
dissipates inside the handler, and the remainder becomes a useful reserve.

```text
arrived = amount · efficiency
stored  = arrived · storage_share
loss    = amount − arrived
entropy = arrived − stored
waste   = loss + entropy
```

Balance check:

```text
loss + entropy + stored = amount
```

**What this means.** No conversion creates work out of thin air. If `100` was
sent and the channel efficiency is `0.55`, then `55` reached the handler; of
those `35%` (`19.25`) remained as a reserve, and `35.75` dissipated inside.
External losses — `45`, internal entropy — `35.75`, reserve — `19.25`; the sum
is `100` again.

Default efficiency (`core41/model.py`):

| Channel | `efficiency` |
|---|---|
| `force` | `0.55` |
| `info` | `0.75` |
| unknown | `0.55` |

**Code:** `campaign/economy.py`, `conversion_quote()` — the same formula plus a
`waste` field, and `price_for_effect()`, `conversion_chain()`.

### 1.2. Price of an effect and the chain

```text
price_for_effect(effect) = effect / efficiency
```

If an effect of `10` is needed through the `info` channel, one must pay
`10 / 0.75 = 13.33` units of `E`. A bad channel does not make work cheaper.

The chain `A → B → C` does not add efficiencies but multiplies them: each
subsequent step receives only the `arrived` of the previous one. Therefore three
conversions of `0.75` give not `0.75` but `0.75³ ≈ 0.42`.

### 1.3. Amount of work in the arena

**Code:** `core41/arena.py`, `work_amount()`, `_work_cost_factor()`,
`work_duration()`.

```text
cost_factor  = 0.60 if form == "info", otherwise 1.00
energy_budget = E / cost_factor
nominal       = fraction · max_energy
force_budget  = F · duration · FORCE_WORK_RATIO
amount        = min(energy_budget, nominal, force_budget)
cost          = amount · cost_factor
```

`FORCE_WORK_RATIO = 1.0`. `fraction` is the action share (`0.3` or `0.7` for a
strike). `duration` is the work duration.

**What this means.**

- `E` pays for the work;
- `F` limits how much work can be carried out per tick at all
  (throughput);
- `fraction` sets the scale of the intent;
- `info` reconnaissance is cheaper (`0.60`) but deals no direct damage.

**Duration:**

```text
duration = 2 if form == "force" and fraction >= 0.7
duration = 1 otherwise
```

A strong strike of `0.7` is a two-tick preparation: the first tick is spent on
charging, the second — on the strike. The preparation is visible to the opponent.

**Example.** `E = 100`, `max_energy = 100`, `F = 100`, `fraction = 0.7`,
`force`. Then `energy_budget = 100`, `nominal = 70`,
`force_budget = 100 · 2 · 1 = 200`; `amount = 70`, `cost = 70`.

### 1.4. Rest and treatment

**Code:** `core41/arena.py`, `_rest_effect()` and `_prepare_action()`.

```text
REST:  E += 14.0  (up to max_energy)
       F += 0.6   (up to max_force)
       pressure *= 0.5
```

`REST` does not spend `E`; it restores `E`, `F` and a little health via
`tick_health(resting=True)`.

`TREAT`:

```text
spent = min(E, TREAT_ENERGY_FRACTION · max_energy)
TREAT_ENERGY_FRACTION = 0.10
sickness -= SICKNESS_TREAT_RATE · care / max(0.25, illness)
wound    -= WOUND_TREAT_RATE    · care
```

`TREAT` is offered only when there is something to treat (`sickness > 0` or
`wound > 0`).

---

## 2. Probability of success

### 2.1. Core logistics

**Code:** `core41/model.py`, `success_probability()`.

```text
p = sigmoid(
      intercept
    + skill      · S · work_effectiveness · attack_effectiveness
    + authority  · A
    − resistance · R
    + open       · [is_open]
    + env        · env_bonus
    + intel      · weak_point
    − amount     · min(1, W / max_F)
)
```

`S` is the attacker's skill in the work channel, `A` — powers, `R` — the
defender's resistance, `W` — work amount, `weak_point ∈ [0,1]` — a fresh
vulnerability found by reconnaissance.

```text
sigmoid(x) = 1 / (1 + e^(−x))
```

Default coefficients (`DEFAULT_SUCCESS_COEFFICIENTS`):

| Key | Value | Meaning |
|---|---|---|
| `intercept` | `−0.4` | base threshold |
| `skill` | `2.2` | skill, work effectiveness, health |
| `authority` | `1.3` | powers/office |
| `resistance` | `1.8` | target resistance (subtracted) |
| `open` | `0.9` | target is open |
| `env` | `1.0` | environment bonus |
| `intel` | `0.8` | fresh weak point |
| `amount` | `0.5` | penalty for large work (subtracted) |

The `skill` formula:

```text
skill_term = S · work_effectiveness · attack_effectiveness
```

where

```text
work_effectiveness = max(
    SICKNESS_WORK_FLOOR · WOUND_WORK_FLOOR,
    max(SICKNESS_WORK_FLOOR, 1 − 0.60 · sickness)
    · max(WOUND_WORK_FLOOR,   1 − 0.70 · wound)
)

attack_effectiveness = 0.50 + 0.50 · (H / max_H)
```

`SICKNESS_WORK_FLOOR = 0.40`, `WOUND_WORK_FLOOR = 0.30`. Health never lowers the
attack multiplier below `0.50`: a living fighter is weaker but not helpless.

**Example.** `S = 0.6`, `A = 0.2`, `R = 0.5`, `force` work of `30` with
`max_F = 100`, all multipliers equal to `1`, `is_open = 0`, `env = intel = 0`:

```text
logit = −0.4 + 2.2·0.6 + 1.3·0.2 − 1.8·0.5 − 0.5·0.30
      = −0.4 + 1.32 + 0.26 − 0.90 − 0.15 = 0.13
p = sigmoid(0.13) ≈ 0.532
```

**Content override.** An action may pass
`success.coefficients`/`success_coefficients`
(`campaign/success.py`, `resolve_success_coefficients()`). Unknown keys are
ignored, values are clamped to `[−10, 10]`, missing ones are taken by default.
Therefore old content preserves the previous calibration.

### 2.2. Mixing with the authored chance in the campaign

**Code:** `campaign/actor.py`, `campaign_success_chance()`.

A campaign action has an authored `base` (usually `0.6`) and goes through the
same core logistics:

```text
core    = success_probability(...)
chance  = clamp(base + CAMPAIGN_CORE_CHANCE_WEIGHT · (core − 0.5), 0.05, 0.95)
CAMPAIGN_CORE_CHANCE_WEIGHT = 0.30
```

**What this means.** The core does not replace the authored intent but shifts it
by no more than `±0.15` (because `0.30 · (core − 0.5)` with `core ∈ [0,1]` gives
`[−0.15, +0.15]`). At the same time `F`, skill, sickness and the target's
resistance still enter the roll.

**Example.** `base = 0.6`, `core = 0.9`:
`chance = 0.6 + 0.30·0.4 = 0.72`. With `core = 0.1`:
`chance = 0.6 − 0.30·0.4 = 0.48`.

### 2.3. Relations as a chance shift

**Code:** `campaign/relations.py`, `relation_effect()`.

```text
shift = Σ (weight_axis · clamp(axis, −1, 1))
shift = clamp(shift, −0.20, 0.20)
```

The axes **of the target toward the actor** are taken, i.e. `R_target→actor`.
Default weights (a world may override them with the
`relation_effect_weights` block, and the limit with `relation_effect_limit`):

| Axis | `force` | `info` |
|---|---|---|
| `affinity` | `0.02` | `0.06` |
| `trust` | `−0.02` | `0.14` |
| `fear` | `0.10` | `−0.04` |
| `respect` | `0.08` | `0.04` |

For new forms (`contact`, `care`, `ritual`, `law`, `education`,
`personal_care` and others) the weights are defined by world data; the axes
`romance`, `family`, `ritual`, `vassalage` enter the same calculation if
declared in `relation_axes`.

**What this means.** Force reaches the one who fears or respects; information
reaches the one who trusts and is well-disposed. The limit of `0.20` prevents
relations from replacing `F/E`, skill and resistance: this is a shift, not a
second budget.

### 2.4. The roll and the margin

The outcome is binary: `roll < chance` — success. But the result carries
`chance`, `roll` and `margin = chance − roll` for calibration. `margin` does not
change the outcome; it is needed for analytics.

---

## 3. Damage, health, sickness, wound

### 3.1. Damage and overflow into health

**Code:** `core41/model.py`, `apply_force_damage()`.

```text
absorbed = min(F, damage)
F'       = max(0, F − absorbed)
overflow = max(0, damage − absorbed)

health_damage = overflow
              · HEALTH_DAMAGE_RATIO
              · health_damage_multiplier
              · (1 + WOUND_DAMAGE_BONUS · wound)
```

```text
health_damage_multiplier = aging · illness · (1 + SICKNESS_DAMAGE_BONUS · sickness)
HEALTH_DAMAGE_RATIO = 0.25
SICKNESS_DAMAGE_BONUS = 0.50
WOUND_DAMAGE_BONUS = 0.25
```

**What this means.** First damage eats `F`. Only the remainder after `F = 0`
goes into health, and even then only a quarter of it (plus corrections for age,
sickness and wound). Therefore zeroed force is not death yet: the character can
rest and recover.

**Example.** `F = 20`, damage `40`, multipliers `1`, no wound.
`absorbed = 20`, `overflow = 20`, `health_damage = 20 · 0.25 = 5`.
Health drops by `5`, `F` becomes `0`.

### 3.2. Health tick

**Code:** `core41/model.py`, `tick_health(resting=...)`.

```text
if E <= 0:        H −= HEALTH_STARVE_DECAY · health_decay_multiplier
else if REST:     H += HEALTH_REST_REGEN · health_regen_multiplier
                        · max(0.25, 1 − WOUND_REGEN_PENALTY · wound)

health_decay_multiplier = aging · illness · stress
health_regen_multiplier = care / max(0.25, illness)
```

Constants: `HEALTH_STARVE_DECAY = 0.20`, `HEALTH_REST_REGEN = 0.78`,
`WOUND_REGEN_PENALTY = 0.50`. All multipliers are clamped to `[0, 10]`.

**Order matters.** First the expenditure/restoration from `E`, then direct
damage from the wound and sickness, then their progress/treatment. The total is
clamped to `[0, max_health]`.

### 3.3. Sickness

**Code:** `core41/model.py`, the `sickness` field, `infect()`, `treat()` and
`tick_health()`.

```text
without rest:  sickness += SICKNESS_PROGRESS · health_decay_multiplier
with rest:     sickness −= SICKNESS_REST_RECOVERY · care / max(0.25, illness)
damage:        H −= SICKNESS_HEALTH_DECAY · sickness · aging
```

Constants: `SICKNESS_PROGRESS = 0.004`, `SICKNESS_REST_RECOVERY = 0.01`,
`SICKNESS_HEALTH_DECAY = 1.5`.

`treat(amount)` removes sickness:

```text
sickness −= amount · care / max(0.25, illness)
```

`illness` and `sickness` do not double the damage: `illness` sets the
sensitivity of the process and the overall damage, while `sickness` is the
current severity.

### 3.4. Wound

**Code:** `core41/model.py`, the `wound` field, `injure()`, `treat_wound()` and
`tick_health()`.

```text
without rest:  wound += WOUND_PROGRESS · health_decay_multiplier
with rest:     wound −= WOUND_REST_RECOVERY · care / max(0.25, illness)
damage:        H −= WOUND_HEALTH_DECAY · wound · aging
hit:           wound = max(wound, WOUND_HIT_SEVERITY · health_damage / max_health)
```

Constants: `WOUND_PROGRESS = 0.002`, `WOUND_REST_RECOVERY = 0.012`,
`WOUND_HEALTH_DECAY = 0.60`, `WOUND_HIT_SEVERITY = 0.30`.

A wound differs from sickness: it deals direct daily/tick damage and a penalty
to recovery, but does not "accelerate" by itself as fast as sickness.

### 3.5. Sickness transmission

**Code:** `core41/model.py`, `transmit_sickness()`; campaign —
`campaign/world.py`, `_spread_contagion()`.

Arena (after a successful `force` contact):

```text
transmission chance   = CONTAGION_CHANCE · sickness_source
transmission severity = CONTAGION_SEVERITY · sickness_source
```

`CONTAGION_CHANCE = 0.35`, `CONTAGION_SEVERITY = 0.50`. `info`, a dead recipient
and an already maximal sickness give no transmission.

Campaign (contact in one node):

```text
chance   = CAMPAIGN_CONTAGION_CHANCE · sickness_source
increase = CAMPAIGN_CONTAGION_SEVERITY · sickness_source
```

`CAMPAIGN_CONTAGION_CHANCE = 0.30`, `CAMPAIGN_CONTAGION_SEVERITY = 0.35`.

### 3.6. Work and health

```text
work_effectiveness = max(
    SICKNESS_WORK_FLOOR · WOUND_WORK_FLOOR,
    max(SICKNESS_WORK_FLOOR, 1 − 0.60·sickness)
    · max(WOUND_WORK_FLOOR,   1 − 0.70·wound)
)
```

Sickness and a wound reduce work success but **do not** change the stored skill
and the `E` cost. That is, they hit the result, not the price.

---

## 4. Pressure and capture

### 4.1. Pressure

**Code:** `core41/model.py` (the `pressure`, `is_open`,
`decay_pressure` properties) and `core41/arena.py` (`resolve_work`).

```text
per force work: pressure += amount · PRESSURE_PER_WORK
per info work:  pressure += amount · INFO_PRESSURE_PER_WORK
pressure = min(PRESSURE_MAX, pressure)
per tick:       pressure *= PRESSURE_DECAY
openness:       is_open = pressure >= OPEN_PRESSURE
```

`PRESSURE_PER_WORK = 0.30`, `INFO_PRESSURE_PER_WORK = 0.50`,
`PRESSURE_MAX = 30.0`, `PRESSURE_DECAY = 0.82`, `OPEN_PRESSURE = 8.0`.
`info` reconnaissance presses harder but deals no direct damage.

### 4.2. Capture

**Code:** `core41/arena.py`, `_resolve_capture()` / `check_capture()`.

Domination grows while one side simultaneously:

```text
E_side >= CAPTURE_RATIO · E_opponent   (CAPTURE_RATIO = 1.5)
F_side >  F_opponent
```

Otherwise the domination counter resets to `0`. At
`dom >= CAPTURE_STREAK` (`36` ticks) a capture occurs:

```text
severity = 2.0 if the target is open (in_open), otherwise 1.0
cap = int(F_target · min(CAPTURE_FRAC · severity, 0.5))
F_target -= cap, but not below 1.0
F_winner += cap · 0.20
```

`CAPTURE_FRAC = 0.10`. Capture is not death: it removes force and turns the
victory into the match outcome. The step limit is truncation, not victory.

---

## 5. Arena reward

**Code:** `core41/arena.py`, `reward_delta()` and `terminal_reward()`.

Reward profiles: `legacy`, `advantage`, `advantage_cost`. By default —
`advantage_cost`.

`advantage`:

```text
reward = loss_opponent(F) + loss_opponent(H)
       − loss_self(F)     − loss_self(H)
       + 1.0 · max(0, sickness_before_self − sickness_self)
       + 0.5 · max(0, sickness_opponent − sickness_before_opponent)
       + wound_term
```

where

```text
loss(x_before, x_now, x_max) = max(0, x_before − x_now) / max(1, x_max)
wound_term = 0.8 · (wound_before_self − wound_self)
           + 0.4 · (wound_opponent − wound_before_opponent)
```

`advantage_cost` additionally subtracts the price of spent energy:

```text
− 0.10 · max(0, E_before_self − E_self) / max(1, E_max)
```

**What this means.** Restoration of `E/F/H` is not paid for as a "reward": only
losses are counted. Otherwise the policy would learn to rest endlessly.
`advantage_cost` adds the real price of every spent `E`.

Terminal bonus:

```text
victory = +1.0, defeat = −1.0, draw/truncation = 0.0
```

`legacy` preserves the old formula (including positive gains and the
`REWARD_ENERGY_COST = 0.6` penalty) for reproducing old runs.

---

## 6. Campaign: day and organization

### 6.1. Daily income of an office

**Code:** `campaign/world.py`, `_apply_daily_income()`.

```text
influence += CAMPAIGN_INFLUENCE_INCOME + CAMPAIGN_INFLUENCE_PER_AUTHORITY · authority
favor     += CAMPAIGN_FAVOR_INCOME     + CAMPAIGN_FAVOR_PER_STANDING      · standing
```

`CAMPAIGN_INFLUENCE_INCOME = 0.04`, `CAMPAIGN_INFLUENCE_PER_AUTHORITY = 0.21`,
`CAMPAIGN_FAVOR_INCOME = 0.03`, `CAMPAIGN_FAVOR_PER_STANDING = 0.20`.
Income flows only while the hero is alive and holds an office.

Influence and connections are a political projection, not a second action
budget: the budget remains `E`.

### 6.2. Organization drift

**Code:** `campaign/world.py`, `_apply_organizational_drift()`.

Computed per day if `organizational_drift` is enabled:

```text
d_cohesion = 0
d_power    = 0

if legitimacy <= 0.02:            # crisis
    d_cohesion -= 0.020; d_power -= 0.010
else if legitimacy <= 0.08:       # tension
    d_cohesion -= 0.010; d_power -= 0.005

if wealth <= 0.10:                # poverty
    d_cohesion -= 0.010

if legitimacy >= 0.45
   and wealth > 0.10
   and power > collapse_min_power
   and cohesion > collapse_min_cohesion:
    d_cohesion += 0.005; d_power += 0.005

cohesion += d_cohesion · scale
power    += d_power    · scale
```

`scale` is `organizational_drift_scale` (a calibration multiplier, `1` by
default). Drift does not cancel the collapse thresholds: it only brings them
closer or pushes them away, turning collapse into a process.

### 6.3. Legitimacy recovery

**Code:** `campaign/world.py`, `_apply_legitimacy_recovery()`.

```text
if the hero is attached and alive
   and power > collapse_min_power
   and cohesion > collapse_min_cohesion:
    legitimacy += LEGITIMACY_RECOVERY   # 0.02
```

Below the collapse threshold the organization does not "heal itself".

### 6.4. Collapse and role change

**Code:** `campaign/world.py`, `_check_dismissal()`.

Collapse:

```text
power <= 0.05  OR  cohesion <= 0.05  for COLLAPSE_GRACE_DAYS = 2 days in a row
→ lose (the organization collapsed)

power <= 0 AND cohesion <= 0 → lose immediately
```

Role change (not a defeat):

```text
standing <= 0.05  OR  legitimacy <= 0.08
and at least ROLE_CHANGE_COOLDOWN_DAYS = 5 days have passed since the last change
→ another role in the same structure or outside service
```

Loss of office without a replacement ends the episode with a neutral outcome
rather than leaving the player with a single `END_DAY`.

### 6.5. Action chance

**Code:** `campaign/world.py`, `_action_chance()`; `campaign/actor.py`,
`campaign_success_chance()`; `campaign/success.py`.

```text
base   = success.chance (default 0.6)
base  += relation_effect(R_target→actor, form)
core   = success_probability(attacker, defender, work, is_open)
chance = clamp(base + 0.30·(core − 0.5), 0.05, 0.95)
```

`amount = 0` for a campaign roll: the amount of work is not modelled here the
way it is in the arena. Relations do not replace `F/E` and resistance but shift
the authored chance before the core mixing.

### 6.6. Skills from practice

**Code:** `campaign/world.py`, `execute()`.

```text
success:  skill += CAMPAIGN_SKILL_GAIN          # 0.03
failure:  skill += CAMPAIGN_SKILL_FAILURE_GAIN  # 0.01
skill = min(CAMPAIGN_SKILL_CAP, skill)          # 0.90
```

The gain goes into the skill of the target's domain (or the action's domain).
`aptitudes` and the available items are recomputed, so the profile can grow to
the requirements of a higher office.

---

## 7. Campaign: the economy of one energy

**Code:** `campaign/economy.py`.

### 7.1. Price and effect with scale

```text
scaled_cost(base) = base · (1
    + w_level      · level
    + w_force      · force
    + w_resistance · resistance
    + w_domain     · max(0, domain_factor − 1))
```

All weights are `0` by default, so without content the price does not grow by
itself.

```text
scaled_effect(base_effect) = base_effect
    · clamp(delivered / amount)
    · (1 − min(max_suppression, w_resistance · resistance))
```

`max_suppression = 0.90`: resistance suppresses the effect but does not nullify
any action.

### 7.2. Maintenance and repair

```text
maintenance = base + per_level·level + per_force·force + per_wound·wound
```

By default all weights are `0`: maintenance is an explicit sink that content
enables, not a hidden tax.

```text
repair_energy = wound · 20.0 + health_missing · 0.50
```

Repair is a separate expense of `E` and time, not free recovery.

### 7.3. Poverty and valves

```text
energy_ratio = E / max_energy
strained    = energy_ratio <= POVERTY_ENERGY_RATIO   # 0.25
exhausted   = actions_left <= 0
needs_relief = strained or exhausted
```

The valves do not make an action free: each transfers the price into time,
relations or debt.

**Rest** (spends the remaining actions):

```text
health_gain = min(max_H − H, 6.0 · actions · (1 − 0.5·wound))
force_gain  = 0.04 · actions
wound_gain  = min(wound, 0.02 · actions)
```

**Help** (`trust >= 0.20` required):

```text
capacity   = money_to_energy(wealth · 0.50)
obligation = clamp(amount / max_energy · 0.75, 0.01, 1.0)
```

**Credit**:

```text
capacity   = money_to_energy(wealth · 0.75)
obligation = clamp(amount / max_energy · (1 + 0.10), 0.01, 1.0)
```

The credit term is `CREDIT_DAYS = 7`.

### 7.4. Exchange of money and energy

```text
money → energy:  result = wealth · max_energy · MARKET_BUY_EFFICIENCY   # 0.60
energy → money:  result = energy / max_energy · MARKET_SELL_EFFICIENCY  # 0.75
```

There is no direct exchange of `influence`/`favor`/`evidence` with `E`: these are
rights, obligations and signals. They change the price, success or relations,
but do not turn into energy by themselves.

### 7.5. Work of nature

**Code:** `campaign/economy.py`, `nature_yield()`.

```text
potential  = max_work · season · (1 + 0.50·fertility)
labor_work = labor · max_work · 0.50
damage     = damage · max_work
work       = max(0, potential + labor_work − damage)
```

Then `work` passes through the usual `force` conversion with efficiency
`NATURE_EFFICIENCY = 0.65`. The share `NATURE_WEALTH_SHARE = 1.0` of
`arrived / max_work` is returned to the treasury; this is at the rate "work →
money", not a second kind of energy.

---

## 8. Campaign: coalitions and autonomy

### 8.1. Pair strength

**Code:** `campaign/coalitions.py`, `pair_score()`.

```text
left  = average(axes R_a→b)
right = average(axes R_b→a)
pair  = clamp(0.5·(left + right)
              + 0.06·min(obligations, 3)
              − 0.08·min(overdue, 3), 0, 1)
```

`obligation_bonus = 0.06`, `overdue_penalty = 0.08`, formation threshold
`form_threshold = 0.35`, decay threshold `decay_threshold = 0.15`. A link forms
after `form_days = 2` days above the threshold and dissolves after
`decay_days = 3` days below the threshold or the departure of a participant. An
overdue obligation gives no bonus and subtracts the penalty until the debt is
closed.

### 8.2. Autonomous contacts

**Code:** `campaign/world.py`, `_autonomy_intent()`.

```text
affinity <= −0.2                          → reconcile   (priority 1)
affinity >= 0 and trust >= 0.35           → rapprochement
otherwise                                 → probe
```

The outcome is rolled by the shared `campaign_success_chance` with
`AUTONOMY_BASE_CHANCE = 0.6`, form `info`, defender — the structure. Success
gives `+0.02/+0.01` to the axes, failure — a mirror image half as strong. The
contact is cancelled if by the moment of execution `affinity > 0.8`.

### 8.3. AI action score

**Code:** `campaign/world.py`, `_ai_base()` and `_ai_score()`.

```text
base = Σ interests[key] · action.ai_weight[key]
       (if there are no weights: base = 0.2)
base -= 0.10 · Σ cost.node[key]
       and another −0.3 for each cost.node[key] when stats[key] < 0.2

score = base
      + 0.15 · relations[target]
      + 0.05 if polity(target) == polity(node)
      + 0.20 · deterministic_roll(...)
      + strategy_bonus
      + coalition_bonus
```

`deterministic_roll` is not randomness at play time but a reproducible number
from the `seed` and a token (`_roll`). Therefore the same `seed` gives the same
AI move.

---

## 9. Campaign: environment reward

**Code:** `campaign/env.py`, `campaign_reward()` and
`terminal_campaign_reward()`.

```text
reward = 0.5 · (standing_after − standing_before)
       + 0.5 · 0.5 · ((power+cohesion)_after − (power+cohesion)_before)
       + 1.0 · (health_after − health_before) / 100
       − 1.0 · (sickness_after − sickness_before) / 1
       − 0.8 · (wound_after − wound_before) / 1
       + 0.10 if the action succeeded
       + outcome_delta
```

Terminal bonus: `win = +1.0`, `lose = −1.0`, `neutral = 0.0`.
Truncation of the horizon (`truncated`) is a draw (`winner = None`), not a
defeat.

---

## 10. Time

### 10.1. Arena

**Code:** `core41/clock.py`.

```text
BASE_TICK_SECONDS = 1.0
SPEEDS = (pause, 1x, 2x, 4x, 8x, 16x)
advance(dt) returns the number of whole ticks
MAX_CATCHUP_TICKS = 64  (extra ticks are discarded into dropped_ticks)
```

`1x` is one physical second per tick. Acceleration changes the number of ticks
per real second, but not the duration of the tick itself. Therefore "slowing
down" the game means reducing the dynamics, not stretching physical time.

### 10.2. Automaton campaign

**Code:** `configs/campaigns/base/automata_defaults.json`.

```text
cycle_seconds = 86400
ai_interval_seconds = 43200
organization_interval_seconds = 86400
character_slots = 1           # default; a post may set more
works_per_tick = 1            # limit of new AI works per tick
speeds = [1, 2, 4, 8, 16, 32]
```

Physical time `1:1`: the cycle is a day, the automata respond once every 12
hours, the organization tick — once per day. A work does not spend "side
actions": it occupies the executor's personal slot for the duration of the
process and applies its effect on completion. `E` in the automaton campaign is
an ordinary faction/character asset, not a turn budget.

### 10.3. Derived faction assets

**Code:** `campaign/faction_state.py`; **data:** `faction_state` in
`configs/campaigns/base/automata_defaults.json`.

The assets `legitimacy`, `cohesion`, `supply`, `fear`, `morale`, `influence`,
`energy` are not stored separately. Each is computed as a weighted projection of
the metrics of characters, organs, the organization and the context:

```text
metric_m ∈ [0, 1]                         # each metric is normalized
asset    = clamp( Σ w_m · metric_m / Σ |w_m|, 0, 1 )
```

Metrics are set by JSON strings:

```text
characters.mean:<key>   characters.max:<key>   characters.min:<key>
organs.mean             organs.kind:<kind>
network.density         network.degree
organization.<key>      context.<key>
```

Context is a short-lived impulse, not a scale: internally it is stored in
`context_min … context_max` (`-10 … 10`) with a neutral `0.5`, so a compatible
record can realize the target asset value; externally the asset is always
clamped to `0..1`. Decay — `context_decay` (`0.08`) per tick, starting base —
`baseline_context`/`baseline_assets`.

Drivers (`faction_state.drivers`) solve the inverse problem: a change in an
asset is decomposed into a need, trait, condition, morale, character `force` or
`energy`, the integrity of an organ of the required `kind` and the context with
the `driver_gain` coefficient (`0.8`). Therefore `assets[key] = value` does not
create a second source of truth: the next tick recomputes the asset by the
formula.

### 10.4. Day of the day-based world

**Code:** `campaign/clock.py`.

```text
SECONDS_PER_DAY = 86400.0
MAX_CATCHUP_DAYS = 7
```

Physical day: at `1x` one world day equals one real day. Catch-up is limited to
a week.

---

## 11. Archived core of the warfare duel

**Code:** `experiments/simulation.py`, `p_success()`. The modules
`warfare_support.py`/`warfare.py` have been removed from the tree; the formula
below is the historical specification of the archived engine.

The old duel canon uses a different formula:

```text
mass    = min(att_work, MAX_WORK) / max(dfn_work, 1)
penalty = K_TYPE if the counter-type matched, otherwise 0
logit   = K_MASS · ln(mass) − penalty
p       = P_BASE / (1 + e^(−logit))
```

This is **not** the active game flow of the arena: the full legacy engine with
`RLAgent` lies archived in `experiments/simulation.py`. The active scene `view/`
uses `core41`; there is no separate arena client any more.

---

## 12. Summary table of constants

### Core (`core41/model.py`)

| Constant | Value |
|---|---|
| `HEALTH_MAX` | `100` |
| `HEALTH_CRITICAL` | `25` |
| `HEALTH_REST_REGEN` | `0.78` |
| `HEALTH_STARVE_DECAY` | `0.20` |
| `HEALTH_DAMAGE_RATIO` | `0.25` |
| `HEALTH_ATTACK_FLOOR` | `0.50` |
| `SICKNESS_MAX` | `1.0` |
| `SICKNESS_CRITICAL` | `0.75` |
| `SICKNESS_HEALTH_DECAY` | `1.5` |
| `SICKNESS_DAMAGE_BONUS` | `0.50` |
| `SICKNESS_PROGRESS` | `0.004` |
| `SICKNESS_REST_RECOVERY` | `0.01` |
| `SICKNESS_TREAT_RATE` | `0.08` |
| `TREAT_ENERGY_FRACTION` | `0.10` |
| `CONTAGION_CHANCE` | `0.35` |
| `CONTAGION_SEVERITY` | `0.50` |
| `SICKNESS_WORK_PENALTY` | `0.60` |
| `SICKNESS_WORK_FLOOR` | `0.40` |
| `WOUND_WORK_PENALTY` | `0.70` |
| `WOUND_WORK_FLOOR` | `0.30` |
| `WOUND_PROGRESS` | `0.002` |
| `WOUND_MAX` | `1.0` |
| `WOUND_HEALTH_DECAY` | `0.60` |
| `WOUND_REST_RECOVERY` | `0.012` |
| `WOUND_TREAT_RATE` | `0.10` |
| `WOUND_REGEN_PENALTY` | `0.50` |
| `WOUND_DAMAGE_BONUS` | `0.25` |
| `ENERGY_STORAGE_SHARE` | `0.35` |

### Arena and pressure (`core41/arena.py`, `core41/model.py`)

`PRESSURE_DECAY` and `OPEN_PRESSURE` are defined in `core41/model.py` and used by
the arena; the remaining rows are from `core41/arena.py`.

| Constant | Value |
|---|---|
| `FORCE_WORK_RATIO` | `1.0` |
| `INFO_COST_FACTOR` | `0.60` |
| `CHARGE_DAMAGE_BONUS` | `0.20` |
| `INFO_PRESSURE_PER_WORK` | `0.50` |
| `PRESSURE_MAX` | `30.0` |
| `CAPTURE_RATIO` | `1.5` |
| `CAPTURE_STREAK` | `36` |
| `CAPTURE_FRAC` | `0.10` |
| `OPEN_PRESSURE` | `8.0` |
| `PRESSURE_DECAY` | `0.82` |
| `PRESSURE_PER_WORK` | `0.30` |
| `REST_REGEN` | `14.0` |
| `REST_FORCE` | `0.60` |

### Campaign (`campaign/world.py`, `campaign/economy.py`)

| Constant | Value |
|---|---|
| `CAMPAIGN_HEALTH_REGEN` | `1.0` |
| `CAMPAIGN_SICKNESS_PROGRESS` | `0.01` |
| `CAMPAIGN_SICKNESS_HEALTH_DECAY` | `6.0` |
| `CAMPAIGN_WOUND_HEALTH_DECAY` | `4.0` |
| `CAMPAIGN_CONTAGION_CHANCE` | `0.30` |
| `CAMPAIGN_CONTAGION_SEVERITY` | `0.35` |
| `CAMPAIGN_SKILL_GAIN` | `0.03` |
| `CAMPAIGN_SKILL_FAILURE_GAIN` | `0.01` |
| `CAMPAIGN_SKILL_CAP` | `0.90` |
| `COLLAPSE_POWER` / `COLLAPSE_COHESION` | `0.05` |
| `COLLAPSE_GRACE_DAYS` | `2` |
| `COLLAPSE_LEGITIMACY` | `0.02` |
| `DISMISSAL_STANDING` | `0.05` |
| `DISMISSAL_LEGITIMACY` | `0.08` |
| `ROLE_CHANGE_COOLDOWN_DAYS` | `5` |
| `LEGITIMACY_RECOVERY` | `0.02` |
| `MARKET_BUY_EFFICIENCY` | `0.60` |
| `MARKET_SELL_EFFICIENCY` | `0.75` |
| `CREDIT_INTEREST` | `0.10` |
| `CREDIT_DAYS` | `7` |
| `POVERTY_ENERGY_RATIO` | `0.25` |

### Checkpoints and features

| Parameter | Value |
|---|---|
| `CHECKPOINT_VERSION` | `3` |
| `DUEL_CHECKPOINT_VERSION` | `5` |
| arena features of `bdi`/`qtable`/`mlp` | `22` |
| features of `duel-mlp` | `30` |
| `SCHEMA_VERSION` of the world snapshot | `3` |

---

## 13. Where to change a formula

| What needs changing | Where to change |
|---|---|
| Channel efficiency | `core41/model.py`, `FORM_CONVERSION_EFFICIENCY` |
| Success coefficients | `DEFAULT_SUCCESS_COEFFICIENTS` or the action's `success.coefficients` |
| Health/sickness/wounds | `core41/model.py` (`HEALTH_*`, `SICKNESS_*`, `WOUND_*`) |
| Arena damage and capture | `core41/arena.py` |
| Arena reward | `core41/arena.py`, `REWARD_*` |
| Drift, collapse, income | `campaign/world.py` (`DECAY_*`, `COLLAPSE_*`, `CAMPAIGN_*_INCOME`) |
| Economy | `campaign/economy.py` |
| Coalitions | `campaign/coalitions.py`, the world's `coalitions` block |
| Relations | `campaign/relations.py` |
| Campaign reward | `campaign/env.py`, `CAMPAIGN_REWARD_*` |
| Automaton campaign pace | `configs/campaigns/base/automata_defaults.json` |
| Day of the day-based world | `campaign/clock.py`, `SECONDS_PER_DAY` |

**Rule.** If a formula defines the behaviour of the core, its constants live in
the core code; if it is world data (pace, prices, content thresholds) — in
`configs/`. The same number must not be duplicated in code and config without an
explicit override.
