# How to play, train and contribute

A practical guide to the current state of the project. The canon of the ontology
and the boundaries of the implementation are in
[`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md); formulas and constants are in
[`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md) and
[`ALGORITHMS.md`](ALGORITHMS.md). If you are just entering the project and looking
for "what, where, how, why" for a specific need, start with
[`ONBOARDING.md`](ONBOARDING.md).

---

## 1. How to play

### 1.1. Installation and launch

You need Python 3 and a virtual environment from the repository root:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt   # pytest, pycodestyle
```

The main entry point is `main.py`. Without a flag it opens the modern campaign
client `view/`:

```bash
python3 main.py                  # campaign (modern client)
python3 main.py --automata       # automata editor
python3 main.py --fullscreen     # fullscreen mode
```

Useful flags: `--checkpoint PATH` (load a policy),
`--list-checkpoints` (show the checkpoints found without opening a window).

`-m` accepts a module name separated by dots, not a path. The commands
`python3 -m campaign/world` and `python3 -m core41/arena` fail with
`No module named ...`: the slash is a directory separator, not a package
separator. `campaign/world.py` and `core41/arena.py` are libraries, so the correct
`python3 -m campaign.world` and `python3 -m core41.arena` print a hint.
Launch: `python3 main.py --view` (the world); help and a core demo —
`python3 -m core41` and `python3 -m core41 --demo`.

### 1.2. First steps in the campaign

1. In the menu, choose a role and fill in the hero's identity; for `free_citizen`
   the archetype sets the starting office.
2. Choose a structure and an office. All available actions are visible; for
   unavailable ones the reason is shown (no authority, resource, level or
   suitable target).
3. Every day the hero has an action budget (`actions_left`). An action spends
   energy and resources; the "End day" button advances the day.
4. The world lives on its own: nodes and characters act according to their
   interests, and deferred intentions are executed by slots within the day.
5. Watch `standing` (reputation), the structure's legitimacy, health `H`,
   sickness and force `F`. Low reputation or legitimacy leads to a change of role
   rather than instant defeat; death occurs at `health <= 0`, while `force = 0`
   means a loss of influence.
6. Legitimacy is the organization's mainstay: below the role-change threshold it
   erodes cohesion, and deeper still, force; an empty treasury accelerates the
   erosion. Healthy legitimacy and a treasury gradually restore the scales, so a
   crisis that has set in can be stopped, but not ignored.

A career includes promotion, transfer, dismissal and voluntary resignation. Losing
an office without a replacement in `CampaignEnv` counts as a neutral ending, not a
defeat.

### 1.3. Time, background and saves

- In the daily world with an office, the active window advances via the "End day"
  button; in free mode time flows on its own.
- In the background, real seconds accumulate in `CampaignClock`
  (`SECONDS_PER_DAY = 86400`, i.e. a physical day at `1x`) and are converted into a
  limited catch-up (`MAX_CATCHUP_DAYS = 7`). Within a day, the clock opens slots
  `0..SLOTS_MAX`, so deferred intentions and the moves of autonomous nodes fire
  not only at the day boundary.
- Auto-pause turns on at death, critical health/sickness, a completed storyline and
  the absence of an office.
- After loading, the offline catch-up is limited by `saved_at` and
  `max_offline_days`.
- Saves live in the user data dir (`OZVERING_DATA_DIR`, otherwise the XDG
  `~/.local/share/ozvering/saves/campaign`), not in the repository tree.
- The save format is versioned (`SAVE_VERSION = 4`). Old snapshots migrate
  additively: v1→v2 gain the `node_strategy_state` and `environment_plan`
  containers, v2→v3 the party dialogue memory, v3→v4 the ability and work-log
  schemas, without losing the other fields. A file of a future version is loaded
  as is with a warning in the log, so rolling back a build does not destroy the
  save.

### 1.4. Checkpoints

Policies are loaded from `checkpoints/` automatically: first `best.json`, then
`latest.json`, then the freshest `*.json`. An explicit `--checkpoint` takes
precedence over auto-discovery, and `--no-auto-checkpoint` disables it.

If a file is corrupted or has an unsupported version, it is skipped; the game does
not crash. You can check the candidates with the command:

```bash
python3 main.py --list-checkpoints
```

---

## 2. How to train a policy

### 2.1. Basic loop

Training is launched by the `agents.train` module from the repository root:

```bash
venv/bin/python -m agents.train --episodes 500 --seed 0
```

By default it uses `ArenaEnv` — the same environment as the library arena
(`force`/`info`, `TREAT`, capture). The arena horizon is 2000 steps. For the early
duel slice:

```bash
venv/bin/python -m agents.train --episodes 500 --seed 0 --env duel
```

For the daily campaign (one agent, no opponent and no self-play):

```bash
venv/bin/python -m agents.train --episodes 100 --seed 0 --env campaign \
    --policy bdi \
    --world tests/fixtures/content/configs/worlds/agora_world.json
```

The `--world` flag points to a JSON world. Without the flag the environment takes
the production world `configs/worlds/agora_world.json`; a compact 43-node test
world lives in `tests/fixtures/content/`.

Campaign actions are `CampaignAction` (`END_DAY`, `TREAT_SELF` and ordinary
`WorldEngine` moves across all available addressees). The reward is
`campaign_reward()` from the deltas of position, organization, health and sickness
plus the terminal bonus of the outcome. The 30-day horizon is a training
truncation, not a defeat.

### 2.2. Useful flags

`agents.train` flags:

| Flag | Purpose |
|---|---|
| `--policy bdi\|qtable\|mlp\|random` | choose the policy to train |
| `--env arena\|duel\|campaign` | training environment |
| `--episodes N`, `--seed N` | run length and reproducibility |
| `--campaign-career` | open `seek_promotion`/`request_transfer`/`resign` |
| `--reward-profile legacy\|advantage\|advantage_cost` | arena reward formula |
| `--resume PATH` | continue training from a checkpoint |
| `--out PATH` | save the weights |
| `--eval-episodes N` | held-out strength matrix (0 — disable) |
| `--eval-checkpoint NAME=PATH` | explicit baseline for the matrix |
| `--domain-randomize` | domain randomization before an episode |
| `--save-best PATH`, `--best-every N` | save the best held-out checkpoint |

Calibration flags of `experiments/exp_campaign_calibration.py` (not
`agents.train`; examples — §2.3):

| Flag | Purpose |
|---|---|
| `--days N` | truncation horizon of the calibration run (not the chapter deadline) |
| `--drift-scale X` | multiplier for the pace of organizational drift (1.0 — canon) |
| `--deadline N` | storyline chapter deadline |
| `--dismissal-standing X` | reputation threshold for a change of role |
| `--dismissal-legitimacy X` | structure legitimacy threshold |
| `--collapse-grace N` | consecutive days below the threshold before collapse |

Example of a full run with saving and evaluation:

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
    --eval-episodes 50 --eval-seed 100000 \
    --eval-opponents bdi,qtable,random,mlp \
    --out saves/bdi.json --eval-out saves/eval.json
```

Training by default runs in self-play: both sides update their policies.
`--no-self-play` keeps the opponent as a fixed sparring partner. Evaluation never
calls `observe()` and never changes the weights.

### 2.3. Reproducibility and artifacts

- The seed sets both training and the domain draw; the same run is reproducible.
- Held-out evaluation by default runs on the canonical domain. An explicit
  `--eval-domain-randomize` averages it over the domain distribution.
- The arena production checkpoint is `checkpoints/duel_mlp_production.json`
  (`duel-mlp`, `v5/30`, `advantage_cost`). The N=50 matrix and known limitations
  are in `ALGORITHMS.md` §6.7 and §8.6.
- Campaign calibration:

```bash
venv/bin/python experiments/exp_campaign_calibration.py \
    --seeds 20 --days 30 --policies bdi,qtable-campaign,mlp \
    --world tests/fixtures/content/configs/worlds/agora_world.json
```

Without `--world` the script takes the production world
`configs/worlds/agora_world.json`; the flag is needed to explicitly point at a
fixture or another world. Arms for fine calibration:

```bash
# hard/soft drift and a different deadline
venv/bin/python experiments/exp_campaign_calibration.py \
    --seeds 20 --days 30 --policies bdi,qtable-campaign,mlp \
    --world tests/fixtures/content/configs/worlds/agora_world.json \
    --drift-scale 0.5 --deadline 20
# changed career/collapse thresholds
venv/bin/python experiments/exp_campaign_calibration.py \
    --seeds 20 --days 30 --policies bdi,qtable-campaign,mlp \
    --world tests/fixtures/content/configs/worlds/agora_world.json \
    --dismissal-standing 0.02 --dismissal-legitimacy 0.04 \
    --collapse-grace 3
```

The script changes nothing in the code: policies are warmed up on a separate
stream of seeds, and the metrics (wins, losses, `neutral`, truncations, role
changes, collapses) are printed to JSON and a table. The current numbers and the
interpretation of the arms are in `WORLD_CORE_MODEL.md` §2.3.4–2.3.6 and `TODO.md`.

### 2.4. Interpreting the results

- `truncated` — the training horizon, not a win and not a loss.
- `neutral` — a neutral chapter ending: the deadline passed without reaching the
  threshold, or an office was lost without a replacement.
- `dismissal` — a change of role, a career event, not a defeat.
- `collapse` — the collapse of an organization (`power`/`cohesion` below the
  threshold for `COLLAPSE_GRACE_DAYS` consecutive days).
- Compare matrices only with the same reward profile, seed and horizon: `qtable`
  is warmed up on the same profile as the main policy.

---

## 3. How to contribute

### 3.1. Before you start

1. Read [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) — when documents disagree, it
   has priority.
2. Check [`TODO.md`](TODO.md): the task may already be closed or have an adopted
   decision.
3. Do not change the 4-2-1 canon or the archival engine `experiments/simulation.py`
   without explicit justification: it is a reproducible baseline, not an active
   game flow.

### 3.2. Code rules

- PEP-8, line length **79** (`setup.cfg`, `pycodestyle`).
- Public modules, classes and functions have docstrings; the reasons for decisions
  are described in docstrings and topical documents, not in inline comments.
- New behaviour is accompanied by a test in `tests/`.
- Documentation stays in sync with the code: constants, thresholds and commands
  are updated in `WORLD_CORE_MODEL.md`, `ALGORITHMS.md`, `AGENTS.md` and `TODO.md`.
- Do not commit `saves/`, experiment artifacts or temporary files.

### 3.3. Checks before a commit

```bash
venv/bin/python -m pytest -q
venv/bin/python -m pycodestyle $(git ls-files '*.py')
git diff --check
```

A full run takes about 20–25 minutes. For a targeted check you can run individual
files, but the full set is required before a push. CI
([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)) compiles the
core/GUI/experiments and runs `pytest`; `tests/test_docs_consistency.py` catches
"docs ↔ code" discrepancies.

### 3.4. Commits and branches

- Commit messages are in Russian. The recommended form of the first line:
  `<type>: <short summary>` (`docs`, `fix`, `test`, `refactor`, `measure`,
  `chore`, `ci`, `arch`).
- In the body — what and why, references to `TODO.md`/review items and the way to
  verify.
- Work happens in a topical branch; merging goes through a PR with green CI.
- `CHANGELOG` is not maintained: its role is served by `git log`,
  `history/BASELINE.md` and `TODO.md`.

### 3.5. Where to add new content

- A new world, role or storyline — `configs/` and `campaign/`, without editing the
  engine, if the existing fields suffice. Working content already lives in
  `configs/`; a new storyline is added as a file `configs/storylines/<id>.json`
  together with `*_char.json`/`*_scenes.json`, a world as
  `configs/worlds/<name>.json`, a role as `configs/roles/<name>.json`.
- **Node strategies** — `strategies` directly in the world or a separate
  `*_strategies.json`. An id, node/target selectors, `horizon_days`, `goal` and
  `actions` weights are enough; the code does not change.
- **Environment plan** — a JSON with `goals` (`ratio`/`horizon`/`label`); the
  path is passed to `ArenaEnvironment(plan_path=...)` or
  `ArenaMatch(env_plan=...)`; an example is
  `tests/fixtures/content/configs/environments/agora_seasons.json`.
- **Labor market** — the `labor_market` block in the world: `rivals`,
  `refresh_days`, `structure_quota`, `quota`, `weights`. New fields are preserved
  in the config, so the extension does not break old worlds.
- A new mechanic — first a test and a section in `WORLD_CORE_MODEL.md`, then the
  code.
- A new experiment — `experiments/`, with a deterministic seed and JSON output;
  results are not committed unless it is a reference matrix.
- A new agent/policy — `agents/`, with `state_dict()`/`load_state_dict()`, a
  checkpoint version and an entry in `AGENTS.md` §4.

### 3.6. Data-Driven checklist

1. Add/change JSON in `configs/`.
2. Check loading with a targeted test (`load_world`, `load_storyline`,
   `load_environment_plan`) and the absence of "dangling" ids.
3. For a new mechanic, add a field to the validator and the docstring, not only to
   the content.
4. Update `docs/CONTENT.md` (folder map) and `docs/WORLD_CORE_MODEL.md`
   (formulas/thresholds) if the behaviour has become new.
5. Run `pytest`, `pycodestyle` and `git diff --check`; check saves on both an old
   save and the current one.

---

## 4. Common problems

| Symptom | What to check |
|---|---|
| `ModuleNotFoundError: pygame` | install `requirements.txt` and use `venv` |
| The game does not find a checkpoint | `--list-checkpoints`, the file version, `--checkpoint PATH` |
| The policy always chooses `END_DAY` | the campaign needs `campaign_features()`/`campaign_weights`; an arena checkpoint does not read `CampaignObservation` |
| The strength matrix is not comparable to the previous one | a different reward profile, seed, horizon or baseline warm-up |
| The campaign "hangs" without actions | no office (`attached=False`) or the storyline is finished; the clock is paused |
| A test fails only in CI | check the 79-character line length and `git diff --check`, then the full `pytest` |
