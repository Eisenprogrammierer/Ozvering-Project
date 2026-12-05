# Ozvering-Project
My ideas

> **Source of truth for the project:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md).
> It fixes the target 4-2-1 ontology, the decisions taken, the boundaries of
> the current code and the documentation map. When documents disagree, the
> priority is determined by this source.
>
> **Where to start:** [`ONBOARDING.md`](ONBOARDING.md) — a map of the project
> by need: what to run, where the required layer lives, which tests and
> documents to read. **Demo:** [`DEMO.md`](DEMO.md) — quick start, a verified
> path and limitations.

# What
> **A hierarchical multi-agent Markov game with partial observability, structured symbolic state and reinforcement learning.**

A strategy game where absolutely all game entities are represented as finite
automata. The automata are based on the IPO architecture: inputs, processing,
outputs, state. Characters, as a special case of automata, are supplemented by
the BDI architecture. Entities exist in an environment represented as an
**open system-supersystem** (an all-encompassing IPO automaton of the same
codex; §12–14 of `docs/history/MODEL.md`). Every entity has two metrics:
the **`force`** metric — accumulated resource and objective function (maximizing
force), and the **`energy`** metric — a spendable reserve, a measure of the
ability to communicate work.

The interaction of automata reduces to the transfer of energy, during which
force increases or decreases. The type of energy is not stored and not
converted — it is a contextual phase of the automaton: the receptive input type
of the addressee is derived by a single law from its state (head/window/pool)
and the hidden output phase of the tick, while the output type is derived from
the chosen action of the sender. The probability of a successful transfer and
the power depend on the sender's input, the energy type and the amount of work.
Work is the amount of energy communicated at a particular moment.

# Mathematics
Pseudocode of the historical energy-transfer model; the specification is in
[`docs/history/MODEL.md`](../history/MODEL.md):
```python
regen      = floor(sqrt(force))          # energy pool replenishment flow each tick
energy     = pool                        # SPENDABLE reserve; cap: E_MAX_MULT * regen
work       <= min(pool, MAX_WORK, max(MIN_OUTPUT, force // 4))
force      : int (fractional rest/friction gains accumulate)
U(action)  = [delta + gamma * (reward(t)) | action]
# delta - action costs, gamma - discount (0<gamma<1), reward(t) - change of force at moment t

# Addressee input susceptibility — a Schmitt trigger with hysteresis
# (scale threshold, derived from the model's two metrics — adopted work w_adopt and force F):
ON(F)  = max(ON_MIN, ON_FRAC * F)        # accumulated pressure >= ON  => input open (window OPEN_TTL)
OFF(F) = OFF_FRAC * ON(F)                # pressure dropped below OFF     => input closed
# Open input: work return ~ w*m*GAIN_MAX; closed: ~ w*m*Y_SMALL (almost zero).

# Logistic rest gain:
rest_gain = MAX_REST_DELTA * (E/L) * (1 - E/L),  L = L_BASE + L_STEP * rest_units
# rest_units grow ONLY from force actually received on successful transfers.
```


# Campaign character and arena
The production character model lives in `campaign/agent_model.py`: BDI,
16 needs, 12 traits, 15 role divisions, morale and panic. The death of a
campaign character is calculated by health, the `force` metric — the influence of
the post. The legacy modules `warfare*.py`, `lod.py` and `PolicyAgent` have been
removed from the tree; the historical specification is preserved in
[`docs/history/WARFARE.md`](../history/WARFARE.md).

The library arena remains in `core41/` and `agents/`: `core41` automata,
`BDIPolicy`/`QTablePolicy`/`MLPPolicy` policies, checkpoint loading and
online learning. The game UI does not draw the arena: the automaton campaign
works through `campaign/automata.py`, and the day-based world — through
`campaign/world.py`.

The campaign client `view/` runs the active flows:

* **automaton campaign** — a faction-automaton acts on other automata
  through works, not companies; there are organs, sub-factions, source reports,
  BDI and a structured chronicle;
* **civic strategy "Charter of Agora"** — a legacy mode about a coalition and
  a city treaty, hidden from the ordinary role list;
* **day-based world `agora_campaign`** — an infinite sandbox of an
  officeholder on `WorldEngine`: time runs in seconds, there are career,
  relations and actions.

The military RTS campaign has been removed: the isometric field, `FrontGeometry`,
logistics, commander needs and traits, `ArmyPlan`, `CampaignEngine`/
`CampaignState` and the campaign clock are no longer shipped. `core41`
remains a library arena; the game UI does not draw it.

Experiments are in `experiments/` (run from the repository root); logs are not
stored in the repository — output is reproduced by running. The game journal
`operation_ozverin.log` is created only with `--log`/`--log-file`,
is overwritten on launch and is limited in size. The current reproducible
baseline (canonical run, balance matrix, limitations) is in
[`docs/history/BASELINE.md`](../history/BASELINE.md).
The real CI is [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)
(GitHub Actions): on every push/PR the core/GUI/experiments are compiled and
`pytest` is run (see below). Historical documents and legacy specifications are
in `docs/history/` (`MODEL.md`, `BASELINE.md`, `UI.md`,
`DESIGN_ADVANCED.md`, `WORK_MECHANIC_GAP.md`, `ideas.md`,
`simulation_v2_prototype.py`, Schmitt's PR doc
`PR_schmitt_hysteresis.md`, the review PR doc
`PR_review_code_and_documentation.md` and `REVIEW_OPEN_ISSUES.md`), marked with
status headers and not canonical; the canon is
[`docs/SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md), the current character model
is `campaign/agent_model.py`, the historical specification is
`docs/history/MODEL.md`.

# Running

```bash
python3 main.py                  # GAME: modern view client (campaign menu)
python3 main.py --automata       # EDITOR: graph automaton editor (JSON)
python3 -m organizations         # GENERATOR: analytic organizations -> JSON
python3 -m campaign              # ROLES/PRESETS: role catalog and test campaign
python3 -m campaign --generate --seed 7  # preset into the given --out path
python3 main.py --log            # file journal (overwritten on launch)
python3 main.py --log-file /tmp/game.log  # custom journal path
python3 main.py --list-checkpoints   # checkpoints without opening a window
pytest -q                        # the whole test suite (see below)
```

**The single entry point is `main.py`** (by default the modern `view/` client;
`--automata` — the automaton editor; `--fullscreen`/`-f`, `--checkpoint`,
`--checkpoints-dir`, `--log`/`--log-file` — additional flags).
Separate entry points are also preserved: `python3 -m view` (campaign) and
`python3 -m automata` (editor).

`-m` accepts a dotted module name, not a path. The entries
`python3 -m campaign/world` and `python3 -m core41/arena` are syntactically
invalid (Python looks for a module named `campaign/world`). `campaign/world.py`
and `core41/arena.py` are library modules: `python3 -m campaign.world` and
`python3 -m core41.arena` print a hint instead of launching the game.
To play: `python3 main.py --view` (the day-based world); a brief help and core
demo — `python3 -m core41` and `python3 -m core41 --demo`.
The campaign UI builds the world and campaign without the legacy combat layer;
details are in [`docs/CAMPAIGN_UI.md`](CAMPAIGN_UI.md).
A new game starts with the choice of a role: the distribution has five roles —
four leaders of lore campaigns (`empire_leader`, `republic_leader`, `cult_leader`,
`corporation_leader`) and a free citizen (`free_citizen`). After the personality
editor the leaders go into automaton campaigns, while `free_citizen` goes into
the day-based world `configs/worlds/agora_world.json`: the archetype sets the
starting office, the player acts in a world where all nodes move by themselves
according to their interests, resources and hierarchy. The `world_actor` role
with a full biography and automaton choice remains only in the test fixtures.
The seven domains — order, meaning, provision, status, knowledge, care and
exchange — are described in [`docs/WORLD.md`](WORLD.md). All available actions
are visible, including unavailable ones with an explicit reason; the actor,
target, level, office, powers, resources and context are checked. The career
includes promotion, transfer and dismissal. The legacy "Charter of Agora" flow
is preserved for old tests and saves; its role is marked `legacy` and is not
shown in the ordinary list.
**Game JSON content is partially included in the distribution.** Already present:
`configs/roles/roles.json` (five roles), `configs/storylines/` (storylines and
scenes), `configs/campaigns/` (templates and `base/`), `configs/systems/`
(environment, events, playwright), `configs/naming/` (names and policies),
`configs/content/` (UI content) and `configs/characters/` (12 traits,
16 BDI needs, 15 divisions and the hero's personality). Empty:
`configs/strategy/`, `configs/automata/`, `configs/environments/`,
`configs/presets/`, `configs/classes/`, `configs/view/`; they are filled by
files per [`docs/CONTENT.md`](CONTENT.md). The test set
lies separately in `tests/fixtures/content/` and is not considered production
content. Images in the campaign UI are procedural placeholders by default;
old JPG/PNG files are not used.
The editor uses its own
`automata/model.py`, `automata/storage.py` and `configs/automata/*.json`;
details are in [`docs/AUTOMATA.md`](AUTOMATA.md).

Tests ([`tests/`](../../tests/), `pytest` framework):

* the canon and its reproducibility (`test_canon.py`);
* check scripts with an exit code and determinism by `PYTHONHASHSEED`
  (`test_checks.py` → `exp_balance_ci.py`, `exp_hierarchy_depth.py`,
  `exp_retaliation_faithful.py`, `exp_domain_invariance.py`);
* consistency of the active documentation with the code and links
  (`test_docs_consistency.py`);
* new layers: entropy of meaning and lossy observability
  (`test_advanced.py`: determinism, monotonicity of `H`, "no rollback",
  hysteresis, quantization/delay, flags off = canon);
* the automata UI kit (`test_automata_ui.py`): library, canvas, inspector,
  saving and navigation; the graphical part is skipped without `pygame`;
* the campaign character (`test_lore_characters.py`, `test_archetypes.py`):
  16 needs, BDI, personality seed, traits and role divisions;
* the graphical automaton editor (`test_automata.py`, `test_automata_ui.py`):
  states/transitions, ids, initial/final flags, structure validation,
  JSON round-trip, undo/redo history, slug and storage CRUD, as well as a
  headless smoke test of the library, canvas, inspector and saving; the
  `automata.model` core does not import pygame;
* analytic organizations (`test_organizations.py`): 16 needs,
  density/energy/`N_eff`, thresholds 165/660/1485, the mix of leader and mass,
  participation economy and collapse, derived labels state/church/band/
  artel, generation and writing of valid JSON automata; the package does not
  import pygame; `test_organization_runtime.py` checks the social tick over
  living characters, one-way exit, collapse and phases;
* roles and campaign presets (`test_campaign.py`): role catalog,
  deterministic generation, the civic "Charter of Agora" preset and the
  legacy military polygon, characters/factions/organizations, environment,
  events, playwright, snapshot and save/load, CLI; without pygame;
* lore automaton campaigns (`test_automata_campaign.py`): four
  faction-automata, deterministic works, a detailed journal, refusal when
  resources are short, `score_assets`/`organization.runtime` data,
  deterministic `outside_jitter`, normalization of participation to the
  initial composition, return of participants, work cooldowns, `score_bias`,
  saving together with the RNG and absence of legacy wording in scenes;
* the shared world (`test_world.py`, `test_view_world.py`): seven domains,
  polities, hierarchy depth, a profile from biography, offices and refusal
  reasons, actor/target/level/powers/resources, actions of all nodes per turn,
  determinism, promotion/transfer/dismissal, the world snapshot and the
  day-based world flow up to `WorldScreen` (in tests through `world_actor`, in
  the distribution through `free_citizen`); the engine without pygame, the
  screen headless;
* the legacy civic strategy (`test_strategy.py`, `test_view_strategy.py`):
  available entities, actions, consequence forecast, cooldowns, determinism,
  victory/defeat, state snapshot and the `faction_leader` flow; the engine
  without pygame, the screen headless;
* the campaign UI shell `view/` (`test_gui_smoke.py`,
  `test_view_world.py`, `test_view_strategy.py`): the live loop menu →
  campaign, world screen, strategy and saves. The legacy RTS has been removed
  together with the military state, the campaign clock and its overlays.

The check scripts can also be run directly (exit code `0`/`1`):

```bash
python3 experiments/exp_balance_ci.py            # strategy balance (non-domination)
python3 experiments/exp_hierarchy_depth.py       # self-similarity of the codex at all tiers
python3 experiments/exp_retaliation_faithful.py  # fidelity of the retaliation estimate (A3)
python3 experiments/exp_domain_invariance.py     # domain invariance of the core
python3 experiments/exp_g1_keffect_window.py     # G1: window K_EFFECT (N=12 + N=40)
python3 experiments/exp_g2_profiles.py           # G2: profiles p<1 and their compensations
python3 experiments/exp_p1_rl_boost.py           # P1: the ceiling of tabular RL
python3 experiments/exp_health_calibration.py    # core41 health calibration
python3 experiments/exp_health_calibration.py --sickness 0.5  # calibration with sickness
python3 experiments/exp_health_calibration.py --sickness-rl 0.5 --sickness-ai 0.0
```

Dependencies: runtime — `pip install -r requirements.txt` (plots, experiments,
graphics engine); tests — `pip install -r requirements-dev.txt` (only `pytest`);
optional Soar for Phase 2 — `pip install -r requirements-soar.txt`
(only manylinux x86_64).
The review checklist is in
[`.github/pull_request_template.md`](../../.github/pull_request_template.md);
the development process (commit language, branches, CI, `CHANGELOG`) is in
[`CONTRIBUTING.md`](../../CONTRIBUTING.md).
A step-by-step guide "how to play / how to train / how to contribute" is
in [`docs/HOWTO.md`](HOWTO.md).

# Graphics layer (screens and watching a match)

The modern game shell is the **campaign client** [`view/`](../../view):
menu, role selection, automaton campaign, civic strategy, day-based world
and saves. The single entry point is
`python3 main.py`. There is no separate legacy `ui/` client any more: its UI kit
moved to `automata/kit/`, and the menu/narrative scenes were replaced by `view/`.
`pygame-ce` is required (recommended — correct fonts and Cyrillic):

```bash
pip install -e ".[dev]"       # or: pip install -r requirements-dev.txt
python3 main.py               # modern view client (starts at the menu)
python3 main.py --fullscreen  # fullscreen mode
python3 main.py --list-checkpoints            # checkpoints without a window
python3 main.py --checkpoint saves/bdi.json   # load a BDI policy into the day-based world
python3 main.py --log                               # journal to operation_ozverin.log
```

Building the distribution is described in
[`packaging/README.md`](../../packaging/README.md).

The legacy RTS campaign has been removed: the screen, isometric map, military
state and campaign clock are no longer shipped. The active modes are the
automaton campaign, the civic strategy and the day-based world. The library
arena `core41` remains for tests and policy training, but the UI does not
draw it. Assets are still placeholders `[ IMG: ... ]` / `[ PORTRAIT: ... ]`.

The target 4-2-1 slice and trainable agents are moved into `core41/` and
`agents/`: `core41` provides a single universal energy, handlers, `DuelEnv` and
the library arena runtime (`ArenaAgent`, `ArenaMatch`), while
`BDIPolicy`/`QTablePolicy` are the trainable policies. In the duel slice of
`core41` health is a separate state `S` (`H=100`): rest
`+0.78/tick` restores it, hunger `-0.20/tick` and damage overflow with a
coefficient of `0.25` after `F=0` reduce it; death occurs at `H<=0`.
The multipliers `aging/illness/stress/care` are set during training via
`agents.train --health-factors`. Sickness is the `sickness ∈ [0,1]` process:
without rest it progresses and deals damage, rest and `treat()` reduce it, the
initial value is `--sickness` (or separately `--sickness-rl`/`--sickness-ai`).
Treatment is the sixth action `TREAT` (six `CORE_ACTIONS`): policies see sickness
in `Observation`, and `TREAT` is offered only at `sickness > 0`. A successful
`force` contact can transmit sickness asymmetrically. `SICKNESS_*`,
`TREAT_ENERGY_FRACTION` and `CONTAGION_*` are calibrated via `--set`; `illness`
does not double the damage from current `sickness`. Acute sickness reduces work
success through `work_effectiveness` without changing the skill and `E` cost.
In the campaign, sickness, hero/character death and organization collapse run on
a daily step; character death occurs at `health <= 0`, while `force = 0` means
loss of influence. Conditions
are saved in the save. The duel
slice is calibrated (`experiments/exp_health_calibration.py`, §2.3.2–2.3.3 of
`docs/WORLD_CORE_MODEL.md`).

The active arena (A9) resolves the tick **simultaneously**: both actions are
chosen and paid for from the snapshot at the start of the tick, and success,
damage and treatment are resolved atomically, so a killed fighter strikes back.
Health limits attack (`HEALTH_ATTACK_FLOOR = 0.50`), `F` sets the work
throughput per tick (`FORCE_WORK_RATIO`), and a force strike with
`fraction >= 0.7` requires preparation: the first tick is `WAIT`/charge, the
second is the strike with `CHARGE_DAMAGE_BONUS`.
Observability is partial: fog (`fog=True`) hides the opponent's
`E/H/sickness/wound`, leaving `F`, pressure, openness and preparation visible.
Cheap `info` reconnaissance (`INFO_COST_FACTOR = 0.60`) deals no damage but
reveals hidden fields and sets a weak point, which `force` strikes harder
(`INTEL_ATTACK_BONUS`/`INTEL_DAMAGE_BONUS`). `--no-fog` in the calibration
experiment leaves a branch with exact knowledge. The arena reward
(`reward_delta`/`terminal_reward` in `core41/arena.py`) by default is
`advantage_cost`: real damage to the opponent and spent energy are paid for,
but not the restoration of `E/F/H`; removing one's own sickness `+1.0·Δsickness`,
infecting the opponent `+0.5·Δsickness`, terminal victory/defeat `±1.0`.
The `legacy` profile (`--reward-profile legacy`) preserves the previous formula.
The production checkpoint was retrained under `advantage_cost` (seed 1,
best episode 400): N=50 of the live arena — `bdi 33/0/17`, `qtable 39/10/1`,
`random 50/0/0`. Training — `python3 -m agents.train --episodes 500 --seed 0`
(by default `ArenaEnv` and self-play: both policies are updated; `--no-self-play`
leaves the opponent fixed). After training the CLI plays a held-out strength
matrix on separate seeds without updating the weights
(`--eval-episodes`, `--eval-seed`, `--eval-opponents bdi,qtable,random,mlp`;
`--eval-episodes 0` disables evaluation). Policy capacity grows through the
built-in `MLPPolicy` (tanh-MLP with online TD(0), a target network with periodic
synchronization and without external dependencies;
`bdi`/`qtable` are the unchanged baseline). Checkpoints are versioned
(`CHECKPOINT_VERSION = 3`; files without the field are
v0): on load QTable migrates legacy keys 8/10 → 12 fields, BDI and MLP
pad the weights to 22 features; an old MLP checkpoint without a target network
copies the online weights into the target; training can be resumed explicitly
with the flags `--resume`/`--resume-opponent` (for the game there is checkpoint
auto-discovery — see below). The day-based campaign is connected to
training via `CampaignEnv` (`--env campaign`, problem No. 6): a single agent,
a reward from position/organization/health/sickness deltas and a terminal bonus
of the outcome, the day horizon is truncation. Without `--world` the environment
takes the production world
`configs/worlds/agora_world.json`; the fixture
`tests/fixtures/content/configs/worlds/agora_world.json` is convenient for quick
runs. Open questions §7 No. 28–31 are, however, honestly
not closed. Domain randomization (problem No. 7): `--domain-randomize` before
each training episode (arena/campaign) draws a new domain — profiles
(`--profiles CANON,ZEALOT`), starting sickness (`--sickness-min/max`),
health factors with jitter (`--health-factors`, `--health-min/max`) and campaign
skill jitter (`--skill-jitter`); the draw is deterministic by the launch seed.
Held-out evaluation by default runs on a fixed canonical domain (the strength
matrix is comparable between runs); averaging over the distribution —
`--eval-domain-randomize`.
Held-out campaign evaluation — a single row "policy against the world"
(`opponent: "world"`), and horizon truncation counts as a draw, not a defeat.
In the library arena time runs on a second tick via
`core41.SimulationClock`: speeds `pause/1x/2x/4x/8x/16x`, auto-pause at
critical health, critical sickness and the end of a match, limited
catch-up after the window is minimized. `agents.load_policy(path)` determines
the checkpoint format;
`--checkpoint` loads a policy into the day-based world (hero autopilot). Without
an explicit flag the game finds a ready checkpoint itself
(`agents/checkpoints.py`: the `checkpoints/` directory,
order `best.json` → `latest.json` → a fresh `*.json`;
disable with `--no-auto-checkpoint`, inspect with `--list-checkpoints`).
Details and limitations are in [`docs/AGENTS.md`](AGENTS.md); active modules no
longer import the legacy engine. Saves, settings and journals are
in the user data-dir (`OZVERING_DATA_DIR`, otherwise the XDG
`~/.local/share/ozvering`). Details of the scene layer —
[`docs/history/UI.md`](../history/UI.md), engine history —
[`docs/history/GAME_ENGINE_CHANGES.md`](../history/GAME_ENGINE_CHANGES.md).

The exact reference of the current arena algorithms and Duel-MLP (tick order,
formulas, 30 features, TD(0), checkpoints and known discrepancies) —
[`docs/ALGORITHMS.md`](ALGORITHMS.md).

Detailed documentation of legacy mechanics, formulas, calibration parameters
and the tick protocol is in [`docs/history/MODEL.md`](../history/MODEL.md).
Modules and public APIs are accompanied by docstrings, and moved notes are
collected in the historical reference
[`docs/history/code/README.md`](../history/code/README.md) and
[`docs/history/code/INLINE_NOTES.md`](../history/code/INLINE_NOTES.md).
Formatting — `pycodestyle` with a line length of 79 (settings in `setup.cfg`).

A brief summary of the whole project (ontology, laws, layers, status) —
[`docs/SUMMARY.md`](SUMMARY.md).
An entry map by need — [`docs/ONBOARDING.md`](ONBOARDING.md).
A practical guide to running, training and contributing —
[`docs/HOWTO.md`](HOWTO.md).
JSON content and folders: what can be added, changed or deleted without code —
[`docs/CONTENT.md`](CONTENT.md).
Data-Driven expansion covers story arcs (`configs/storylines/` — they
are already in the distribution), long-term node strategies (`strategies` in the
world or a separate `*_strategies.json`), multi-phase arena environment plans
(`configs/environments/`) and the labour market (`labor_market` in the world).
For strategies, the environment and the labour market, data is added as JSON
files: the catalogs `configs/strategy/` and `configs/environments/` are empty in
the distribution. Saves are versioned (`SAVE_VERSION = 4`) and migrate
additively along the path 1→2→3→4.
The graphical automaton editor — [`docs/AUTOMATA.md`](AUTOMATA.md).

# Historical layers (experiments only)

The active layers do not use the legacy engine. Archived experiments in
`experiments/simulation.py` can still enable the flags:

* **lossy aggregation** — an aggregate `Observation` and a public window with
  a delay (`observability.py`);
* **entropy of meaning** — `H` over belief bins, the `H_cum` ratchet,
  heavy-tailed noise only on `beliefs` (`information.py`).

Decisions and MVP boundaries —
[`docs/history/DESIGN_ADVANCED.md`](../history/DESIGN_ADVANCED.md).
