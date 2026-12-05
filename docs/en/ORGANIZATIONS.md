# ORGANIZATIONS.md — analytical organization-supersystems

> **Status.** A pure Python core, a runtime layer and a JSON generator for the
> editor [`automata/`](../../automata). The layer does not import pygame and does
> not depend on the legacy combat core: the organization runtime works with
> campaign characters and does not require an arena.

## 1. What this is

`organizations/` derives an organization-supersystem analytically instead of
picking a ready-made template:

* **priority need** — one of 16 canonical needs (`campaign.agent_model.NEEDS`), as
  a mixture of the mass priority and the leader priority;
* **scale of satisfaction** — from the participants' energy and the density of
  ties;
* **organization level** — from the effective number of participants and the
  threshold 165;
* **economy of participation** — an organization lives as long as there are
  participants for whom its existence is beneficial; otherwise it dissolves;
* **universal functional chain** — contributions → good → distribution →
  coercion/legitimation → reproduction of participation;
* **label** "state", "church", "gang", "artel" — a derivative of the dominant
  function and the level, not a separate mechanic;
* **natural name** — derived from the function, the need and the level (`naming/`),
  not a hardcoded string `<label> — <need>`.

The same code yields a state with a priority of fear and a large scale, a church
hierarchy with a priority of spirituality, a gang with status and a small scale,
and a trade artel with hunger/thirst. What differs is the parameters and the names
of the states, not a set of hardcoded classes.

## 2. Model input

```python
Member(
    id="m001",
    needs={"fear": 0.85, ...},   # dissatisfaction 0..1, 16 needs
    urgency={...},               # need weight by personality; = needs by default
    energy=1.0,                  # character's energy_pool
    force=1.0,                   # character's force
)
Population(members=[...], links=[("m001", "m002", 0.8), ...])
```

For large homogeneous scenarios you do not need to materialize all edges:

```python
Population.complete(members, weight=0.85)   # density 0.85 without an edge list
```

Adapter to the existing character:

```python
member = Member.from_character(character)
# needs = character.needs
# urgency = character.weighted_urgency()
# energy = character.energy_pool
# force = character.force
```

`Member.urgency` affects the **priority** of a need (the BDI layer), while
`Member.needs` affects the **benefit of participation** (the size of the need).
This does not add new metrics to `Agent.state`: force and energy remain the two
canonical metrics.

## 3. Scale and levels

For an active set of `N` participants and a weighted graph of ties:

```text
ρ      = 2 · Σ w_ij / (N · (N − 1))          # density, 0..1
N_eff  = N · ρ                               # effective number of participants
S      = N_eff · mean(energy)                # scale of satisfaction
L      = ceil(sqrt(N_eff / 165))             # organization level
cap(L) = 165 · L²                            # level capacity
```

For `N = 1` the density is taken to be 1 (a single tie is not needed); for an
empty set `N_eff = 0`, `L = 0`, and the organization has dissolved.

| Level | Effective participants | Capacity |
|---|---|---|
| 1 | `0 < N_eff ≤ 165` | 165 |
| 2 | `165 < N_eff ≤ 660` | 660 |
| 3 | `660 < N_eff ≤ 1485` | 1485 |
| … | … | `165·L²` |

**Why 165.** This is the calibration point at which coordination entropy begins to
grow faster than the leader's force. In the first iteration it is not computed as a
separate runtime indicator: the equality `dH/dN = dF_leader/dN` at `N = 165` has the
closed-form consequence `L ~ sqrt(N_eff/165)`. If diagnostics are needed later,
`H` and `F_leader` can be added as observables without changing the law of the
level.

## 4. Priority need: leader + mass

For each need `p`:

```text
w_i          = energy_i · (1 + 0.5 · centrality_i)
π_mass[p]    = Σ_i w_i · urgency_i[p] / Σ_i w_i
π_leader[p]  = urgency_leader[p] / Σ_q urgency_leader[q]
π[p]         = (1 − λ) · π_mass[p] + λ · π_leader[p]
priority     = argmax_p π[p]
```

`λ = 0.35` by default: the mass sets the main agenda, the leader shifts it but does
not monopolize it. `λ` is configurable in `OrganizationParameters`; at `λ = 0` you
get pure mass, at `λ = 1` pure leader. Tie-breaking follows the canonical order of
`NEEDS`.

Centrality is the relative weighted degree:
`centrality_i = strength_i / max(strength)`.

## 5. Universal functions and labels

The seven functions are not organization classes:

| Function | What it produces |
|---|---|
| `order` | security, coercion, law |
| `meaning` | meaning, ritual, authority |
| `provision` | food, water, rest, supply |
| `status` | ranks, prestige, access |
| `knowledge` | knowledge, training, mastery |
| `care` | care, mutual aid, reproduction |
| `exchange` | exchange, contributions, market |

Function weights:

```text
m_k = normalize( Σ_p π[p] · A[k, p] + (L − 1) · B[k] )
```

`A` — semantic coefficients of a need (for example, fear gravitates to `order`,
spirituality to `meaning`, hunger/thirst to `provision`), `B` — a small shift toward
managerial functions as the level grows. This is not a table of ready-made
organizations: the same formula yields different structures for different `π` and
`L`.

The label is chosen by the dominant function and the level:

| Dominant | Level 1 | Level 2 | Level 3+ |
|---|---|---|---|
| `order` | gang | military detachment | state |
| `meaning` | sect | local church | church hierarchy |
| `provision` | trade artel | trading company | trade league |
| `status` | gang | clan | estate hierarchy |
| `knowledge` | circle | school | academy |
| `care` | mutual aid fund | community | care system |
| `exchange` | artel | guild | trade union |

The need defines the concrete good: fear — security, spirituality — meaning,
hunger — food, status — status, etc. The full dictionary is in
`organizations/needs.py` (`NEED_GOODS`).

## 6. Economy of participation

For participant `i`:

```text
d_i    = Σ_p π[p] · needs_i[p]                     # demand for priority goods
Q      = service_quality(L, mode_weights)          # quality of goods
B_i    = d_i · Q · (1 + 0.25 · centrality_i · ρ)   # benefit
C_i    = contribution_rate · (0.5 + 0.5·e_i/mean_e) # contributions
K_i    = 0.06 · m_order · (1 − 0.5·legit)
         · (1 − 0.5·centrality_i)                  # coercion risk
R_i    = 0.08 · (m_status + m_order)  (leader)     # leader's rent
O_i    = max(0, 0.30·d_i − 0.20·d_i·max(m))        # outside alternative
Δ_i    = B_i − C_i − K_i + R_i − O_i
```

A participant is **willing** if `Δ_i ≥ 0` and `d_i > 0`. Coercion does not create
willingness: it enters as the risk `K_i`; security/order enters as the benefit
`B_i` through `Q` and `d_i`. That is why a state can rest not only on fear of the
authority but also on fear of anarchy — if the benefit of security outweighs taxes
and risk.

The coefficients `Q`, `contribution_rate`, `legit` are derived from the modes:

```text
legit = clamp(0.5·m_meaning + 0.3·m_order + 0.2·m_status)
Q     = clamp(0.40 + 0.10·(L−1)
              + 0.25·legit + 0.15·m_provision
              + 0.10·m_care + 0.15·m_status)
r     = 0.05 + 0.12·m_order + 0.03·m_status + 0.04·hierarchy
```

**Participation fixed point.** Initially everyone is active. The metrics are
computed, then the unwilling are removed; for the new active set the metrics are
recomputed. The process repeats until a stable set. If not a single willing
participant remains, the organization dissolves (`dissolved = True`, `L = 0`). In
one iteration the exit is one-way: a participant who has left does not return. This
makes the analysis deterministic and terminating; re-entry is a runtime parameter
(`allow_rejoin`), and recruiting new participants is the next task.

## 7. Organization automaton

An active organization receives the same functional chain:

```text
Need
   → Mobilization (contributions)
   → Production of the good
   → Distribution
   → Coercion (on evasion)
   → Legitimation (justification of coercion)
   → Reproduction of participation
   → back to mobilization
```

Plus a crisis branch:

```text
Reproduction → Participation crisis → (reform | dissolution)
```

The names of the states are substituted from the analysis. For a state under fear:

* "Mobilization: taxes, labor and military service";
* "Production: security";
* "Coercion: apparatus of coercion";
* "Legitimation: legislation";
* "Reproduction: training of replacements".

For a church hierarchy under spirituality:

* "Mobilization: tithe and donations";
* "Production: meaning";
* "Coercion: church discipline";
* "Legitimation: dogma and authority";
* "Reproduction: reproduction of the clergy".

Transitions receive free-text `event`/`guard`; the editor does not interpret them,
but they show the conditions (share of priority, contribution rate, share of
willing, evasion, crisis). If there are no willing participants, a minimal automaton
of two states is generated: "Need: …" → "Dissolution: no willing participants".

The generated files use `version = 1`, unique `id`s, one initial and at least one
final state; `Automaton.validate()` is empty for them.

### 7.1 Natural name

`build_automaton(analysis, name=None, seed=None)` by default does not write
`<Label> — <need>` but calls `naming.NameGenerator`:

* class — `analysis.top_mode` (one of the seven functions);
* need — `analysis.priority_need` (selects the theme within the class);
* level — `analysis.level` (selects the lexical layer);
* seed — a stable SHA-256 of `analysis.to_dict()` without `assessments`.

Therefore the same analysis always yields the same name, while different
needs/scales yield different ones. An explicit `name=` completely overrides the
name, and `seed=` fixes the random choice. The CLI flag `--name-seed` does the same
for `python3 -m organizations` and `--write`.

The name is built by the grammar `[adjectives] head [genitive groups]
[phrase]`, with a mode of 2 words and a ceiling of 10; cases and agreement are
produced by `naming/morphology.py`. The full specification is in
[`NAMING.md`](NAMING.md).

## 8. Runtime layer

`organizations/runtime.py` turns a slice into a tick. `OrganizationRuntime` inherits
a local `_RuntimeBase` with the fields `force`, `energy_pool` and `members`; the
legacy arena environment is no longer loaded. The runtime works with any character
carrier that has `characters`, `broken` and `refresh_psychology()` (for example, a
campaign department).

```python
from campaign import agent_model as W
from organizations import OrganizationRuntime

org = OrganizationRuntime(
    "state",
    "red",
    characters=[
        W.Character("fighter-1", "red", seed=1),
        W.Character("fighter-2", "red", seed=2),
    ],
)
org.tick(turn=1)
print(org.snapshot())
```

Per tick the runtime:

1. assembles a `Population` from the living characters of the current slice (needs,
   `weighted_urgency()`, `energy_pool`, `force`);
2. builds the graph: by default a complete one with the weight `complete_weight`
   (0.8), or explicit `links` by participant id;
3. calls the same `OrganizationSolver` as the analytical CLI;
4. excludes the unwilling (by default the exit is one-way; `allow_rejoin=True`
   permits re-entry) and dissolves the organization if there are no willing
   participants;
5. applies soft effects to the **existing** character fields: closes needs by
   priority and functions, adds fatigue/hunger for a contribution, fear/anxiety for
   coercion risk, morale for legitimation and the leader's rent;
6. after the effects, refreshes the psychology of the departments and returns a
   snapshot with the tick's events.

The phases (`phase`) are an observable projection of the universal chain:
`mobilizing → producing → distributing → enforcing/legitimating → reproducing`.
`crisis` turns on when the share of willing participants falls below 50%,
`dissolved` — after dissolution. These are not new `Agent.state` metrics: the phase
and the events live in the runtime object.

Key parameters:

| Parameter | Default | Meaning |
|---|---:|---|
| `complete_weight` | `0.8` | density of the complete graph without explicit ties |
| `links` | `None` | explicit edges `(id, id, weight)` |
| `leader_id` | `None` | pin the leader by id/name |
| `apply_effects` | `True` | analysis only, without changing characters |
| `satisfaction_per_tick` | `0.03` | strength of need closure per tick |
| `contribution_cost` | `0.08` | fatigue/hunger for a contribution |
| `coercion_factor` | `0.5` | conversion of coercion risk into fear |
| `allow_rejoin` | `False` | one-way exit or re-entry |

`tick()` returns `snapshot()` plus the tick's `events`; `snapshot()` is a stable
snapshot for the calling layer, `public_snapshot()` is a slice without exact
weights and the identity of those who left.

The events `organization`, `organization_exit`, `organization_crisis` and
`organization_dissolved` accumulate in the runtime and end up in the tick snapshot.
The runtime is not tied to the legacy war simulation: the game layer calls `tick()`
itself and decides how to display the snapshot.

## 9. CLI and API

```bash
python3 -m organizations                 # table of four scenarios
python3 -m organizations --write         # write JSON to configs/automata/
python3 -m organizations --write --out /tmp/orgs
python3 -m organizations --scenario state_fear --json
```

```python
from organizations import (
    OrganizationSolver,
    Population,
    Member,
    build_automaton,
)

population = Population.complete([...], weight=0.8)
analysis = OrganizationSolver().analyze(population)
automaton = build_automaton(analysis)
print(automaton.to_dict())
```

Writing to the editor:

```python
from automata.storage import AutomataStore
from organizations import save_automaton

store = AutomataStore("configs/automata")
save_automaton(analysis, store, "my_state")
```

## 10. Reference scenarios

`python3 -m organizations` outputs. `N₀` is the initial population, `N_active` the
willing after the fixed point; `N_eff = N_active · ρ`:

| Scenario | N₀ | N_active | ρ | N_eff | L | Need | Dominant | Label |
|---|---:|---:|---:|---:|---:|---|---|---|
| `state_fear` | 900 | 811 | 0.85 | 689.4 | 3 | fear | order | state |
| `church_spirituality` | 900 | 856 | 0.80 | 684.8 | 3 | spirituality | meaning | church hierarchy |
| `gang_status` | 80 | 73 | 0.90 | 65.7 | 1 | status | status | gang |
| `trade_artel_hunger` | 120 | 109 | 0.85 | 92.6 | 1 | hunger | provision | trade artel |

In each scenario some participants are "free riders" with zero needs. They receive
no benefit and leave, so the share of willing is below 100%: this is not decoration
but the work of the participation fixed point.

The same priority at a different scale yields different labels: spirituality at
`N_eff = 24` — "sect", at `N_eff = 684.8` — "church hierarchy". This is verified by
a test, not by a table in the code.

## 11. Tests

```bash
python3 -m pytest -q tests/test_organizations.py tests/test_organization_runtime.py
python3 -m compileall -q organizations automata main.py
```

`tests/test_organizations.py` checks the analytical core and the generator:

* that the 16 needs match `campaign.agent_model.NEEDS`;
* density, centrality, `N_eff`, `S` and the thresholds 165/660/1485;
* the mixture of leader priority and mass (including the pure modes `λ = 0/1`);
* the exit of the unwilling, dissolution at zero willing and a weak need;
* the four derived labels and the change of label with scale;
* the validity, reachability and JSON round-trip of the generated automata;
* CLI writing to `AutomataStore` and the absence of a pygame import.

`tests/test_organization_runtime.py` checks the runtime:

* the local runtime base without a legacy environment and the application of
  effects to the 16 canonical needs without new metrics;
* the determinism of phases and ticks;
* the one-way exit and dissolution without willing participants;
* the tick events and the shape of `snapshot()`/`public_snapshot()`;
* independence from the legacy war simulation.

## 12. Boundaries

* 165 is a calibration constant; an explicit formula for entropy/leader force is
  not computed in the runtime.
* `λ = 0.35` and the coefficients `A`, `B`, `Q`, `r` are calibratable inputs of the
  model, not empirically measured laws.
* The analysis of a single slice is static: it is the participation fixed point on
  the current population. The runtime repeats the slice every tick, but does not
  create new characters, does not recruit those who left and does not model
  migration between organizations.
* One organization per population; competition between organizations, an external
  enemy and legitimacy feedback are the next tasks.
* The runtime effects are deliberately soft and use only the existing
  needs/morale/BDI fields. There are no new fields in `Agent.state`; the
  organization remains an optional add-on.
* The labels are illustrative: "state" is not a separate template with hardcoded
  states. Any combination of modes and level yields its own structural chain.
* The generated JSON can be opened and edited in `automata/`; a repeated `--write`
  overwrites the slugs with the same name.
