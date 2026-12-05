# Simulation and agent algorithms

**Status:** an exact snapshot of the current implementation, not the target model.
**Date:** 2026-11-02
**Canon:** 4-2-1 does not change. The document describes what the code does
today, including known discrepancies and limitations.
**Related documents:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md),
[`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md),
[`AGENTS.md`](AGENTS.md), [`history/MODEL.md`](../history/MODEL.md),
[`FORMULAS.md`](FORMULAS.md) — a simple explanation of the same formulas with examples.

---

## 0. How to read this document

This is an engineering reference: formulas, tick order, features, hyperparameters
and checkpoints. If the document and the code disagree, the code wins; the
discrepancy must be fixed in a separate change. All constants below are the current
values from `core41/` and `agents/`.

The document answers three questions:

1. **What happens during one arena tick** — from observation to reward and
   weight update.
2. **What exactly Duel-MLP sees and optimizes** — 30 features, TD(0),
   target network, ε-schedule, opponent model.
3. **Where the current simulation is not yet realistic** — with the cause and a
   testable consequence, without proposals to change the canon.

---

## 1. The 4-2-1 canon in the current code

| Canon | Implementation | Where |
|---|---|---|
| Inputs `I` | `inputs=("force", "info")` | `Automaton.inputs` |
| Outputs `O` | `outputs=("force", "info")` | `Automaton.outputs` |
| Handlers `P` | `_force_handler` / `_info_handler` → `_receive_channel` | `core41/arena.py` |
| State `S` | `state["pressure"]`, health, sickness, wound | `Automaton` |
| Force `F` | `force`, target scale | `Automaton.force` |
| Energy `E` | one universal `energy` | `Automaton.energy` |
| Work `W` | `Work(amount, form, payload, duration)` | `core41/types.py` |

Additional scales (`health`, `sickness`, `wound`) are character states,
not a third energy. `Work.duration` is used as preparation: force
work with `fraction >= 0.7` takes two ticks, the first of which is `WAIT`.

Profiles set skill and authority:

| Profile | `skill(force)` | `skill(info)` | `authority` |
|---|---:|---:|---:|
| `CANON` | 0.60 | 0.40 | 0.00 |
| `ZEALOT` | 0.68 | 0.32 | 0.05 |
| `ORTHODOX` | 0.55 | 0.45 | 0.10 |

`skill(info) = 1 - skill(force)`: a profile is one scalar, not two independent
skills. This matches the canon "a profile is one processing channel".

---

## 2. Entities and state

### 2.1. `Automaton`

- `force`, `energy`, `max_force`, `max_energy`;
- `health`, `max_health`; death at `health <= 0`;
- `sickness ∈ [0, 1]`, `wound ∈ [0, 1]`;
- `skills` by form, `authority`;
- `state["pressure"]` — accumulated input pressure;
- derived:
  - `resistance(form) = min(1, 0.65·F/maxF + 0.35·E/maxE)`;
  - `is_open() = pressure >= OPEN_PRESSURE` (`8.0`);
  - `work_effectiveness()` — sickness and wound multiplier;
  - `health_*_multiplier()` — `aging/illness/stress/care` multipliers.

### 2.2. `ArenaAgent`

Facade over `Automaton` for the arena and UI:

- `actions()` returns legal actions;
- `observe(opponent)` builds an `Observation`;
- `choose_action()` calls the policy and remembers the observation/action;
- `learn()` builds a `Transition` and calls `policy.observe()`;
- `condition_state()` / `load_condition()` carry health, sickness and wound
  between matches.

`ArenaAgent.actions()`:

- `REST` — only if `needs_recovery()`: `E`, `F` or `H` are incomplete, or
  there is sickness/wound;
- `TREAT` — only if `sickness > 0` or `wound > 0`;
- four `WORK` — always (both forms, shares `0.3` and `0.7`).

### 2.3. `ArenaMatch`

Holds two `ArenaAgent`s, a shared `random.Random`, dominance counters,
history, events and an optional `ArenaEnvironment`.

### 2.4. `ArenaEnvironment`

The third actor: event schedule, seasons, asymmetry, accumulated pressure,
vulnerability window and its own economy with a goal. In detail — §8.

---

## 3. Tick order

### 3.1. `ArenaMatch.step_tick()`

The order is fixed and the same for play and training:

1. If the match is finished — exit.
2. Clear `events`.
3. Set `time` on the agents.
4. If the environment is enabled — read `env.public_state()` and write into the
   agents `_env_pressure` (strain), `_env_season`, `_env_window`. Otherwise —
   neutral values.
5. Take `rl_obs = rl.observe(ai)` and `ai_obs = ai.observe(rl)`.
6. Execute `env.tick(rl, ai)`: window, economy, exhaustion, respite,
   sickness, wound, support for the exhausted.
7. Choose the RL action: `rl.choose_action(ai)` — a **fresh** observation already
   after the environment tick.
8. Choose the AI action: `ai.choose_action(rl)`.
9. Take snapshots `(F, E, H, sickness, wound)` of both sides.
10. Resolve both actions **simultaneously** (`resolve_pair`): payment,
    rest/treatment/preparation and the strike are computed from the step 9
    snapshot; the effects are applied atomically.
11. `decay_pressure()` for both sides: `pressure *= 0.82`.
12. Update `Intel`: successful/failed reconnaissance reveals or refines
    hidden fields; without reconnaissance knowledge ages.
13. `time += 1`, `step += 1`.
14. Compute the per-step reward for both sides from the step 9 snapshots.
15. Check death and the step limit.
16. Check capture (`_check_capture`).
17. Award the terminal reward `±1.0` only for death/capture; at the
    limit and for an environment outcome there is no terminal.
18. If `auto_learn=True` — update both policies; in `Transition.info`
    the opponent's action is passed (`opponent_action`).
19. Form events, history, `rest_units`, `last_*`.

Key consequences:

- actions are chosen and resolved **simultaneously** from the snapshot at the
  start of the tick; the order of the sides gives no advantage;
- if a strike kills the opponent, their strike is still resolved in this tick;
- health enters the attack: `attack_effectiveness()` does not drop below
  `HEALTH_ATTACK_FLOOR = 0.50`;
- `F` limits work per tick: `work_amount()` is no more than
  `F * duration * FORCE_WORK_RATIO`;
- the environment changes `E/H` **after** the observations are taken in step 5,
  but in normal mode `choose_action()` re-reads the observation anew; in forced
  action mode (`ArenaEnv.step`), for training the **old** observation is kept;
- the step reward is computed only from the `resolve_pair` deltas; the effects
  of the environment schedule are not included;
- the environment `goal`/`collapse` are **background events** (`env_event`,
  `env_outcome`), not the match terminal: they do not change `finished`,
  `winner` or the reward.

### 3.2. `ArenaEnv.step()`

`ArenaEnv` creates `ArenaMatch(auto_learn=False)` and accepts actions
from the outside:

```text
reset() -> observation
step(action, opponent_action=None) ->
    (observation, reward, done, truncated, info)
```

- if `opponent_action` is not passed, the environment itself calls the opponent's
  policy with `explore=True`;
- `truncated=True` **only** at the step limit without death and capture; the
  environment outcome (`goal`/`collapse`) no longer truncates the episode;
- `info` contains `winner`, `events`, `step`, `time`, `rewards`,
  `rl_action`, `ai_action`, `env_outcome` (the last environment outcome),
  `env_event` (the outcome of the current tick or `None`) and `fog` (whether fog is on);
- `auto_learn=False` guarantees that the tick is not updated twice.

### 3.3. Training loop

`agents.train._play_episode()`:

1. `observation = env.reset(seed)`.
2. While not `done` and not `truncated`:
   - `policy.act(observation, legal_actions, explore=True)`;
   - `opponent.act(opponent_observation, legal_actions, explore=True)`;
   - `env.step(action, opponent_action)`;
   - `policy.observe(Transition(..., done=done and not truncated, info=info))`;
   - if self-play is enabled — the same for the opponent;
   - move to the next observation.

`self_play` here means **training both sides**, not shared weights:
`policy` and `opponent` are different instances. By default the opponent is
`bdi`, and it is updated too.

### 3.4. Live play and training differ

- In the library arena `ArenaMatch` is created with `auto_learn=True`: both
  policies are updated inside the tick.
- `ArenaMatch.learn()` passes the opponent's action through
  `Transition.info["opponent_action"]`, so `DuelMLP.opponent_model`
  is updated both in an interactive match and in training.
- `ArenaEnv` additionally passes `info["ai_action"]`/`rl_action`, but
  `DuelMLP` reads the common key `opponent_action`: it does not depend on the side.
- `DuelWorld`/`DuelEnv` remain a legacy slice: sequential resolution,
  without `Intel`, `duration` and the `F` limit.

---

## 4. Actions and mechanics

### 4.1. Action space

`CORE_ACTIONS` — six actions:

| Index | `kind` | `form` | `fraction` | `duration` | Meaning |
|---:|---|---|---:|---:|---|
| 0 | `REST` | `rest` | 0.0 | 1 | rest |
| 1 | `TREAT` | `care` | 0.10 | 1 | treatment |
| 2 | `WORK` | `force` | 0.3 | 1 | weak force work |
| 3 | `WORK` | `force` | 0.7 | 2 | strong force work (preparation) |
| 4 | `WORK` | `info` | 0.3 | 1 | weak reconnaissance |
| 5 | `WORK` | `info` | 0.7 | 1 | strong reconnaissance |

While preparation is underway, `ArenaAgent.actions()` returns only
`Action("WAIT", form="wait")`: this is not rest, but waiting for the completion
of already-paid work.

### 4.2. `REST`

```text
E += 14.0            (up to max_energy)
F += 0.6             (up to max_force)
pressure *= 0.5
tick_health(resting=True)
```

`tick_health(resting=True)` with `E > 0` gives `+0.78` health with the
`care/illness` multipliers and a wound penalty; sickness and wound during rest decrease by
`0.01` and `0.012` respectively (with the `care` multiplier).

### 4.3. `TREAT`

```text
amount = min(E, 0.10 * max_energy)
E -= amount
if sickness > 0: sickness -= 0.08 * care / max(0.25, illness)
if wound > 0:    wound    -= 0.10 * care
tick_health(resting=False)
```

`TREAT` gives no rest: health is not restored, but sickness/wound continue to
drain health. Treatment is useless if there is nothing to treat, so the
action is simply not offered.

### 4.4. `WORK`

The action is paid and resolved from the snapshot at the start of the tick:

```text
duration = max(action.duration, 2 if form=force and fraction>=0.7 else 1)
cost_factor = 0.60 for info, otherwise 1.0
amount = min(E / cost_factor, fraction * max_energy,
             F * duration * FORCE_WORK_RATIO)
if amount <= 0:
    pressure *= 0.5
    tick_health(resting=True)
    exit (this is NOT rest: E and F do not grow)
E -= amount * cost_factor
if duration > 1:
    pending = PendingWork(Work(amount, form, duration))
    charge event; the strike will resolve after duration-1 ticks
else:
    work = Work(amount, form, duration)
    resolve_work(snapshot_attacker, snapshot_target, work, rng)
```

`F` is throughput: at `F = 12` a `0.7` strike is limited to a volume of
`12`, even if `E` is enough for `70`. Preparation (`duration = 2`) is paid
immediately, but the strike lands on the next tick: all this time the agent sees only
`WAIT`, while the opponent sees `opponent_busy`/`opponent_pending_form`.

Success probability (logistic):

```text
p = sigmoid(
    -0.4
    + 2.2 * skill(form) * work_effectiveness() * attack_effectiveness()
    + 1.3 * authority
    - 1.8 * target.resistance(form)
    + 0.9 * [target open]
    + env_bonus
    + 0.80 * weak_point * [form = force]
    - 0.5 * min(1, amount / max(1, target.max_force))
)
```

`attack_effectiveness = 0.50 + 0.50 * H / H_max`: a wounded fighter strikes weaker,
but does not lose the ability to act entirely. `weak_point` is a fresh
vulnerability found by reconnaissance (`info`), it affects only `force`.

`env_bonus = 0.25` if the environment window is open, otherwise `0`. `work_effectiveness`
decreases with sickness and wound:

```text
sickness_factor = max(0.40, 1 - 0.60 * sickness)
wound_factor    = max(0.30, 1 - 0.70 * wound)
effectiveness   = max(0.40 * 0.30, sickness_factor * wound_factor)
```

Example for `CANON` at full `F=E=100`, without a window, work `0.7`:

```text
p = sigmoid(-0.4 + 1.32 - 1.8 - 0.35) = sigmoid(-1.23) ≈ 0.226
```

With the target's input open: `sigmoid(-0.33) ≈ 0.418`. With an exhausted target
(`resistance = 0.5`): `sigmoid(-0.33) ≈ 0.418` without a window and `≈ 0.725` with a window.
Success is the only random element; damage is deterministic.

### 4.4.1. `info` as reconnaissance

`info` deals no direct damage. The cost is `0.60 * amount`, pressure on the
target is `0.50 * amount` (stronger than force work `0.30 * amount`). On success:

```text
intel.reveal(target)   # exact E/H/sickness/wound, confidence = 1
weak_point = 1.0       # lives INTEL_WEAK_POINT_TICKS = 3 ticks
```

On failure the hidden fields are not revealed, but confidence grows by
`FOG_FAILURE_GAIN = 0.08`. A successful force strike on a fresh point receives
`INTEL_ATTACK_BONUS` to the logit and `INTEL_DAMAGE_BONUS` to damage, after which
the point is consumed.

### 4.5. Damage, health, wound, pressure, energy

On success:

```text
charge  = 1 + 0.20 * (duration - 1)
exploit = 1 + 0.25 * weak_point        # force only
force: damage = amount * (0.55 - 0.30 * resistance(form)) * charge
                * exploit
info:  damage = 0
```

`damage` is first absorbed by the target's `F`:

```text
absorbed = min(F_target, damage)
F_target -= absorbed
overflow = damage - absorbed
health_damage = overflow * 0.25
                * (aging * illness)
                * (1 + 0.5 * sickness)
                * (1 + 0.25 * wound)
H_target -= health_damage
```

A wound appears only from damage to health:

```text
wound_severity = min(1, 0.30 * health_damage / max_health)
target.injure(wound_severity)   # max(old, new)
```

Before damage is applied, **regardless of success**:

```text
target.E += 0.12 * amount          (up to max_energy)
target.pressure += rate * amount   (ceiling 30; rate = 0.30 force,
                                    0.50 info)
env.ingest(amount)                 (if the environment is enabled)
```

That is, any work attempt:

- feeds the target with energy;
- accumulates pressure in the target's input;
- accumulates pressure in the environment.

On success the attacker additionally receives:

```text
attacker.F += min(max_force - F, 0.20 * damage)
```

The target's pressure falls by `0.82` every tick. The opening threshold is `8.0`. One
work `0.3` adds `9.0`, so a single weak work already opens the target's input
on the next tick, if the pressure has not had time to fall.

### 4.6. Contagion

After a successful `force` work:

```text
chance   = 0.35 * sickness_source
severity = 0.50 * sickness_source
```

`info` does not transmit sickness. Neither does a dead target or a target with `sickness = 1`.

### 4.7. Capture

Capture is sustained dominance, not a one-off strike:

```text
dominates(A, B) ⇔ A.E >= 1.5 * B.E  and  A.F > B.F
```

The condition must hold for `CAPTURE_STREAK = 36` ticks in a row. On capture:

```text
cap = int(loser.F * min(0.10 * severity, 0.5))
severity = 2.0 if the loser is open, otherwise 1.0
loser.F -= cap
loser.rest_units -= cap / 10
winner.F += 0.20 * cap
```

A capture immediately ends the match with a victory (`winner = "RL"` or `"AI"`).

### 4.8. Death, limit, environment outcome

- death: `H <= 0`; if both are dead — `draw`;
- the `steps` limit is **truncation**: `winner = None`, `done=True`,
  `truncated=True`;
- the environment `goal`/`collapse` are **background state events**, not a match outcome:
  `finished`, `winner` and the reward do not change, the duel continues;
- capture is the only "instant" victory outcome besides death.

### 4.9. Reward

The reward is versioned by profile (`core41.arena.REWARD_PROFILES`). By
default `advantage_cost` is used; `legacy` is kept to reproduce
old runs and checkpoints.

**`advantage` / `advantage_cost` (default).** Only the opponent's real losses
are rewarded; restoring one's own `E/F/H` is not paid for:

```text
R =  loss(F_opp) / maxF_opp
   + loss(H_opp) / maxH_opp
   − loss(F_self) / maxF_self
   − loss(H_self) / maxH_self
   + 1.0 * (sickness_self decreased)
   + 0.5 * (sickness_opp increased)
   + 0.8 * (−Δwound_self)
   + 0.4 * (Δwound_opp)
   − 0.10 * spent(E_self) / maxE_self   # advantage_cost only
where loss(x) = max(0, x_before − x_now)
```

`advantage` is the same formula without the last term. The terminal
bonus is unchanged: `+1.0` for a win, `-1.0` for a loss, `0` for
a draw, the step limit and environment events.

**`legacy`.** The original mixture, which also paid for restoration, so
rest could "farm" the reward:

```text
R =  ΔF_self / maxF_self
   + (−ΔF_opp) / maxF_opp
   − 0.6 * (−ΔE_self) / maxE_self
   + ΔH_self / maxH_self
   + (−ΔH_opp) / maxH_opp
   + 1.0 * (−Δsickness_self)
   + 0.5 * (Δsickness_opp)
   + 0.8 * (−Δwound_self)
   + 0.4 * (Δwound_opp)
```

Consequences for the new profile:

- `REST` after full recovery gives `0`, not `+0.10` per tick;
- a strong strike `0.7` over 12 ticks gives `+0.15` (`advantage`) or `+0.04`
  (`advantage_cost`) instead of `−0.57` in `legacy`; a weak strike remains
  near zero or negative;
- the agent can lose from exhaustion: its own loss of `F/H` and
  spent energy are penalized, so an attack must pay off in damage;
- capture is still not part of the per-step reward: the force transfer on
  capture happens after `R` is computed, only the
  terminal `±1.0` is rewarded;
- environment effects (exhaustion/respite) are not included in `R`.

---

## 5. Observation and features

### 5.1. `Observation`

The arena gives the policy a **partial** state of the opponent (A9):

- `self_force`, `self_energy`, `self_max_*`;
- `opponent_force`, `opponent_energy`, `opponent_max_*`;
- `opponent_pressure`, `opponent_open`;
- `opponent_defense` — the form of the last action;
- `self_health/max`, `opponent_health/max`;
- `self_sickness`, `opponent_sickness`;
- `self_wound`, `opponent_wound`;
- `env_pressure` (strain), `env_season`, `env_window`;
- `time`, `forms`;
- `opponent_confidence`, `opponent_weak_point`;
- `self_busy`, `opponent_busy`, `opponent_pending_form`,
  `opponent_pending_fraction`.

With `fog=True` (default in the active arena) `opponent_energy`,
`opponent_health`, `opponent_sickness` and `opponent_wound` are not facts but
`Intel` estimates. Force, pressure, openness, defense and preparation remain
visible: this is the outward stance. `fog=False` is kept for the calibration arm
with exact knowledge.

### 5.2. Base vector: 22 features

`duel_features()`; used by `BDI`, `QTable`, `MLP` and the first 22 slots
of `DuelMLP`.

| № | Value | Meaning |
|---:|---|---|
| 1 | `1.0` | bias |
| 2 | `E_self / maxE_self` | own energy |
| 3 | `F_self / maxF_self` | own force |
| 4 | `E_opp / maxE_opp` | opponent's energy (estimate under fog) |
| 5 | `F_opp / maxF_opp` | opponent's force |
| 6 | `opponent_open` | opponent's input is open |
| 7 | `min(1, pressure_opp / 8)` | opponent's input pressure |
| 8 | `kind == REST` | rest |
| 9 | `kind == WORK` | work |
| 10 | `action.fraction` | work share |
| 11 | `form == force` | force form |
| 12 | `form == info` | information form |
| 13 | `(form, opponent_defense) in COUNTERS` | counter-form |
| 14 | `H_self / maxH_self` | own health |
| 15 | `H_opp / maxH_opp` | opponent's health (estimate under fog) |
| 16 | `sickness_self` | own sickness |
| 17 | `sickness_opp` | opponent's sickness (estimate under fog) |
| 18 | `kind == TREAT` | treatment |
| 19 | `action_feature_code(action)` | stable action code |
| 20 | `env_pressure` | proximity of an environment event |
| 21 | `env_season` | season multiplier |
| 22 | `env_window` | environment vulnerability window (0/1) |

`action_feature_code`: `REST=0.00`, `WAIT=0.02`, `TREAT=0.05`,
`force=0.10`, `info=0.15`, `END_DAY=0.20`, then campaign codes up to
`0.57`; unknown — `0.95`.

### 5.3. Duel-MLP extension: 30 features

`DuelMLPPolicy` adds eight slots to the base 22:

| № | Value |
|---:|---|
| 23 | `opponent_model.rest` |
| 24 | `opponent_model.treat` |
| 25 | `opponent_model.attack` |
| 26 | `opponent_model.force_share` |
| 27 | `opponent_confidence` |
| 28 | `opponent_weak_point` |
| 29 | `opponent_pending_form` code (0/0.25/0.5/1.0) |
| 30 | `opponent_pending_fraction` |

Statistics are clipped to `[0, 1]`. `OpponentModel` is updated **after**
the current vector is built, so the features do not contain the action that
has not yet been chosen. `WAIT` is not counted as an attack. Any v4 checkpoint
(26 features) is padded with zeros to 30; `DUEL_CHECKPOINT_VERSION = 5`.

### 5.4. Dead and dominated features

- **Slot 13 is always `0`**: `COUNTERS` contains `FIRE/EARTH/WATER`, while the arena
  forms are `force/info`; there is no intersection. The canon counter-cycle does not
  work in the arena.
- **The environment window feature** (`22`) is almost always `1` when the environment is enabled:
  accumulated pressure is measured in hundreds, and closing is by TTL/threshold.
- **Hidden fields under fog are less informative**: the opponent's `E/H/sickness/wound`
  are `Intel` estimates, not facts; their quality is set by confidence.

---

## 6. Policies

### 6.1. Baselines at a glance

| Policy | Capacity | Training |
|---|---|---|
| `RandomPolicy` | none | none |
| `BDIPolicy` | linear weights 22 | online TD gradient |
| `QTablePolicy` | table, key of 12 fields | tabular TD |
| `UtilityPolicy` | heuristic | none |
| `MLPPolicy` | 22 → 16 tanh → 1 | online TD(0), target network |
| `DuelMLPPolicy` | 30 → 24 tanh → 1 | online TD(0), target network |

`MLPPolicy` is the campaign/early slice; `DuelMLPPolicy` is the arena one. For
`DuelMLPPolicy` `supports_campaign = False`, so the live campaign autopilot must take
BDI, not try to read the arena observation.

### 6.2. Duel-MLP: architecture

```text
30 inputs → 24 tanh → 1 linear output
parameters: 30*24 + 24 + 24 + 1 = 769
```

- weight initialization: `uniform(-0.1, 0.1)`, biases `0`;
- `act()`: ε-greedy choice over legal actions; on a tie the
  first action in the `max()` order wins;
- `score()` and `target_score()` build the same feature vector, but
  compute with the main and target networks respectively.

### 6.3. Duel-MLP: update

Default hyperparameters:

| Parameter | Value |
|---|---:|
| `learning_rate` | 0.05 |
| `discount` (γ) | 0.94 |
| `epsilon` | 0.22 |
| `min_epsilon` | 0.03 |
| ε-decay | `× 0.9995` per update |
| `hidden` | 24 |
| `target_sync` | 50 updates |
| TD clip | `[-5, 5]` |
| `opponent_alpha` | 0.2 |

The algorithm is online TD(0) with a target network, no replay buffer, no
mini-batches, no optimizer and no regularization:

```text
if done:
    target = 0
else:
    target = max_a Q_target(next_observation, a)
error = clip(reward + γ * target - Q(s, a), -5, 5)

# backpropagation only through the chosen action
dL/dW2 = error * hidden
dL/db2 = error
dL/dW1[i] = error * W2[i] * (1 - hidden[i]^2) * x
dL/db1[i] = error * W2[i] * (1 - hidden[i]^2)

W += learning_rate * dL/dW
```

After the update `updates += 1`; every `target_sync` updates the weights
are copied to the target network; ε decreases down to `min_epsilon`.

Features:

- **only the chosen** action is updated, not all actions of the state;
- the target network is a plain copy, without Polyak averaging;
- there is no prioritization, n-step return, Double DQN or dueling architecture;
- the error is clipped, but gradient norms and weights are not constrained;
- exploration and learning rate are not separated between behavior and evaluation.

### 6.4. `OpponentModel`

EMA statistics of the opponent's actions:

```text
rest   += α * ([REST] - rest)
treat  += α * ([TREAT] - treat)
attack += α * ([ATTACK] - attack)
if ATTACK:
    force_share += α * ([form == force] - force_share)
```

Initial values: `rest = treat = attack = 0.25`, `force_share = 0.0`,
`seen = 0`; `α = 0.2`.

`ATTACK` is recognized by:

- the arena tag tuple `("force", fraction)` / `("info", fraction)`;
- an `Action` with `kind` not equal to `REST`, `TREAT`, `WAIT` or `WORK`;
- `Action(kind="WORK", form="force"|"info")` — active work, that is,
  an attack (in `ArenaEnv` and `ArenaMatch.learn` an `Action` arrives, not
  a tag).

`Action(kind="WORK", form="defense")` and other passive work are not counted as an attack,
`WAIT` is waiting for preparation, so it does not fall into `attack`/`force_share`.
Both training and live play pass the opponent's action through
`Transition.info["opponent_action"]` (in `ArenaEnv` there are additionally
`ai_action`/`rl_action`).

### 6.5. Order of opponent model updates

In `DuelMLP.observe()`:

1. take `transition.opponent_action` or `info["opponent_action"]`;
2. **first** build the vector `features(..., opponent_model.stats())` —
   from the statistics before the opponent's current move;
3. compute the TD error and update the network;
4. **then** update `OpponentModel` with this tick's action.

The order matches `act()`: in both cases the vector is built from the statistics
**before** the opponent's move, so there is no action leakage.

### 6.6. Duel-MLP checkpoint

`state_dict()` writes:

- `kind = "duel-mlp"`, `version = 5`, `feature_count = 30`;
- `hidden`, `weights1`, `bias1`, `weights2`, `bias2`;
- `target_weights1`, `target_bias1`, `target_weights2`, `target_bias2`;
- `target_sync`, `epsilon`, `updates`, `learning_rate`, `discount`;
- `opponent_model` (α and statistics).

What is missing:

- the feature schema version (only the length is present);
- the reward function version and environment parameters;
- the training domain (profiles, sickness, health, `with_env`);
- the episode horizon and the number of episodes;
- the seed and the code that produced the file.

`load_state_dict()`:

- restores the opponent model if it is present;
- takes `hidden` from the file and **overrides** `self.hidden`;
- pads weight rows with zeros to 30 and trims/pads the hidden layer;
- does **not check** `feature_count`: a v4 checkpoint with 26 features is silently
  loaded with zeros in slots 27–30 (this is how old files are migrated);
- if target weights are absent, synchronizes the target with the main network.

### 6.7. Production checkpoint

`checkpoints/duel_mlp_production.json` — retrained for the `advantage_cost`
profile:

| Field | Value |
|---|---|
| `kind` | `duel-mlp` |
| `version` | 5 |
| `feature_count` | 30 |
| `hidden` | 24 |
| `updates` | 135780 |
| `epsilon` | 0.03 |
| `learning_rate` | 0.05 |
| `discount` | 0.94 |
| `target_sync` | 50 |
| `opponent_model.rest` | ≈ 0.420 |
| `opponent_model.treat` | 0.0 |
| `opponent_model.attack` | ≈ 0.545 |
| `opponent_model.force_share` | ≈ 0.637 |

Origin: seed 1, 500 episodes, `--opponent bdi`,
`--no-self-play`, `--reward-profile advantage_cost`, environment enabled;
`--save-best` with a probe of 10 episodes in live-arena mode every 100
episodes chose episode 400 (probe 0.9), in total training ran 201776
updates. The final (not best) slice is noticeably weaker: `bdi 8/5/17`,
`qtable 18/12/0` (N=30, seed 100000).

Unlike the previous v5/30 container with zero A9 slots, here
all 30 features are trained. `treat = 0.0` is not underflow but a genuine
zero: the `advantage_cost` profile does not reward treatment for reward's sake.

Strength matrix N=50, seed 100000, live-arena mode (current profile
`advantage_cost`; `qtable` is warmed up on the same one):

| Checkpoint | `bdi` | `qtable` | `random` |
|---|---|---|---|
| new production (`advcost_best`) | 33 / 0 / 17 | 39 / 10 / 1 | 50 / 0 / 0 |
| previous production (v4 weights) | 20 / 0 / 30 | 21 / 24 / 5 | 50 / 0 / 0 |

Independent held-out set seed 200000, N=50: `bdi 34/0/16`,
`qtable 35/12/3`, `random 50/0/0`. The previous `49/0/1` against `qtable`
was obtained with the default `legacy` reward, on which the baseline was warmed up;
it is not comparable with the current matrix and has been replaced.

Reproducibility limitation: the same profile on seed 2 gave the final
slice `bdi 0/14/16`, `qtable 0/30/0`, `random 16/14/0`; the best probe
episode (200, probe 0.1) was not checked separately. The reward eliminates
systematic passivity, but training remains sensitive to seed;
the production artifact was chosen by held-out, not by seed-2 reproduction.
The `legacy` control on seed 2 with the same configuration gave `bdi 0/1/29`,
`qtable 0/3/27` — almost all matches reduce to a draw, which confirms
the original diagnosis.

---

## 7. Training and evaluation

### 7.1. Defaults

| Parameter | `arena` | `duel` | `campaign` |
|---|---:|---:|---:|
| episodes | 500 | 500 | 50 |
| steps/days | 2000 | 160 | 30 |
| `with_env` | `True` | — | — |
| self-play | yes | yes | no opponent |
| `reward_profile` | `advantage_cost` | — | — |

CLI: `--policy`/`--opponent` default to `bdi`;
`--reward-profile advantage_cost` (for the arena; `legacy` — reproduction of
old runs); `--eval-episodes 20`;
`--eval-opponents bdi,qtable,random,mlp`; `--eval-baseline-episodes 50`;
`--best-every 50`; `--best-eval-episodes 5`.

### 7.2. Self-play and warmed-up baselines

- both sides learn if `--no-self-play` is not passed;
- `qtable`, `mlp`, `qtable-campaign`, `duel-mlp` are warmed up before the held-out matrix
  on a separate stream of seeds (`episodes` from
  `--eval-baseline-episodes`), otherwise the row would measure random
  initialization;
- warm-up runs against `bdi` and does not touch the main policy or eval seeds.

### 7.3. Evaluation

`evaluate()`:

- separate seeds (`seed + episode`), without training;
- by default `explore=False` (deterministic evaluation); the flag
  `--eval-explore` (or `explore=True` in the API) enables live-arena
  and training mode;
- by default a fixed canonical domain;
- `truncated` counts as a draw;
- returns `wins/losses/draws/win_rate` and the Wilson interval.

Greedy evaluation of arena `duel-mlp` tends toward long draws: without rare
exploratory actions the sides get stuck in a cycle of `REST`/weak
strikes until the step limit. The matrix with `--eval-explore` is closer to how
the checkpoint plays in the active arena.

With the environment enabled (the default) an episode ends with death, capture or
the step limit; the environment outcome no longer terminates the match. The strength matrix again
distinguishes policies. The production checkpoint is retrained for
`advantage_cost`; matrix N=50, seed 100000, `--eval-explore`:

| Checkpoint | `bdi` | `qtable` | `random` |
|---|---|---|---|
| new production | 33 / 0 / 17 | 39 / 10 / 1 | 50 / 0 / 0 |
| previous production | 20 / 0 / 30 | 21 / 24 / 5 | 50 / 0 / 0 |

The cell format is `wins / losses / draws`. The `--eval-explore` mode
matches how the checkpoint plays in the active arena and is used
for production selection. `qtable` is warmed up on the same reward profile
as the evaluated agent; changing the default profile also changes the baseline's strength,
so the old numbers `49/0/1` against `qtable` (with `legacy`) are not
comparable with the current ones.

Greedy mode (`explore=False`) systematically underestimates the strength of arena
`duel-mlp`: the sides get stuck in a cycle of `REST` and weak strikes until the limit
of 2000 ticks, so it is not used for checkpoint selection. Historically
the previous production in greedy gave 0/0/30 against `bdi` and 3/0/27 against
`qtable`, whereas in the live arena — 12/0/18 and 16/0/14.

Independent seed 200000, N=50: the new production gives `bdi 34/0/16`,
`qtable 35/12/3`, `random 50/0/0`. Reproduction of training on seed 2 is
weak (`bdi 0/14/16`), so the tabular Q ceiling cannot be considered fully
removed; details — §8.6 and §9.2 item 4.

Without the environment `bdi` and `qtable` go into a timeout: both sides rest, and the duel
is not resolved within 2000 ticks. This is a separate mechanics/reward problem,
not an environment one.

### 7.4. Domain randomization

`--domain-randomize` takes a new domain before each episode:

- profiles `CANON/ZEALOT/ORTHODOX`;
- `sickness ∈ [0, 0.6]`;
- `health_factors` with multipliers `[0.75, 1.25]`;
- separate seeds via `seed + 7919`.

Evaluation over the distribution — only explicit `--eval-domain-randomize`.

### 7.5. Choosing the best checkpoint

`--save-best` every `best_every` episodes evaluates the policy on
`best_eval_episodes` matches with seed `seed + 700001` and saves the file if
`win_rate` improved strictly. After decoupling the environment from
the terminal, the metric again changes between measurements; with a small `best_eval_episodes`
noise remains, but the choice no longer locks onto the first zero result.

### 7.6. Campaign calibration and node strategies

The campaign is evaluated by `experiments/exp_campaign_calibration.py` on
held-out seeds; `--days` — the truncation horizon, `--deadline` — the story
deadline, `--world` — the path to a JSON world (without the flag the production world
`configs/worlds/agora_world.json` is taken; the fixture
`tests/fixtures/content/configs/worlds/agora_world.json` is convenient for
quick runs).
The `--drift-scale`, `--dismissal-standing`,
`--dismissal-legitimacy`, `--collapse-grace` arms override the world config
only for the duration of the run.

Node strategies (`campaign/node_strategy.py`) add to `_ai_score()` a
bonus `bonus · action_weight · max(0.05, 1-progress) · urgency`, where
`urgency = 1 + 0.5 · elapsed / horizon_days`. Progress is computed from
`goal.stat` relative to the node's starting value; completion/expiry apply
`completion`/`expiry.stats` once. This does not replace the node's immediate
interests, but shifts the choice within them.

---

## 8. Environment actor

### 8.1. Schedule

| Event | Period | Effect (primary side) |
|---|---:|---|
| exhaustion | 17 | `E -= 2·season`, `H -= 0.2·season` |
| respite | 31 | `E += 3·season`, `H += 0.1·season` |
| sickness | 500 | `sickness += 0.04·season` |
| wound | 700 | `H -= 3·season`, `wound += 0.3·season` |

Seasons of 240 ticks each: `calm 0.60`, `lean 1.00`, `harsh 1.30`,
`recovery 0.80`.

With `asymmetric=True` the sides alternate: the primary gets the full effect,
the second — `0.5`. The alternation is deterministic by slot number, without a separate
`rng`.

When `E <= 2` the environment gives the exhausted side `min(3, max(0.5, 0.05·pressure))`
energy and reduces its own pressure.

### 8.2. Pressure and window

```text
env.pressure += work.amount          (any work of either side)
env.pressure *= 0.95                 (every environment tick)
threshold = max(6, 0.25 * env.force)
the window opens when pressure >= threshold
the window lasts 8 ticks or until pressure < 0.4 * threshold
```

When the window is open both sides receive `+0.25` to the success logit. This is not the
`info` channel: the bonus is the same for `force` and `info`.

In practice pressure in the first ticks reaches tens and hundreds, so
the window is open for most of the match. Over 60 matches (QTable against BDI,
`with_env=True`) the average share of the open window is about 84%; over a full match
`seed=0` — 485 ticks out of 564 (86%). This means that the "vulnerability window"
is so far an almost constant background rather than a rare window; the limitation
is recorded in §9.

### 8.3. Economy and goal

```text
force_env starts at 10
ratio       = clamp(pressure / schmitt_on, 0, 1)
income      = 2 * (0.75 + 0.25 * ratio)
upkeep      = 1 + 0.01 * force_env
force_env   = clamp(force_env + income - upkeep, 0, rest_ceiling)
rest_ceiling = 60 + 10 * min(10, pressure)
goal_force   = 0.60 * (60 + 10 * 10) = 96
horizon      = 900 ticks
```

Logistics: upkeep grows with force, so the background reaches equilibrium
rather than accumulating linearly. At high pressure (`ratio ≈ 1`) the equilibrium is about
100, and the goal 96 is reached in about 310 ticks; at low pressure the
equilibrium is about 50, the goal is unreachable, and at the 900th tick
`collapse` occurs.

What happens on the event:

- `goal` → `status="strengthened"`, `work_bonus()` becomes
  `0.25 * 1.5 = 0.375` instead of `0.25`; the economy freezes;
- `collapse` → `status="collapsed"`, `work_bonus()` and support for the exhausted
  are disabled, new works stop accumulating pressure, the window is closed;
- in both cases `finished`, `winner` and the reward **do not change**;
- the match continues until death, capture or `steps`.

`pressure_rest` (accumulation of `work * 0.01` with a ceiling of 10) is stored and
saved in `state_dict()`, but **does not participate** in the `rest_ceiling` calculation:
raw `pressure` is used. This is a remnant of an earlier model.

### 8.4. Environment observability

`public_state()` returns `season`, `strain`, `relief`, `illness`, `wound`,
`window`, `status`, `work_bonus`, `pressure`, `pressure_ratio`, `env_force`,
`goal_force`, `goal_progress`, `deadline`, `collapsed`, `goal_reached`.

Only these get into `Observation`:

- `env_pressure = strain`;
- `env_season = season_multiplier`;
- `env_window = 0/1`.

`goal_progress`, `deadline`, `env_force`, `status`, `work_bonus` and
`pressure` are **not visible** to the agents. Therefore the policy cannot take into account
the environment's progress toward the goal or its collapse, although they change the mechanics.

### 8.5. A9 calibration (2026-11-03)

`exp_health_calibration.py` classifies the outcome by `winner`: `death` —
at least one died, `capture` — there is a winner without death, `timeout` —
the step limit. `goal`/`collapse` are separate event counters, not the causes
of the end of the match. The fog mode (`fog=on/off`) is printed in the report header.

N=200, steps=2000, QTable against BDI, fog on:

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

Both configurations pass the §2.3.2 bands. The diagnostic arm without fog
(`--no-fog`, N=100) gives `53.0 / 24.0 / 23.0` without the environment and `61.0 / 39.0 /
0.0` with the environment: control within the bands, active capture above 35% — a known
sensitivity of this arm; the combat mode uses fog. After the A9 slice
simultaneous tick, cheap reconnaissance and fog shifted outcomes toward capture,
so `HEALTH_DAMAGE_RATIO` was lowered to `0.25`, `HEALTH_STARVE_DECAY` — to
`0.20`, and `CAPTURE_STREAK` raised to `36`. Starvation no longer dominates, and
the active environment makes combat so decisive that a timeout is observed
0–1 times per 200 matches; therefore the lower bound of the active band is 0%.

### 8.6. Reward rework and retraining (2026-11-02/03)

Diagnosis of passivity. With the `legacy` reward a strong strike `0.7` cost
`−0.42` for energy and gave only `+0.21` for removed force, while rest after
recovery kept accruing about `+0.10` per tick. Over 12 ticks
"strong strike versus rest" gave `−0.57`, "weak strike" — `−0.81`.
After `advantage` the same 12 ticks give `+0.15`, after `advantage_cost` —
`+0.04`; a weak strike remains near zero or negative.

Control trainings: 500 episodes, `--opponent bdi`, `--no-self-play`,
`--eval-explore`, evaluation N=30 on seed 100000.

| seed | profile | final `bdi` | final `qtable` | `best` |
|---:|---|---|---|---|
| 1 | `advantage_cost` | 8 / 5 / 17 | 18 / 12 / 0 | ep. 400, probe 0.9 |
| 2 | `advantage_cost` | 0 / 14 / 16 | 0 / 30 / 0 | ep. 200, probe 0.1 |
| 2 | `legacy` | 0 / 1 / 29 | 0 / 3 / 27 | ep. 100, probe 0.0 |

`legacy` on seed 2 reduced almost all matches to a draw — a direct confirmation
that the old reward encouraged rest. `advantage_cost` removes
systematic passivity, but the result depends strongly on seed: only
the seed 1 run gave production quality. Therefore production was chosen by
the held-out matrix, not by the fact of reproduction on seed 2.

Matrix N=50 in live-arena mode (seed 100000, `qtable` is warmed up on
the same `advantage_cost` profile):

| Checkpoint | `bdi` | `qtable` | `random` |
|---|---|---|---|
| `advcost_best` (seed 1, ep. 400) | 33 / 0 / 17 | 39 / 10 / 1 | 50 / 0 / 0 |
| previous production (v4 weights) | 20 / 0 / 30 | 21 / 24 / 5 | 50 / 0 / 0 |

Independent held-out seed 200000, N=50: `advcost_best` gives
`bdi 34/0/16`, `qtable 35/12/3`, `random 50/0/0`. The numbers `49/0/1` against
`qtable` from the first run were obtained with the `legacy` baseline reward and
have been replaced by the current matrix.

---

## 9. Limitations important for realism

### 9.1. Mechanics

1. **Environment progress is not visible to the policy.** `goal`/`collapse` change
   `work_bonus`, but the agent sees only `env_pressure/env_season/env_window`;
   `status`, `work_bonus`, `goal_progress` and `deadline` are not among the features.
2. **`info` is reconnaissance, not a second damage channel.** There is no direct damage;
   the benefit is only through revealing hidden fields, the weak point and pressure.
   Failed reconnaissance is almost useless, and the counter-form slot is always `0`.
3. **Fog models ignorance, not noise.** Hidden `E/H/sickness/wound`
   are replaced by an `Intel` estimate with confidence; there is no delay, jitter or
   measurement error. The estimate is updated only by successful reconnaissance.
4. **Preparation is not interrupted.** A started two-tick strike cannot be knocked down,
   cancelled or retargeted: `pending` plays out, and the side sees
   only `WAIT`. The opponent sees the fact and the form of preparation, but not the exact
   moment of the strike.
5. **`Work.payload` is not read.** The handler looks only at `amount`,
   `form` and `duration`; the work payload is not used in the arena.
6. **The `F` limit is static per tick.** The work volume is limited by the current `F`,
   but is not recomputed on the strike tick: if `F` fell during
   preparation, the strike is still delivered with the paid volume.
7. **The health penalty is linear and crude.** `attack_effectiveness` depends only
   on `H/H_max` and does not account for sickness, wound and fatigue separately.
8. **Energy transfer to the target is simplified.** `target.E += 0.12 * amount`
   is unconditional and does not depend on context/success. Canon §2.2 allows
   `E_j += amount * efficiency(context)`, but requires that efficiency be
   determined by the handler, not by a fixed constant.
9. **Capture is not part of the per-step reward.** The force transfer happens after
   `R` is computed; the signal is only terminal.
10. **The environment changes `E/H` after observations are taken.** In forced mode
    `ArenaEnv.step` the training observation is one tick stale.
11. **`authority` is static.** It is set by the profile and does not change from actions,
    although in the canon it is a characteristic of influence.
12. **Time is not among the features.** `Observation.time` exists, but none of the
    30 slots uses it; the policy does not distinguish the early and late
    phase of the match.
13. **The environment window is almost always open.** The threshold `max(6, 0.25·F)` is low
    compared to work pressure, so the window is open ~73–84% of ticks;
    the "vulnerability window" is not yet a rare event.
14. **Environment collapse is rare.** The goal in an active duel is reached around
    tick 311; collapse is possible only in a passive match, where pressure
    stays below the threshold for a long time, and was not observed in the N=100 calibration.

### 9.2. Features and training

1. **Opponent statistics are short memory.** `OpponentModel` is updated
   after the vector is built (no action leakage), but EMA does not distinguish
   context: identical actions in different phases give the same contribution.
2. **The legacy slice does not pass the opponent's action.** `ArenaMatch.learn`
   passes `opponent_action`, but `DuelWorld`/`DuelEnv` do not, so
   `DuelMLP` in the legacy duel uses frozen statistics.
3. **No replay, n-step, Double DQN, prioritization.** Online TD(0) over
   a single transition with a target network — the minimal algorithm.
4. **The `legacy` reward was biased toward rest.** Restoration of `E/H` gave
   a positive reward, while work immediately deducted `E`; the policy could
   "farm" rest. The default `advantage_cost` profile removes payment for
   regeneration and leaves a price only for spent energy (§4.9).
   `legacy` is kept to reproduce old runs.
5. **The checkpoint is not self-contained.** There is no version of features, reward, domain,
   horizon and seed; `feature_count` is not validated.
6. **`treat` in the previous production checkpoint was underflow.** `1e-323`
   instead of a meaningful zero; in the new checkpoint `treat = 0.0`, but numerical
   EMA hygiene is still absent.

### 9.3. Evaluation

1. **A small `best_eval_episodes` is noisy.** `--save-best` again distinguishes
   policies, but with 5 matches the choice depends on variance.
2. **Small N is noisy.** N=20 without the environment gives 25/50/25% while N=100 — 50/29/21%;
   conclusions need N≥100 and intervals.
3. **Death dominates with `with_env=True`.** 75% versus 55% without the environment:
   the environment window strengthens work almost constantly, so active play is
   more decisive than the control arm.
4. **Greedy evaluation is not equal to live play.** `evaluate()` by default
   uses `explore=False`; deterministic arena policies often
   hit the step limit. To compare checkpoints with play use
   `--eval-explore` (or `explore=True` in the API).

---

## 10. Reproduction

```bash
# tests
venv/bin/python -m pytest -q

# calibration without the environment (control arm)
venv/bin/python experiments/exp_health_calibration.py --seeds 200 --steps 2000

# calibration with the active environment (goal/collapse events — separate counters)
venv/bin/python experiments/exp_health_calibration.py --seeds 200 --steps 2000 --with-env

# arm with exact knowledge (no fog)
venv/bin/python experiments/exp_health_calibration.py --seeds 200 --steps 2000 --no-fog

# training Duel-MLP for the current reward (production run: seed 1)
venv/bin/python -m agents.train --env arena --policy duel-mlp \
    --opponent bdi --episodes 500 --seed 1 --no-self-play \
    --reward-profile advantage_cost --eval-explore \
    --save-best checkpoints/duel_mlp_production.json \
    --best-every 100 --best-eval-episodes 10

# control of the original reward (expected to lead into passivity)
venv/bin/python -m agents.train --env arena --policy duel-mlp \
    --opponent bdi --episodes 500 --seed 2 --no-self-play \
    --reward-profile legacy --eval-explore \
    --out /tmp/legacy.json --eval-out /tmp/legacy_eval.json

# evaluation of the production checkpoint (greedy, historical matrix)
venv/bin/python -m agents.train --env arena --policy duel-mlp \
    --resume checkpoints/duel_mlp_production.json --episodes 0 \
    --eval-opponents bdi,qtable,random

# the same evaluation in the mode in which the checkpoint plays in the arena
venv/bin/python -m agents.train --env arena --policy duel-mlp \
    --resume checkpoints/duel_mlp_production.json --episodes 0 \
    --eval-episodes 50 --eval-opponents bdi,qtable,random --eval-explore

# check on the independent held-out set
venv/bin/python -m agents.train --env arena --policy duel-mlp \
    --resume checkpoints/duel_mlp_production.json --episodes 0 \
    --eval-episodes 50 --eval-seed 200000 \
    --eval-opponents bdi,qtable,random --eval-explore
```

Quick check of the environment semantics:

```bash
venv/bin/python - <<'EOF'
from core41.arena import ArenaMatch
from agents.policies import QTablePolicy, BDIPolicy
m = ArenaMatch(seed=0, steps=2000,
               rl_policy=QTablePolicy(seed=0),
               ai_policy=BDIPolicy(seed=1),
               with_env=True)
while not m.finished:
    m.step_tick()
print(m.step, m.winner, m.env_event, m.env.status)
# the match continues after goal; env_event — the last background event
EOF
```

---

## 11. What this means for realism

The document records the current point. It **does not** change either the canon or the algorithms.
A discussion of realism must begin with choosing a priority, because
changes fall into three incompatible classes:

1. **Fixing bugs and calibrations** (environment horizon, outcome classification,
   observability, resolution order) — does not change the ontology, but
   changes the numbers and requires recalibration.
2. **Extending mechanics within 4-2-1** (the role of `info`, the counter-cycle,
   work duration, the influence of health on the attack) — changes the action space
   and features, requires retraining and a new checkpoint version.
3. **Deepening training** (replay, Double DQN, n-step, opponent league,
   POMDP estimates) — does not change the world, but requires a stable environment and honest
   evaluation, otherwise improvements cannot be measured.

The order "first environment and evaluation, then mechanics, then training" is
the cheapest: otherwise one cannot distinguish an algorithm improvement from an artifact
of the environment.
