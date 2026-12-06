# Technical debt: map and order of fixes

> **Date:** 2026-12-06. The document records debt in the code, not in the
> design. It complements [`TODO.md`](TODO.md) (open tasks only) and
> [`NARRATIVE_CONTENT_MAP.md`](NARRATIVE_CONTENT_MAP.md) (manual content
> editing). Closed items are removed from here and remain in git.

## 1. How it was measured

Without external linters, via AST and `grep`, so the numbers can be reproduced:

```bash
# крупные функции и широкие except
python3 - <<'PY'
import ast, pathlib
for p in pathlib.Path('campaign').rglob('*.py'):
    ...
PY
```

Measurement boundaries: `campaign/`, `core41/`, `view/`, `systems/`, `agents/`,
`main.py`; `venv/` and `__pycache__/` are excluded.

## 2. Summary

| Indicator | Value |
|---|---|
| Python files in the measurement scope | 261 |
| Broad `except Exception`/`BaseException`/`except:` | 106 |
| `TODO`/`FIXME`/`XXX`/`HACK` in code | 1 |
| Functions of 180 lines or more in the measurement scope | 20 |

## 3. Categories of debt

### 3.1. The narrative runtime invented facts

**Was.** `_advance_story_events()` passed only
`actor/target/rival/fallen/organization/rival_organization` into
`render_context`, while `EventTextGenerator.default_context()` filled in
`place`, `object`, `child`, `cause`, `amount`, `consequence` itself. As a
result, event text described places and things that do not exist in the
campaign.

**Done in this pass.**

- The list of fields is moved into data:
  `configs/campaigns/base/automata_defaults.json` → `story`.
- `story.interval_seconds` and `story.side` also became data instead of
  hard-coded constants.
- The `automata_defaults.schema.json` schema knows the `story` block.
- Added the `campaign/narrative_audit.py` audit: finds random slots, events
  without conditions, repeating events, ambiguous `cooldown`, unknown report
  slots, unknown posts and assets.
- `systems/events.py` understands `cooldown_days`/`cooldown_seconds`; the old
  `cooldown` remains seconds.
- Tests: `tests/test_narrative_audit.py`.

**Remaining.** Manual editing of 44 templates with `{place}` and 80 events
without conditions. This is content, not code; the map is in
[`NARRATIVE_CONTENT_MAP.md`](NARRATIVE_CONTENT_MAP.md).

### 3.2. Broad `except`

Measured on 2026-12-06: 106 handlers catch everything. The campaign core,
work, work handlers, presets, storage, strategy, perception and reports are
narrowed to specific exceptions (`KeyError`, `TypeError`, `ValueError`,
`OSError`, `ImportError`, etc.); data errors are logged at the boundary. In
this pass `view/screens/dialogue_chat.py` (6 of 7),
`view/app_support.py` (2), `view/support/save_system.py` (7) and
`campaign/automata_snapshot.py` (4) were narrowed; silent skips in storage
and snapshots now log a warning. The broad `except` left in
`dialogue_chat.py` sits only on the dialogue-answer boundary and already uses
`logger.exception`.

Remaining worst points:

| File | Broad `except` |
|---|---|
| `campaign/cognition/rive_runtime.py` | 6 |
| `campaign/dialogue/inference_backend.py` | 4 |
| `campaign/dialogue/pragmatics.py` | 4 |
| `view/screens/automata_screen_support.py` | 4 |
| `view/screens/campaign_codex.py` | 4 |
| `view/screens/world_screen_core.py` | 4 |

**Steps.**

1. `campaign/cognition/rive_runtime.py` and
   `campaign/dialogue/inference_backend.py` — frozen cognition, do not touch
   without a separate decision.
2. In UI screens, keep a broad `except` only at the rendering/loading
   boundary, with `logger.exception`.
3. Criterion: the number of broad `except`s drops, tests do not change.

### 3.3. Remaining large functions

The four largest functions of the campaign core are already split: `draw` — 11
lines, `load_snapshot` — 11, `_resolve_action` — 64, `_ai_action_weight` — 30.
The largest new part is `_apply_action_effect` — 115 lines. Outside this slice,
large functions remain:

| Function | Lines | What it does |
|---|---|---|
| `agents/train.py:main` | 362 | Training and evaluation. |
| `campaign/dialogue/knowledge.py:build_knowledge` | 352 | Dialogue knowledge assembly. |
| `campaign/dialogue/lint_base.py:_synthesis_problems` | 300 | Synthesis check. |
| `campaign/world.py:__init__` | 290 | World initialization. |
| `campaign/content_lint.py:check_faction` | 281 | Faction check. |
| `campaign/geometry.py:from_record` | 268 | Geometry parsing. |
| `campaign/dispatch_resolve.py:resolve` | 246 | Work resolution. |

`campaign/world_snapshot.load_snapshot` is already split by snapshot sections:
each loader is shorter than 120 lines, and the order of field application is
preserved. `campaign/preset._generate_strategy` (201) and `_generate_automata`
(169) are split into `_strategy_characters`, `_strategy_factions`,
`_automata_characters` and the shared `_preset_id_for`; the parent functions
are now shorter than 100 lines. `_generate` (97) and `_build_force` (118)
already meet the criterion.

**Steps.**

1. `agents/train.main` and `dialogue/knowledge.build_knowledge` — after the
   corresponding tests stabilize.
2. Further split `content_lint.check_faction` and `geometry.from_record` by
   data sections.
3. Criterion: each new function is ≤ 120 lines, behavior and snapshot do not
   change (golden tests).

### 3.4. Default values are smeared

`campaign/defaults.py` reads `automata_defaults.json`, but many modules keep
their own `*_DEFAULTS` in Python (`campaign/dispatch_support.py`,
`campaign/automata_support.py`). Some of them are a fallback for a missing
section, some are the real source of values.

**Risk.** Two sources of truth: editing JSON does not always change behavior,
and editing a Python constant bypasses the schema.

**Steps.**

1. For each `*_DEFAULTS`, answer: is this data or code?
2. Move data into `automata_defaults.json` and the schema.
3. Leave only an "empty" fallback (`{}`) in Python, so that a missing section
   is explicit.
4. Criterion: `content_lint` checks all real values.

### 3.5. Weak typing

In the campaign, `Mapping`, `Dict[str, dict]`, and `dict` without a schema
prevail. Field errors are caught at runtime and are often swallowed by a broad
`except`.

**Steps.**

1. Introduce `TypedDict`/dataclass for a report, event, snapshot — without
   changing JSON.
2. Start with `story_events` and `reports`, where fields are already stable.
3. Criterion: new fields do not appear without a declaration in the type.

### 3.6. Divergence between documentation and code

The documentation audit has already passed in a separate commit. Dynamic
numbers (tests, sizes) remain, and they cannot be kept in the text manually.

**Steps.**

1. Do not write the number of tests and lines in documents.
2. Refer to check commands, not to a result.
3. Criterion: `tests/test_docs_consistency.py` is green.

## 4. Order of fixes

| Priority | Task | Reason |
|---|---|---|
| P1 | Manual editing of `events.json` based on the audit | The player sees unrelated places and repeating crises. |
| P2 | Broad `except` in the UI and frozen cognition | Rendering/decision errors disappear silently. |
| P2 | Remaining large functions (`train.main`, `build_knowledge`, `check_faction`) | Hard to change behavior without regressions. |
| P3 | Types for `story_events`/`reports` | Fewer runtime errors. |
| P3 | Move default values into JSON | One source of truth. |

## 5. What not to touch

- `campaign/cognition/` and `configs/soar/` are unfrozen only for the RL+Soar
  hybrid: the online preferences of `RlPreference` shift the Soar evaluation.
  Other AI changes — by a separate decision.
- `campaign/npc_policy.py`, `campaign/dialogue/parser.py`,
  `campaign/dialogue/inference.py`, `configs/rive/` — AI is frozen: this is the
  legacy fallback and the parity reference.
- `docs/history/` — a historical record, do not rewrite.
- The event layer must not receive `effects`: this is the boundary of "the plot
  is a projection of the simulation".

## 6. Check after each step

```bash
venv/bin/python -m campaign.narrative_audit
venv/bin/python -m campaign.content_lint
venv/bin/python -m campaign.dialogue.lint
venv/bin/python -m compileall -q campaign view systems agents core41
venv/bin/python -m pytest -q <целевые тесты>
git diff --check
```

The full pytest — before a large commit, with
`SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`.
