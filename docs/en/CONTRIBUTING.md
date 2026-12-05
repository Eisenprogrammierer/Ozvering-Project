# Development process (brief)

The document answers the process questions of review (item D5) and records the
practice that has already taken shape. Changes to mechanics/architecture are
described in [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md), the reproducible
baseline of the legacy layer — in [`../history/BASELINE.md`](../history/BASELINE.md).
The project map by need (what to run, where the needed layer lives, which tests
to read) — in [`ONBOARDING.md`](ONBOARDING.md). The step-by-step practical
reference (launch, training, checks) — in
[`HOWTO.md`](HOWTO.md). The JSON content map —
[`CONTENT.md`](CONTENT.md).

## Language and commit messages

* Commit messages — **in Russian**. English/standardized (Conventional
  Commits) are **not required**.
* Recommended first-line form: `<type>: <short summary>`. Types used (based on
  actual history): `docs`, `refactor`, `measure`, `test`, `chore`, `fix`,
  `ci`, `arch`. The type is a guideline, not a strict rule.
* In the commit body — what and why, references to review items/`TODO.md`, and
  how it was checked.

## `CHANGELOG`

* **Not maintained** (it is too early for the project to keep a changelog).
  The role of the changelog is performed by `git log`,
  [`../history/BASELINE.md`](../history/BASELINE.md) and the "Change log"
  section of the review note (until it is moved to `TODO.md`).

## Branches and consistency of parallel work

Parallel branches (including agent branches `qwen-code…`, `review-…`) are
coordinated through **a single point of truth and verification**, not through
verbal agreements:

* **The 4-2-1 canon is `core41/`.** The campaign layer `campaign/` and the
  active arena use this core; `simulation.py` remains the legacy baseline and
  is not the active game flow. The model changes only in `core41/` (or in
  `campaign/` for campaign rules), documentation is synchronous with code.
* **`campaign/` is the day world**, `core41/` is the arena and automata. New
  campaign mechanics must not rewrite arena constants without recalibration.
* **Data-Driven content is `configs/`.** Node strategies, environment plans,
  story arcs, the labor market and biography are JSON; code reads them through
  loaders with an explicit error. New behavior is first described by a
  schema/field, then by code and a test.
* **CI** ([`../../.github/workflows/ci.yml`](../../.github/workflows/ci.yml))
  on every push/PR compiles the core/GUI/experiments and runs `pytest`.
  "Docs ↔ code" divergences are caught by `tests/test_docs_consistency.py`.
* **PR checklist**
  ([`../../.github/pull_request_template.md`](../../.github/pull_request_template.md))
  records mandatory checks (canon unchanged, constants synchronized,
  determinism, reflected in docs).
* Merge — through a PR with a CI run; a change to the canonical result
  (`run_batch(10)` = RL 1 / UtilityAI 9 / no capture 0) is justified and
  entered into `../history/BASELINE.md`.

## Plot, content and journal

* **The automata/free-life plot is a projection of the simulation.** Do not add
  authored `arc`, beat scenes, `choices`, `win_scene`/`lose_scene`,
  `variant_by`/`variants` for automata campaigns to data or code. The
  chronicle, episodes, starting briefing and finale are assembled from
  `AutomataCampaign.narrative` and state (`campaign/chronicle.py`,
  `campaign/world_briefing.py`). The invariant is
  [`NARRATIVE_INVARIANT.md`](NARRATIVE_INVARIANT.md).
* **The literary layer is language only.** Curated chronicle templates live in
  `configs/campaigns/base/chronicle_phrases.json`; they are filled with fields
  of an already computed episode and do not define what happens next. The file
  is checked by `python -m campaign.content_lint` (structure, categories,
  placeholders).
* **The free world is not limited by a chapter.** The production world
  `configs/worlds/agora_world.json` does not set `days`; `sandbox`/`realtime`
  enable an open story. Do not return "chapter horizon 30" to the briefing,
  epilogue or data.
* **The file journal is flag-controlled.** The single setting is
  `view/support/log_journal.py`, launch — `main.py --log` or
  `--log-file PATH`. Without the flag no file is created; each launch
  overwrites the journal, and its size is limited. Do not add local
  `FileHandler`s to modules.

## Code and documentation

* Public modules, classes and functions are accompanied by docstrings; inline
  comments are not used — the reasons for decisions are moved into docstrings
  and thematic documents, and old notes are collected in
  [`../history/code/INLINE_NOTES.md`](../history/code/INLINE_NOTES.md).
* Thematic documents (`WORLD_CORE_MODEL.md`, `CONTENT.md`,
  `CAMPAIGN_UI.md`, etc.) describe contracts, formulas and boundaries; legacy
  specifications — in `docs/history/` (`MODEL.md`, `BASELINE.md`, `UI.md`,
  `DESIGN_ADVANCED.md`);
  the historical symbol reference —
  [`../history/code/`](../history/code/README.md).
* Formatting — `black --line-length 79`; style — `pycodestyle` with settings
  from `setup.cfg`. Exceptions `E402`, `E203`, `W503` are recorded because of
  bootstrap imports in experiments and compatibility with `black`.
* New constants/thresholds either remain constants with a docstring or are read
  from the world config if calibration levers are needed. Do not add "magic
  numbers" to hot loops.
* Saves are versioned (`view/support/save_system.SAVE_VERSION`): changing the
  snapshot shape requires a migration and a test with an old file.

## Before submitting a PR

```bash
black --line-length 79 $(git ls-files '*.py')
venv/bin/python -m pycodestyle $(git ls-files '*.py')
venv/bin/python -m compileall -q core41 campaign agents view experiments tests
venv/bin/python -m pytest -q
git diff --check
```

The full checklist is in `.github/pull_request_template.md`.
