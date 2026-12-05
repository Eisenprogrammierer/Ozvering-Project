# Trainable agents and the RL slice

**Status:** current implementation. This is the first layer, not a full migration of the world.
**Date:** 2026-11-28
**Related documents:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md),
[`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md),
[`history/MODEL.md`](../history/MODEL.md), [`ALGORITHMS.md`](ALGORITHMS.md),
[`FORMULAS.md`](FORMULAS.md).

Exact formulas, tick order, features, hyperparameters and known discrepancies of
the current implementation are in [`ALGORITHMS.md`](ALGORITHMS.md). Below is an
overview of the layer and of its place in the project.

---

## 1. What already works

Two independent but compatible layers have appeared in the code.

### 1.1. `core41/` — the duel slice of the target model

`core41` implements the minimal vertical 4-2-1 slice:

- `Work` — work `{amount, form, payload, duration}`; `form` is a channel, not a
  type of energy;
- `Automaton` — `I/O/H/S/F/E/W` with one universal energy; `F` is both
  integrity and throughput, `E` is the payment for work;
  `conversion_report()` decomposes work into `stored/loss/entropy`
  (`loss + entropy + stored = amount`), and `set_handler()` replaces a channel
  handler explicitly;
- `CompositeAutomaton` (`core41/composite.py`) — an automaton of automata:
  `F/E` capacity adds up, quality (`H`, skill, efficiency) is a weighted average
  of normalized shares by structural mass; work is distributed among the leaves
  without duplication (strategies
  `proportional/even/weakest/strongest/round_robin`), nesting is acyclic with
  `MAX_COMPOSITE_DEPTH = 8`; `composite_state()`/
  `load_composite_state()` save the state and known children, but not
  handlers;
- `DuelWorld` — two automata, handlers, pressure, entry window, logistic
  success probability;
- `DuelEnv` — a Gym-like `reset/step` interface for the early `force` slice;
- `ArenaEnv` — a Gym-like environment of the active arena: `ArenaMatch`, six
  `CORE_ACTIONS`, `info`/`force`, capture and the same reward as in the game;
  learning runs in an external loop (`auto_learn=False`) so that the policy is
  not updated twice;
- `ArenaEnvironment` — the environment actor: with `with_env=True` it adds
  exhaustion/respite on schedule, an environmental disease source
  (`ENV_ILLNESS_INTERVAL`/`ENV_SICKNESS`) and acute wounds
  (`ENV_WOUND_INTERVAL`/`ENV_WOUND_DAMAGE`), accounts for seasonality
  (`SEASONS`) and asymmetry (the primary side gets the full effect, the second
  one — `ENV_SECONDARY_SHARE`); the observed schedule is exposed in
  `Observation.env_pressure/env_season` (including `illness`/`wound`); it has
  its own logistic economy with a goal, where `goal`/`collapse` are background
  events rather than the end of the match. With
  `with_env=False` there is no environment and the features are neutral, so the
  previous arena calibration is preserved;
- `arena.py` — the runtime of the active arena: `ArenaAgent`, `ArenaMatch`,
  `run_duel_tick`, `check_capture`, the `force`/`info` forms and a UI-compatible
  facade (`force`, `energy_pool`, `health`, `defense`, `w_adopt`, `Q`,
  histories);
- health is a separate state `S`, not energy: `health ∈ [0, max_health]`,
  death at `health <= 0`; overflow damage after `F=0` goes to health;
- disease is a separate changing state `sickness ∈ [0, 1]`, not energy
  and not a static multiplier: it affects damage, rest and treatment;
- `Action`, `Observation`, `Transition` — the common contract of the agent layer;
- `REST` is offered only when there is something to restore (`E`, `F`,
  health incomplete or disease present). A fully rested agent is not offered a
  no-op: otherwise both sides could keep choosing `REST` forever, and
  self-play would converge to 100% timeouts;
- the arena step limit is **truncation** (`truncated`), not a win by the remainder
  of `(force, health)`. On truncation `winner=None`, and `Transition.done=False`:
  the policy does not receive a made-up terminal `±1.0`.

`core41` is not a full world: it has no campaign, organizations or
campaign planner. Transitions between work forms with losses
(`conversion_report`, `FORM_CONVERSION_EFFICIENCY`) and aggregation of composite
automata are implemented. Typed `payload` is also implemented
(`core41/payload.py`, `make_payload`/`normalize_payload`/`apply_payload`), but
the arena handlers do not read it yet: `Work.payload` does not affect the tick
outcome (see [`ALGORITHMS.md`](ALGORITHMS.md) §9.1, item 5).
Health/death and the per-second clock are implemented as the first working slice, not as
final physiology and not as a full real-time world.

### 1.2. Health, death and multipliers

The adopted first model (constants — `core41/model.py`):

| Parameter | Value | Meaning |
|---|---|---|
| `HEALTH_MAX` | 100 | starting and maximum health |
| `HEALTH_CRITICAL` | 25 | critical threshold (auto-pause, HUD) |
| `HEALTH_REST_REGEN` | 0.78/tick | rest at `E > 0` restores health |
| `HEALTH_STARVE_DECAY` | 0.20/tick | at `E = 0` health drops |
| `HEALTH_DAMAGE_RATIO` | 0.25 | share of damage overflow going to health |
| `HEALTH_ATTACK_FLOOR` | 0.50 | lower bound of the health attack multiplier |

Damage is absorbed by `F` first; the remainder after `F=0` reduces health. Death is
`health <= 0`, not `F=0`: zeroed force means loss of the ability to influence,
but the character can still rest. `REST` restores `F`, `E` and a little
health; work at zero energy accelerates exhaustion.

State multipliers (`health_factors`): `aging`, `illness`, `stress`, `care`.
They can be set on `Automaton` or through `ArenaAgent.set_health_factor(...)`:

- exhaustion: `aging · illness · stress`;
- damage: `aging · illness`;
- recovery: `care / max(0.25, illness)`.

Values are clamped to `[0, 10]`. This makes it possible to model age, disease,
care and stress without introducing separate energy types.

Disease as a process (`sickness ∈ [0, 1]`, `core41/model.py`):

| Parameter | Value | Meaning |
|---|---|---|
| `SICKNESS_MAX` | 1.0 | ceiling of disease severity |
| `SICKNESS_CRITICAL` | 0.75 | severe disease threshold for UI/auto-pause |
| `SICKNESS_HEALTH_DECAY` | 1.5/tick | health damage at `sickness = 1` |
| `SICKNESS_DAMAGE_BONUS` | 0.5 | addition to damage overflow |
| `SICKNESS_PROGRESS` | 0.004/tick | passive progression |
| `SICKNESS_REST_RECOVERY` | 0.01/tick | recovery by rest |
| `SICKNESS_TREAT_RATE` | 0.08 | removal of disease by the `TREAT` action |
| `CONTAGION_CHANCE` | 0.35 | transmission chance at `sickness = 1` |
| `CONTAGION_SEVERITY` | 0.50 | share of the source's disease on transmission |
| `SICKNESS_WORK_PENALTY` | 0.60 | reduction of work capacity at `sickness = 1` |
| `SICKNESS_WORK_FLOOR` | 0.40 | lower bound of the work multiplier |

- `infect(severity)` sets the disease, `treat(amount)` removes it;
- without rest the disease grows by `SICKNESS_PROGRESS · aging · illness · stress`
  per tick and deals `SICKNESS_HEALTH_DECAY · sickness · aging` health
  damage (without applying `illness` a second time);
- rest reduces the disease by `SICKNESS_REST_RECOVERY · care / max(0.25, illness)`
  and heals health;
- damage overflow after `F=0` is multiplied by
  `1 + SICKNESS_DAMAGE_BONUS · sickness`;
- work success is multiplied by `work_effectiveness = max(0.40,
  1 - 0.60 · sickness)` in the `success_probability` logit; the stored skill and
  the `E` cost do not change, `illness` acts only through `sickness`;
- `sickness = 0` by default does not change the previous health calibration;
- treatment is the sixth action `TREAT` (six `CORE_ACTIONS`): it spends
  `TREAT_ENERGY_FRACTION = 0.10` of `max_energy`, removes
  `SICKNESS_TREAT_RATE`, and is useless when there is no disease;
- `TREAT` is offered to the policy and in `DuelWorld.legal_actions` only at
  `sickness > 0`, so a healthy duel keeps the previous calibration;
- `Observation` contains `self_sickness`/`opponent_sickness`; the BDI policy
  sees them and the `is_treat` feature, QTable includes the disease in the state
  key;
- the disease source is an explicit `--sickness`/`infect()`; after a successful
  `force` contact asymmetric transmission is possible:
  chance `CONTAGION_CHANCE · sickness`, severity
  `CONTAGION_SEVERITY · sickness`; `info`, a dead recipient and the disease
  maximum give no transmission;
- the environmental disease reservoir and acute wounds are implemented in
  `ArenaEnvironment` (the first slice of §2.3.5); campaign disease transmission is
  contact in a single node (`CAMPAIGN_CONTAGION_CHANCE`/
  `CAMPAIGN_CONTAGION_SEVERITY`); persistent wounds with a separate state are
  implemented by slice A2 (`wound`: they progress, reduce work, and are treated
  by rest and `TREAT`);
- `health`/`sickness` are character state: `condition_state()`/
  `load_condition()` carry it between matches, `reset_state()` remains a
  hard reset; there are no client-side arena saves anymore;
- the campaign `WorldEngine` received the daily slice of §2.3.4: the hero and
  characters have `health/sickness/alive`, `end_day()` progresses the disease, the
  hero's death occurs at `health <= 0` and ends the campaign, a character's death
  forbids actions with them (health and disease are BDI conditions leading to
  a drop in power),
  `power`/`cohesion` of a node at or below `0.05` for two days in a row — organization
  collapse (full zero — immediately), and low reputation/legitimacy — a role
  change, not a defeat. The conditions are saved in `to_dict()`/`load_snapshot()`;
  `WorldScreen` shows `H` and the disease, the battlefield panel — a disease bar.

Initial disease is set via `--sickness 0..1` in training
(or separately `--sickness-rl`/`--sickness-ai`), with
`ArenaMatch(sickness_rl=..., sickness_ai=...)` arguments or
`BattlefieldModel(sickness=...)`.

The duel slice calibration is pinned by the experiment
`experiments/exp_health_calibration.py` (N=200, 2000 ticks, QTable
versus BDI). After slice A9 (simultaneous tick, cheap reconnaissance, fog)
the values in effect are `0.25` damage, `0.20` starvation, `0.78` rest and
`CAPTURE_STREAK = 36`: the control arm without the environment gives 58.5% deaths,
23.5% captures and 18.0% timeouts with a median of 439 ticks; starvation — 22.9%
of damage. With the active environment
(`with_env=True`, `goal`/`collapse` are background events, not the end of the match) —
67.0/32.5/0.5% with a median of 345, `goal` in 60% of matches (median 311),
no collapses. For active play separate bands apply: death
55–90%, capture 10–35%, timeout 0–20% (0–1% observed). The diagnostic
arm without fog (`--no-fog`, N=100) passes the bands on control
(`53.0/24.0/23.0`), but active capture gives 39% — a known sensitivity of
the diagnostic arm. The calibration with disease after the semantics change was
re-measured: `--sickness 0.25/0.50/0.75` give 75/25/0, 71/29/0 and 66/34/0
with a median of 354–362 and starvation damage 15.9–19.4%. Target bands, table and
re-check commands — in
[`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md), §2.3.2–2.3.3.

### 1.3. A9: simultaneous combat, fog and reconnaissance

The library arena (`ArenaMatch`, `ArenaEnv`, `run_duel_tick`) resolves a tick
simultaneously:

- both actions are chosen and paid for from the snapshot at the start of the tick;
- success, resistance, damage and healing are computed from that snapshot, effects
  are applied atomically; a fighter killed during this tick still manages to strike;
- health affects attack:
  `attack_effectiveness = HEALTH_ATTACK_FLOOR + (1 - HEALTH_ATTACK_FLOOR) *
  H / H_max`, so a living fighter always retains at least `0.50`;
- `F` is not only a margin of strength but also throughput: work per
  tick does not exceed `F * duration * FORCE_WORK_RATIO`;
- `Work.duration` implements preparation: a power strike with `fraction >= 0.7`
  takes two ticks, the first of them — `WAIT`/charge. The preparation is visible
  to the opponent (`opponent_busy`, `opponent_pending_form`,
  `opponent_pending_fraction`) and gives `CHARGE_DAMAGE_BONUS` to damage.

Observability is partial (fog is always on, `fog=True`):

- the opponent's `E/H/sickness/wound` are hidden; `F`, pressure, openness,
  defense and preparation are visible;
- `Intel` (`core41/intel.py`) stores estimates of hidden fields, confidence and
  a fresh weak point. Confidence decays over a tick without reconnaissance;
- `info` is cheap reconnaissance (`INFO_COST_FACTOR = 0.60`), deals no direct
  damage but presses the target harder. Success reveals hidden fields and sets
  `weak_point = 1.0` for `INTEL_WEAK_POINT_TICKS`; failure only slightly raises
  confidence;
- `force` against a fresh weak point gets `INTEL_ATTACK_BONUS` to the success
  logit and `INTEL_DAMAGE_BONUS` to damage; the bonus is consumed by a successful strike.

`DuelWorld`/`DuelEnv` remain a legacy slice with sequential
resolution: the new mechanics do not apply to them. Exact formulas — in
[`ALGORITHMS.md`](ALGORITHMS.md), §5–6.

### 1.4. Real time

`core41/clock.py` contains `SimulationClock` — the first real-time slice:

- base tick — `1.0` second (`BASE_TICK_SECONDS`);
- speeds — pause, `1x`, `2x`, `4x`, `8x`, `16x` (`SPEEDS`);
- `advance(dt)` accumulates fractional ticks and returns the number of whole ticks;
- pause preserves the selected speed and returns to it on `resume()`;
- auto-pause (`auto_pause=True`) triggers at the end of a match and at
  health `H <= 25` (`HEALTH_CRITICAL` in `core41/model.py`);
- catch-up is limited by `MAX_CATCHUP_TICKS = 64`, extra ticks are dropped and
  counted in `dropped_ticks` — the window does not "hang" after being minimized;

The library arena (`core41`) runs on this clock; there is no separate client
with speed flags and auto-pause anymore. The campaign uses a hybrid: a daily boundary plus
intraday slots (`WorldEngine.tick()`), an intent queue
(`campaign/planner.py`) and background/offline catch-up (`campaign/clock.py`); slice 2
(A4, 2026-10-31) added priorities, cancellation by condition and a meaningful
policy for autonomous characters. The production planner of the player's
end-to-end loop is open.

### 1.5. `agents/` — policies and the adaptive agent

- `BDIPolicy` — a BDI policy with beliefs/desires/intentions and a linear
  TD estimate; updated online. The campaign slice uses a separate
  set `campaign_weights`: arena weights encourage rest, which is why the baseline
  always ended the day, while the campaign prior (`campaign_weights_from()`)
  makes `END_DAY` expensive while there is an action budget;
- `QTablePolicy` — tabular baseline;
- `RandomPolicy` — baseline for comparison;
- `agents.train` — training CLI on `ArenaEnv` (legacy slice — `--env duel`).

The active arena uses `ArenaAgent` and one universal energy.
The `PolicyAgent` class and the bridge to the remote `warfare_support` are no longer
supplied; campaign characters are created through
`campaign.agent_model.Character`.

**Learning ownership (adopted 2026-11-27):** game NPCs learn in Soar RL;
`agents/` remains the testing ground for the arena, `CampaignEnv` and offline
benchmarks. One game decision is not taught by two owners at once: an external
policy alongside is admissible only for comparison and rollback.

---

## 2. What changed in the library arena

The legacy RTS scene `view/` has been removed. `core41` remains the library and
training slice: it is used by tests, experiments and policy training, but not by
the game UI.

- the duel in the library arena goes through `core41.run_duel_tick`, capture —
  through `core41.check_capture`;
- `UtilityAI` is not created in the game loop; the full legacy engine remains
  only in the archive `experiments/simulation.py` (it is used by
  `tests/test_checks.py` and archival experiments).

The library arena uses `core41.check_capture`; the legacy war core
`warfare_support.py` has been removed from the tree and is not imported from `view/`.

Learning in the game:

- `ArenaMatch` updates both policies after every tick (`auto_learn=True`);
- `ArenaEnv` by default creates a match with `auto_learn=False`: actions are
  chosen and `Transition` is processed by the external training loop;
- `BattlefieldModel` updates the opponent's BDI policy after a duel;
- the reward is real damage and losses of the sides plus a terminal bonus
  (`advantage_cost` by default): restoration of `E/F/H` is not paid for,
  spent energy costs `0.10·ΔE/E_max`, removing one's own disease —
  `+1.0·Δsickness`, infecting the opponent — `+0.5·Δsickness`, victory `+1.0`,
  defeat `-1.0` (`reward_delta`, `terminal_reward` in `core41/arena.py`);
  the `legacy` profile keeps the previous formula for old runs.

This is online learning on short matches. It does not replace offline training and
does not guarantee a strong policy.

---

## 3. How to train a policy

From the repository root:

```bash
venv/bin/python -m agents.train --episodes 500 --seed 0
```

By default training goes to `ArenaEnv` — the same environment as the library arena
(`force`/`info`, `TREAT`, capture). The default arena horizon is 2000 steps:
at 160 steps capture (20 ticks of dominance) almost never has time to happen, and
self-play looks like 100% draws. The early `force` slice is available explicitly:

```bash
venv/bin/python -m agents.train --episodes 500 --seed 0 --env duel
```

The daily campaign slice (readiness issue No. 6) is selected with the
`--env campaign` flag: there is one agent without an opponent and without self-play, the
action is `CampaignAction` (`END_DAY`, `TREAT_SELF` and ordinary `WorldEngine`
moves to all available addressees), the reward is `campaign_reward()` from deltas of
standing/organization/health/disease with a terminal outcome bonus of ±1.0;
the 30-day horizon is training truncation, not a defeat. The world by default
works in an infinite frame (`infinite=True`), and the narrative finale is set by
`end_storyline()`.

```bash
venv/bin/python -m agents.train --episodes 100 --seed 0 --env campaign \
    --policy bdi \
    --world tests/fixtures/content/configs/worlds/agora_world.json
```

`--world` sets the JSON world explicitly; without the flag `CampaignEnv` takes
the production world `configs/worlds/agora_world.json`. A compact test world
of 43 nodes lives in `tests/fixtures/content/` and is convenient for quick runs.

The `--campaign-career` flag (only for `--env campaign`) passes
`career_actions=True` into `CampaignEnv`: the career actions `seek_promotion`,
`request_transfer`, `resign` open up in `legal_actions()`, and the policy
learns to change position itself (readiness A3). By default the flag is off —
the action space stays the same so as not to break existing
checkpoints; a career checkpoint carries the same features but visits new action
codes. The pass-through is checked by
`tests/test_core41.py::test_train_campaign_career_flag_opens_career_space`.

Campaign observations pass through `campaign_features()` (22 slots:
18 previous, the action code, the hero's wound `wound` and two env slots — fixed
values for length compatibility with the arena vector), so `bdi`/`mlp`
distinguish `inspect` and `build_network`; for tables there is a separate kind
`qtable-campaign` — its key is built from daily digits and is not mixed
with the arena Q-table.
The campaign character is `CampaignActor` on the same core: `E` is the daily action
budget (`CAMPAIGN_ENERGY_MAX / actions_per_day` per action), `F` —
`standing` (0..1), `H`/`sickness` — shared with the arena. `actions_left` remains a
projection of `E`, so the old UI/saves are compatible, and the observation returns
`energy/max_energy/force/max_force`.
`WorldEngine.projection_view()` (`campaign/projections.py`) returns raw
`F/E/H` and legacy names in one stable form; `standing` is an alias of `F`,
`influence/favor/evidence` are states/rights/obligations, and not a second
action budget. World and automaton campaign snapshots carry
`SCHEMA_VERSION = 3`; old ones are read as v0, future ones are rejected.
`CampaignEnv(target_mode="all")` opens actions for all nodes (by
default), `target_mode="first"` keeps the previous narrow mode. Losing a
position without a replacement ends the episode with a neutral outcome rather than leaving a
state with only `END_DAY`. Environment persistence:
`CampaignEnv.state_dict()/load_state_dict()` save the world snapshot, seed,
horizon and `target_mode`.

Profile skills grow from practice: `WorldEngine.execute()` after an action
adds growth to the target domain's skills (or the action's domain), success —
`CAMPAIGN_SKILL_GAIN`, failure — `CAMPAIGN_SKILL_FAILURE_GAIN`, with
saturation towards `CAMPAIGN_SKILL_CAP`. `aptitudes` and available items are
recomputed, so the starting profile can grow up to the requirements of
`seek_promotion` and higher positions. Career actions in
`CampaignEnv` are by default excluded from `legal_actions()`: promotion is a
player/UI decision, not an automatic policy step. The flag
`career_actions=True` opens them for career policy calibration;
`CampaignEnv.state_dict()` saves the flag together with `target_mode`.
`office_options()` returns `competition` — a deterministic queue of
candidates; if the best rival is stronger than the player in skill, reputation and
connections, the career action is unavailable and does not spend resources (§2.3.4, No. 29).
The queue is refreshed in blocks of `labor_market.refresh_days`, rotates between
generations and respects `structure_quota`/`quota`; the public API is
`vacancy_board()`. Node strategies are read from `strategies_path`
(`campaign/node_strategy.py`), progress is saved in
`node_strategy_state` and visible through `strategy_progress()`. Campaign
calibration received `--drift-scale`, `--deadline`, `--dismissal-standing`,
`--dismissal-legitimacy`, `--collapse-grace`; they all override the world
config only for the duration of the run.

Influence and connections are a political projection of `E`, not a second budget:
`WorldEngine._apply_daily_income()` every day returns
`CAMPAIGN_INFLUENCE_INCOME + CAMPAIGN_INFLUENCE_PER_AUTHORITY * authority`
of influence and `CAMPAIGN_FAVOR_INCOME + CAMPAIGN_FAVOR_PER_STANDING * standing`
of connections while the hero is alive and holds a position. Income grows with position and
reputation, so a high role acts more often, but `E` remains the
constraint; without income the cost of actions ate the resource in 2–3 turns.

The story chapter is set by the `storyline` block in the world config (`min_day`,
`deadline_day`, `win.standing_at_least`, `lose.standing_at_most` +
`lose.days`). `WorldEngine._check_storyline()` checks the rules at the day
boundary: early failure — several days in a row below the trust threshold, and on
`deadline_day` the chapter ends with `win`, `lose` or `neutral`. Without the block
the world remains infinite; the story can refer to the outcome through
`world_outcome`, so the UI and `CampaignEnv` see the same finale.
The `storyline_days` counter is part of the world snapshot and of the environment observation.

The intent queue (`campaign/planner.py`, slices 1–2 of the real-time
planner §7 No. 31): `WorldEngine.schedule_intent(due_day, kind, ...)`
postpones an event to a future day, `IntentQueue` executes it at the start of
`end_day()` before the AI move (sorting: day → priority ↓ → kind → source →
actor), and the queue is part of the world snapshot. Kinds: `message` (log only) and
`contact`. Intents have `priority` (`PRIORITY_MIN..PRIORITY_MAX = 0..9`)
and `cancel_when` — a cancellation condition over the actor's legacy fields
(`condition_holds`: `lt/le/gt/ge/eq/ne`; an unknown field does not cancel).
`IntentQueue.cancel(**criteria)` removes intents by reactive logic.
A character with `autonomous: true` and `autonomy_period` schedules contacts itself;
the `_autonomy_intent` policy chooses a branch (`reconcile` at affinity ≤ −0.2
with priority 1, `rapprochement` at affinity ≥ 0 and trust ≥ 0.35, otherwise
`probe`), the outcome is rolled by the common `campaign_success_chance`
(`AUTONOMY_BASE_CHANCE = 0.6`, form `info`, defender — structure): success —
positive effects (+0.02/+0.01), failure — a mirror twice as weak; the contact
is cancelled at affinity > 0.8 by the time of execution. By default autonomy is
off, the balance of existing worlds does not change. `CampaignEnv` returns the number of
plans in `info["intents"]`, and `WorldScreen` shows `plans N` in the header.
The queue is limited by `MAX_INTENTS = 64` and discards the furthest events.
The control boundary is `campaign/control.py` (`DirectiveBook`): the player sets
`autonomy/intentions/beliefs/desires/work_queue` with a term, `autonomy`
suspends contacts, `intentions` replaces the branch, and an expired
directive returns the character to its own policy. Directives are part of the world
snapshot.

Values and coalitions (`campaign/values.py`, `campaign/coalitions.py`, §2.14).
Betrayal is allowed by default and paid for with relations,
reputation and obligations; a hard ban is set only by the `values` block
on an action (`forbid`, `require_any`, `threshold`, `betrayal`).
`WorldEngine.value_check()`/`value_view()` use the profile's `value_ids`
(the main value is stronger than a supporting one) and the node's `values`; the check sits in
`validate()` and in the AI's action choice. `CoalitionBook` computes the strength of a pair from
mutual axes and obligations, forms a link after `form_days` and
dissolves it after `decay_days`/a participant's exit; inside an active coalition
`_ai_score()` gets a small cooperation bonus. The `coalitions` block is
off by default; the log, pressure and ids are part of the world snapshot.

Relations affect work (`campaign/relations.py`): `relation_effect()`
sums the `affinity/trust/fear/respect` axes with weights by form (`force`:
`fear/respect` positive, `trust` negative; `info`: `trust/affinity`
positive, `fear` negative), limits the contribution to `0.20` and takes the
direction `R_target→actor`. `WorldEngine._action_chance()` adds a
shift to the author's chance before the core mixing, so relations do not
replace `F/E` and resistance. Obligations — `campaign/obligations.py`
(`ObligationLedger`): `creditor/debtor/kind/amount/due_day/status`,
`WorldEngine.add_obligation()`/`fulfill_obligation()`/`obligation_view()`;
fulfillment raises the creditor's trust in the debtor, and the first day of delay
lowers it and reduces the chance of negotiations and the strength of a coalition pair
(`breached_day`, `obligations.overdue`, `coalitions.overdue_penalty`).
The log and the breach date are part of the world snapshot.
The structure card shows both directions of relations through
`asymmetry_rows()` (`you → target` / `target → you`).

Action success uses named coefficients
`DEFAULT_SUCCESS_COEFFICIENTS` (`core41/model.py`): `intercept`, `skill`,
`authority`, `resistance`, `open`, `env`, `intel`, `amount`. An action
overrides them in `success.coefficients`/`success_coefficients`
(`campaign/success.py`, `resolve_success_coefficients()`); unknown
keys are ignored, values are limited to `[-10, 10]`. The outcome remains
binary (`roll < chance`), but results and events carry `chance`, `roll`
and `margin = chance − roll` for calibration.

Economy (`campaign/economy.py`) remains on a single `E`.
`conversion_quote()`/`price_for_effect()` give the price and additive
`loss/entropy/stored`; `maintenance_cost()`/`repair_quote()` —
maintenance and repair; `scaled_cost()`/`scaled_effect()` — scale by
level, force and resistance. `WorldEngine.economy_view()` shows
sources/sinks, poverty and resource projections; `_apply_economy_day()`
applies the `economy` block at the day boundary and by default changes nothing.
`rest_player()`/`request_help()`/`take_credit()`/`repair_player()`
are poverty valves: rest spends actions, help creates `favor`,
credit — `debt` with a term and interest, repair — an explicit `E` expense.
Money is stored energy (`exchange_quote("wealth","energy")` with a
loss), information is a signal, influence/connections are rights/states; they have no direct
exchange with `E`. `nature_yield()` computes the seasonal work of nature
and returns part of it to the node's treasury.

Log and scale (§2.13). `campaign/logbook.py` tags events
(`debug/info/notice/critical`), returns `log_view()` without mutating the source
list, `digest()`/`summary_text()` for a summary and `compact()`, which
keeps critical records and recent history. `WorldEngine.log_view()`,
`log_digest()`, `log_stats()` and `critical_pause_reason()` — public API;
`background_pause_reason()` in `campaign/clock.py` accounts for reasons from the
`logging.pause` block. `campaign/lod.py` defines three levels of detail along the
`parent`/`children`/`links` hierarchy; `WorldEngine.lod_view()`/
`scale_view()` show the profile and tick cost. LOD, log compression and
auto-pause on user events are enabled by config (`lod`,
`logging`); by default old worlds behave as before. The snapshot stores
`log`/`log_trimmed`; the LOD profile and `tick_stats` are derived.

Typed payload (`core41/payload.py`). `Work.payload` is an immutable
tuple of pairs with a `kind`: `item`, `evidence`, `order`, `info`, `force`.
`make_payload()`/`normalize_payload()` check required fields and
reject typos; `apply_payload()` applies the load to
`Automaton.state` (items, evidence, orders, intelligence), without changing
`E/F/H`. A payload without `kind` remains opaque to its own
handler; on a schema error the work is still accepted, and the reason
goes to `payload_error`.

Training by default goes to self-play: both sides receive their own
`Transition` and update their policies. Opponent training can be disabled
with `--no-self-play`; then it remains a fixed sparring partner.

After training the CLI by default plays a held-out strength matrix: the policy
against `bdi`, `qtable`, `random` and `mlp` on separate seeds, without
updating weights. By default evaluation is deterministic (`explore=False`);
`--eval-explore` enables the same exploratory mode in which the
policy plays in the arena and learns. Deterministic policies may
drift into long draws, so both matrices are useful for production selection of an
arena checkpoint. Parameters:

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
    --eval-episodes 50 --eval-seed 100000 \
    --eval-opponents bdi,qtable,random,mlp \
    --out saves/bdi.json --eval-out saves/eval.json
```

`--eval-episodes 0` disables evaluation. The matrix is also available from Python:
`agents.train.evaluate(policy, opponent, ...)` and
`agents.train.evaluate_matrix(policies, opponents, ...)`. Evaluation never
calls `observe()` and never changes weights.

Before the held-out matrix, `qtable`/`mlp` without a checkpoint are **warmed up** on a
separate stream of seeds (`--eval-baseline-episodes`, 50 by default):
otherwise their row would measure random initialization rather than the baseline. Warmup
goes against a stable `bdi`, without touching the main policy and eval seeds;
the row gains `trained_episodes` and `policy_source` (`warmup`/
`builtin`). A ready checkpoint can be passed explicitly and warmup disabled:

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
    --eval-episodes 50 --eval-opponents bdi,qtable,random,mlp \
    --eval-checkpoint qtable=saves/qtable.json \
    --out saves/bdi.json --eval-out saves/eval.json
```

`--eval-baseline-episodes 0` leaves the baseline untrained (the row
is honestly marked `policy_source: builtin`, `trained_episodes: 0`).

With weight saving:

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 --out saves/bdi.json
```

The CLI prints JSON with statistics (`wins`, `losses`, `draws`, `win_rate`,
`policy_updates`, `opponent_updates`, `resumed_from`, `eval`). `BDIPolicy`
supports `save/load`; all policies — `state_dict/load_state_dict`.
`agents.load_policy(path)` reads `kind` from the file and returns `BDIPolicy`,
`QTablePolicy`, `MLPPolicy` or `DuelMLPPolicy`.

Training can be continued from a checkpoint with the `--resume`/`--resume-opponent`
flags (readiness issue No. 5). `--resume` applies to training and remains explicit:
a random checkpoint from `checkpoints/` must not quietly change an experiment.

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
    --resume saves/bdi.json --resume-opponent saves/qtable.json \
    --out saves/bdi.json
```

Domain randomization (readiness issue No. 7): `--domain-randomize` takes
a new domain before every training episode — arena profiles, the starting
disease of the sides, health-factor multipliers (`arena`) or skill jitter and
the hero's disease (`campaign`). Ranges are set by flags; the draw is
deterministic from `--seed` (a separate rng with salt 7919), so a run is
reproducible. For `--env duel` the flag is honestly ignored (legacy slice without
domain parameters, `domain_randomize: false` in the statistics):

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
    --domain-randomize \
    --profiles CANON,ZEALOT,ORTHODOX \
    --sickness-min 0.0 --sickness-max 0.6 \
    --health-factors aging,illness,stress,care \
    --health-min 0.75 --health-max 1.25 \
    --skill-jitter 0.25          # only for --env campaign
```

Held-out evaluation by default runs on a fixed canonical domain —
otherwise the strength matrix is not comparable between runs. An explicit
`--eval-domain-randomize` averages evaluation over the domain distribution
(matrix rows get `domain_randomized: true`; for `--env duel` there is no flag
because domains do not apply there). For `--env campaign` held-out
evaluation is one row "policy against the world" (`opponent: "world"`): there is no opponent
in the campaign, and a matrix of identical rows would be noise. Unknown
profile and health-factor names are rejected with `ValueError`.

In the general campaign accounting, horizon truncation (`truncated`) is a draw
(`winner: None`), not a defeat; a terminal `lose` remains a defeat
only on the hero's death/organization collapse under `WorldEngine` rules.

A checkpoint can be loaded into the active scene explicitly:

```bash
python3 main.py --checkpoint saves/bdi.json
```

Production auto-discovery (P2, `agents/checkpoints.py`): if `--checkpoint` is not
set, the game itself takes a checkpoint from the `checkpoints/` directory (or
`OZVERING_CHECKPOINT_DIR`, or `--checkpoints-dir`). The order is `best.json`,
`latest.json`, then the freshest `*.json` by `mtime`. The file must be a
JSON object of a known kind (`bdi`/`qtable`/`mlp`/`duel-mlp`) and not newer
than its version (`CHECKPOINT_VERSION` for base policies,
`DUEL_CHECKPOINT_VERSION` for duel-MLP); broken and foreign files are skipped,
so a corrupted
`best.json` does not break startup. An explicit `--checkpoint` always outranks auto-discovery,
`--no-auto-checkpoint` restores the previous "always a new BDI" behavior, and
`--list-checkpoints` prints what was found without opening a window:

```bash
python3 main.py --list-checkpoints
python3 main.py --no-auto-checkpoint            # ignore checkpoints/
```

The same auto-discovery works for the campaign autopilot (`main.py --view`):
`App(checkpoint=...)` passes the path to `WorldScreen`, and a broken file
is logged and replaced with a fresh BDI without crashing the game. An arena checkpoint
(`duel-mlp`) is valid for `load_policy` but does not read `CampaignObservation`,
so the `supports_campaign` contract is checked **before** the first `act()`:
the autopilot takes a BDI and writes the reason into the screen message. Any policy
error stops the autopilot, not the game loop.

```python
from agents import load_policy
from core41 import ArenaAgent

policy = load_policy("saves/bdi.json", seed=0)
agent = ArenaAgent("player", policy=policy, seed=0)
```

`load_policy("saves/bdi.json")` still reads a checkpoint and returns a
policy for `ArenaAgent`. Quality evaluation of a loaded policy is in
`agents.train.evaluate`; `--save-best` selects the best held-out checkpoint during
training, and `agents/checkpoints.py` finds it at game startup.

---

## 4. Observation and action contract

```text
Observation: own and opponent F/E/H, pressure, entry window, time, forms,
             reconnaissance confidence, weak point, busy/preparation
Action:      REST | WAIT | TREAT | WORK(form, fraction), form = force | info
Transition:  observation, action, reward, next_observation, done, next_actions
```

`ArenaAgent` is an automaton plus a policy. It does not store typed
energy: `energy_pool` is a projection of the single `E`, and `form` selects the work
channel. The `Policy` object must be able to:

- `act(observation, actions, explore=True) -> Action`;
- `observe(transition) -> None`;
- `state_dict()/load_state_dict()` for saving.

This is enough to plug in a future neural-network policy without changing
the game loop.

### Policy capacity and checkpoint versions (readiness issues No. 4–5)

The active set of policies in `agents/policies.py`:

| kind      | capacity                         | training                        | role                     |
|-----------|----------------------------------|---------------------------------|--------------------------|
| `bdi`     | linear weights 22×6              | online gradient over features   | baseline AI              |
| `qtable`  | table, key of 12 fields          | tabular Q(λ)-like TD            | baseline RL              |
| `mlp`     | tanh-hidden=16                   | online TD(0) + target network   | function approximation   |
| `duel-mlp`| 30 features, tanh-hidden=24      | online TD(0) + target network   | arena production agent   |
| `random`  | no weights                       | none                            | sparring/lower bound     |

`MLPPolicy` uses the same 22 features as `BDIPolicy`, is compatible with
`ArenaEnv`/`DuelEnv` and does not require PyTorch; `bdi`/`qtable` remain
baselines. The twentieth and twenty-first features are the observed environment
schedule (`env_pressure`/`env_season`); in the campaign they are neutral. The
twenty-second (slice A1) is the open environment vulnerability window
`env_window` (0/1): an own interest of `ArenaEnvironment`; outside the env
actor and in the campaign — 0.0. The nineteenth feature is the stable action
code (`action_feature_code()`): without it, in the campaign `inspect` and
`build_network` produced the same vector because both have `fraction=0`.

The checkpoint format is versioned: `CHECKPOINT_VERSION = 3` is written into the
`version` field of every `state_dict()`; files without the field are treated as v0
(`checkpoint_version()`). Migrations on load:

- v0 `QTablePolicy` — legacy keys 8/10 → 12 fields (missing
  sickness fields are filled with zero, collisions are averaged). Keys v1→v3 have not
  changed: the action code is already part of the key as a separate field.
- v0/v1/v2 `BDIPolicy` — a short weight vector is padded with zeros to 22
  (v2→v3: the 22nd slot `env_window` was added).
- v1/v2/v3 `MLPPolicy` — rows of `weights1` 18/19/21→22 are padded with zeros,
  so learned weights are preserved; an old checkpoint without a target network
  copies the online weights into the target rather than leaving random
  initialization.
- `duel-mlp` is versioned separately — `DUEL_CHECKPOINT_VERSION = 5`.
  Slice A9 expanded the vector from 26 to 30 features (fog, weak point,
  preparation, opponent statistics), so `v4/26` is padded with zeros to
  `v5/30`. The production file `checkpoints/duel_mlp_production.json` was retrained
  for `advantage_cost` (seed 1, 500 episodes, best episode 400,
  `updates=135780`); all 30 features are trained in it, there are no placeholder slots.
  Matrix N=50 (live arena, seed 100000): `bdi 33/0/17`,
  `qtable 39/10/1`, `random 50/0/0`; independent seed 200000 —
  `bdi 34/0/16`, `qtable 35/12/3`, `random 50/0/0`. Reproduction on
  seed 2 is weak (`bdi 0/14/16`), so the checkpoint was chosen by held-out;
  details — `ALGORITHMS.md` §6.7 and §8.6.

`load_policy` refuses to read files with a version above the supported one.
Old scales and early saves are not broken by this: migration happens only
in the memory of the loaded policy.

---

## 5. Limitations and the next step

- The legacy core `warfare_support.py` with contextual phases `WATER/FIRE/EARTH`
  has been removed; the full engine is available only in the archive
  `experiments/simulation.py` and is not an active game loop.
- `core41.arena` is a duel/arena, not a world. The campaign now uses
  `CampaignActor` with the same `E/F/H`: `E` is the daily action budget, `F` is
  `standing`, `H`/`sickness` are shared with the arena. Organizational scales
  (`power/cohesion/...`) remain legacy projections of the world and are not mixed with
  the arena; `CampaignEnv` (issue No. 6) connects them to training as a separate
  environment.
- Health/death are calibrated for the duel slice; disease, contact
  transmission and treatment are implemented in `core41` as a process and the sixth action
  `TREAT`. `health`/`sickness` are saved in the save and carried via
  `condition_state()`. The campaign has a daily slice of disease, death,
  organization grace collapse, role change and an infinite horizon. The environmental
  disease reservoir and acute wounds are closed by the first slice; persistent wounds
  are implemented by slice A2 (`wound`). The UI shows `H` and `sickness`; the
  production planner of the player's end-to-end loop is open (the intent queue, slots and
  `tick()` already exist).
- The `illness` multiplier and `sickness` coexist deliberately: `illness` sets
  the process sensitivity and overall damage, but does not double the damage from the current
  `sickness`. `SICKNESS_*`, `TREAT_ENERGY_FRACTION` and `CONTAGION_*` are part of
  `CALIBRATABLE`; the sides' disease is set by `--sickness-rl`/`--sickness-ai`.
- Real time exists in the arena (`SimulationClock`); the campaign gained a
  limited background/offline catch-up (`campaign/clock.py`) and planner slices 1–3
  — an intent queue with priorities, cancellation by condition and a
  policy for autonomous characters (`campaign/planner.py`), as well as
  intraday execution: `WorldEngine.tick()` plays the current day's slot queue
  without shifting the day, `end_day()` — the full daily cycle
  (debts → AI move → daily drift) with protection against double execution of
  intents (`campaign/world.py`, task A5 of axis A). The production planner
  (the player's end-to-end game loop on top of these primitives) is open.
- The environment actor `ArenaEnvironment` exists in the new runtime: with `with_env=True`
  it adds exhaustion/respite on schedule (`ENV_EVENT_INTERVAL`/
  `ENV_RELIEF_INTERVAL`), accounts for seasonality and asymmetry, and
  `ArenaMatch` and `BattlefieldModel` set `env` as a real object. `ArenaEnv` is
  `with_env=True` by default
  (train/serve alignment), `--no-with-env` — the control arm. The environment has
  its own economy and goal: `goal`/`collapse` are background events that
  change `work_bonus` and support, but **do not** end the match; the duel goes until
  death, capture or the step limit. This is a working slice, not a full environment
  economy: a full-fledged strategic environment policy
  (`force/defense/in_open`) remains open; persistent fighter wounds
  are implemented by slice A2 (`wound`).
- Logistics coefficients are closed in §2.11 (named
  `DEFAULT_SUCCESS_COEFFICIENTS`, per-action override); the units
  `E/F/W` and their losses are closed in §2.6, projections of old scales and the snapshot
  version — in §2.8.
- There is no PyTorch dependency; `MLPPolicy` is its own tanh-MLP (online TD(0)
  with a target network and periodic synchronization) without external libraries,
  `bdi`/`qtable` remain a linear/tabular baseline.
- The production checkpoint is found automatically (`agents/checkpoints.py`):
  `--checkpoint` outranks discovery, `checkpoints/best.json` → `latest.json` →
  fresh `*.json`, `--no-auto-checkpoint` disables it, `--list-checkpoints`
  prints candidates. For choosing the best checkpoint during training there are
  `--save-best`/`--best-every`/`--best-eval-episodes`; the strength matrix
  is computed via `agents.train.evaluate_matrix`.
- `UtilityAI` has not been removed: it is needed as a reproducible baseline.

The next engineering step is the production planner of the player's end-to-end loop,
the automatic career of the policy and the environment's own goals. Health
calibration after the migration must be repeated on the new policies (`mlp`) and on
long runs. Training readiness issues No. 1–7 are closed in order: ArenaEnv,
reward, self-play/eval, policy capacity, checkpoint versioning, CampaignEnv (including
the character's `E/F/H`), domain randomization. The first slice of §7 issues No. 28–31 is closed
(grace collapse, role change, infinite horizon without `win`, limited
background/offline catch-up); what remains — §7.0 `WORLD_CORE_MODEL.md`.
