# TODO: open tasks only

> **Date:** 2026-12-08. Closed items are removed from the tracker; their history
> remains in git and in [`history/`](../history/). The canon and boundaries are
> in [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md).

## 0. Demo

- [ ] **After the demo:** playability and content (P1), infrastructure (P2) —
  see [`DEMO.md`](DEMO.md) §4 and the sections below.

## 1. Campaign, time and work

- [x] **Move the day world to the `core41` engine.**
  `campaign/core41_world.py` implements the world on `core41` automata
  4-2-1: nodes, offices, characters and actions are ``core41.Automaton``,
  ``core41.Work`` and ``core41.resolve_work``. The transitional facades
  (``free_facade``, ``free_characters``, ``free_time``) are removed; the
  compatible ``WorldEngine`` (``world.py`` + ``world_*.py``) and the
  ``world_campaign.py`` adapter remain for ``CampaignEnv``, parity tests and
  ``free_start_entry``. Criterion: a free game runs through
  `Core41WorldEngine`, and `test_free_mode.py` plus the parity tests are
  green.
- [ ] **Cancel coalitions as a free-mode layer.**
  `campaign/coalitions.py` is not used by `Core41WorldEngine`; coalitions
  are cancelled as a free-mode layer (decided by the author). The compatible
  `WorldEngine` keeps the layer.
- [ ] **Defer LOD indefinitely.**
  `campaign/lod.py` is not used in free mode; LOD implementation is deferred
  indefinitely. The compatible `WorldEngine` keeps the module.
- [ ] **Reject storyline chapters and finale scenes.**
  Storyline chapters and win/lose/neutral finale scenes are not
  implemented for free mode — project invariant. No victory or defeat
  scenes.
- [ ] Fill `assets/images/characters/` with real portraits; for now these are
  placeholders.

## 1.1. NPC cognition

- [ ] **W2a. Eval matrix and self-play for the NPC policy.** Compare the
  heuristic, `NeedPolicy` and trained checkpoints on identical seeds, record
  metrics and rollback rules. The RL+Soar hybrid is already enabled:
  `RlPreference` shifts the Soar evaluation when there are enough
  observations, and `rl_compare()` remains a diagnostic of the checkpoint
  table. The matrix is needed to decide when a checkpoint may replace a
  formula.

## 1.2. GOFAI dismantling (Phase 6)

- [ ] Remove `ChartParser` after proven language coverage and a stable
  `fallback_rate`.
- [ ] Remove `InferenceEngine`/`NeedPolicy` after abandoning legacy modes and
  degradation without Soar.
- [ ] Remove shadow flags after the dialogue comparison is complete.

## 1.3. Localization

- [ ] **Check the English build by hand.** The English lexicon, grammar,
  paraphrases, orders, fallback, corpus and Rive/Soar artifacts are built and
  covered by tests; what remains is a manual campaign run on a real display:
  menu, flags, dialogue, orders and saves.
- [ ] **Check language switching by hand.** Saving `language` in
  `settings.json` and restarting the process are covered by tests; a manual
  run on a real display is still pending.

## 2. Dialogue

- [ ] D3.2: extend the whitelist of 5 relations as P8/P9 progress.
- [ ] Rotation of connectives for a long paragraph (3+ junctions), if needed.
- [ ] **Content: replenish `order_words` and order phrases** from live player
  formulations; monitor `fallback_rate` and `unknown`. All 65 works are already
  reachable from dialogue (13 directly, 58 through orders).
- [ ] **Content: manual editing of `configs/systems/events.json`.** Events
  already appear during the campaign, but 80 of 97 have no `conditions`, 44
  templates use a random `{place}`, 9 events use the old `cooldown` field.
  Check: `venv/bin/python -m campaign.narrative_audit`. File and slot map —
  [`NARRATIVE_CONTENT_MAP.md`](NARRATIVE_CONTENT_MAP.md).

## 3. Priority for the coming week

1. Corpus of paraphrases and domain aliases — as the grammar grows.
2. Corpus of marker phrases for conversation modes: the tone already changes,
   the content of the reply — not always.
3. Common-sense facts: expand the curated layer and coverage of the runtime
   style hook.

## 4. Architecture (next steps)

- [ ] **Technical debt: work through the map.** Order and criteria are in
  [`TECH_DEBT_MAP.md`](TECH_DEBT_MAP.md). Done:
  `world_snapshot.load_snapshot` is split by sections, broad `except`s are
  narrowed in `dialogue_chat`, `app_support`, `save_system` and
  `automata_snapshot` (silent skips now log a warning),
  `_generate_automata`/`_generate_strategy` are split by data sections.
  Next steps: `train.main`, `build_knowledge`, `check_faction`; broad
  `except`s remain only at the boundaries of the UI, the snapshot and frozen
  cognition.

## 5. Production: P0

- [ ] **Give the world campaign a shippable finale. (content — owner)**
  A story with objective win/lose, a deadline, a finale screen and a return to
  the menu is needed. Currently `agora_world` is `sandbox: true` without a
  `storyline`, so free life is infinite. Criterion: a new game through the
  `free_citizen` role reaches `win`/`lose` in the engine, UI and test. The code
  part is closed: `apply_storyline_overrides` moves
  `sandbox`/`days`/`storyline` from the story into the world config without
  copying JSON.
- [ ] **Close the asset pipeline. (content/art — owner)**
  Enable real files through `configs/view/presentation.json`, remove the
  production dependency on procedural placeholders, add an audit of missing
  assets to the linter/CI. Criterion: the menu, scenes, portraits and items
  show real images; a missing file is caught by a check. The code part is
  closed: `view.ui.asset_audit` collects story references and
  `presentation.json` and is part of CI; what remains is to enable real files
  and turn off placeholders.
- [ ] **Bring UX to production quality.** Teaching the first actions, a goal
  for the current day, explaining consequences without laboratory scales,
  sound/speed/difficulty settings, save management, error handling without
  dropping to the console, string readiness for localization. Onboarding texts
  and scenarios are the content owner's; the code part is screens, settings,
  error handling and connection points.
  Done: quality wording of chance/consequences, sound/speed settings, save
  pages and delete confirmation, load/story-launch errors are shown on screen
  and do not crash the game.

## 6. Deferred by owner decision

- Long soak runs of hours — only on a separate command.
- Keep RL as is: a preference signal in Soar, without promotion to a
  standalone policy.
- Player inactivity in realtime is expected behavior: the player's side is not
  autopiloted.
- **Do not change content.** Worlds, stories, events, lore, dialogues, assets
  and balance data are edited by the owner; code must not add or rewrite game
  content. P0 content items are marked "content — owner".

## 7. Before commit

```bash
venv/bin/python -m pytest -q
venv/bin/python -m campaign.content_lint
venv/bin/python -m campaign.dialogue.lint
venv/bin/python -m compileall -q campaign core41 agents view tests
git diff --check
```
