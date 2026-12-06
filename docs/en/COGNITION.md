# Cognition layer: Soar and RiveScript

**Status:** current implementation. Soar and RiveScript run in the game; open
items are listed in §9.
**Date:** 2026-12-06.
**Related documents:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md),
[`DIALOGUE_NLG.md`](DIALOGUE_NLG.md), [`ALGORITHMS.md`](ALGORITHMS.md),
[`../history/SOAR_RIVESCRIPT_MIGRATION.md`](../history/SOAR_RIVESCRIPT_MIGRATION.md).

This document is the only current map of the cognition layer. It describes
where Soar and RiveScript live, which flags enable them, which JSON is the
source of truth, which artifacts are generated and what verifies behavior.
Migration history and rejected options are in
[`../history/SOAR_RIVESCRIPT_MIGRATION.md`](../history/SOAR_RIVESCRIPT_MIGRATION.md).

---

## 1. Layer boundaries

`campaign/cognition/` is the only place that imports Soar and RiveScript. The
rest of the code calls the facade and works with JSON contracts:

- `understand(text, session=..., topic=..., flags=...)` — understand an
  utterance without performing actions or changing the world;
- `decide(policy=..., candidates=..., needs=..., flags=...)` — choose an
  action through `legacy`, `shadow` or `soar`;
- `UtteranceFrame` — a typed, serializable result of understanding;
- `soar_bridge.v1` — the command protocol between Python and Soar;
- `GoldenCorpus` and parity metrics — the basis for comparing old and new NLU.

Layer rules:

1. JSON is the source of truth. `.soar` and `.rive` are generated artifacts
   and are not edited by hand.
2. Python is the only writer of world state. Soar and RiveScript return a
   decision/frame but do not change the game directly.
3. Any backend can be disabled: if a package is missing or an error occurs,
   the layer degrades to `legacy` with an explicit `unavailable` flag instead
   of silently substituting behavior.
4. Determinism is mandatory: Soar choices repeat the legacy order and
   tie-break, while randomness (`rng`) stays in Python.

---

## 2. Flags and modes

Flags, thresholds and timeouts live in `configs/cognition/backends.json` (the
English copy is `configs/en/cognition/backends.json`). The loader is
`campaign.cognition.load_flags()`.

| Flag | Allowed values | Shipping value | What it switches |
|---|---|---|---|
| `ai_backend` | `legacy`, `shadow`, `soar` | `soar` | NPC decisions, intentions, factions, reactions, RL |
| `nlu_backend` | `legacy`, `shadow`, `rive` | `rive` | utterance understanding |
| `dialogue_backend` | `legacy`, `shadow`, `soar` | `shadow` | plan and disclosure in pragmatics |
| `inference_backend` | `legacy`, `shadow`, `soar` | `soar` | dialogue logical inference |

The meaning of the modes is the same for all four flags:

- `legacy` — the previous Python path runs; Soar/RiveScript are not started;
- `shadow` — the legacy answer is primary, the new backend is computed
  alongside and compared; divergences go to the report;
- `soar`/`rive` — the new backend makes the decision; errors are not masked.

Additional keys:

| Key | Shipping value | Meaning |
|---|---|---|
| `shadow.record` | `false` | record shadow results |
| `shadow.compare` | `false` | include comparison in the report |
| `thresholds.accept` | `0.75` | confidence threshold for accepting a frame |
| `thresholds.clarify` | `0.45` | clarification threshold |
| `thresholds.fallback_rate_max` | `0.05` | allowed fallback share |
| `timeouts.decision_ms` | `200` | Soar decision budget |
| `timeouts.tick_ms` | `250` | tick/pool budget |

Environment variables override only the selected backend, not the thresholds:
`OZVERIN_AI_BACKEND`, `OZVERIN_NLU_BACKEND`, `OZVERIN_DIALOGUE_BACKEND`,
`OZVERIN_INFERENCE_BACKEND`, `OZVERIN_COGNITION_CONFIG`.

If the `soar-sml` package is not installed, `soar_available()` returns `False`;
`shadow`/`soar` modes downgrade to `legacy`, and the report marks
`unavailable=True`, `ok=False`. The RiveScript analogue is a missing
`rivescript` package: `RiveNlu` returns a `legacy` result with the same flag.
The `nlu_fallback_max` threshold is checked against
`NluReport.fallback_rate`.

---

## 3. Utterance understanding (NLU)

### 3.1. Pipeline

`campaign/cognition/nlu.py` is the facade. `understand()` selects the backend
and returns `UnderstandResult` with an `UtteranceFrame`, confidence and trace.
Frame stages:

1. normalization and lexicon;
2. syntactic parsing (ChartParser / grammar triggers);
3. meaning: intent, speech act, predicate, arguments, slots, referents;
4. confidence and the `accept`/`clarify`/`reject` decision;
5. a serializable frame without references to world objects.

`UtteranceFrame` (`frame.py`, `FRAME_VERSION = 1`) stores `id`, `text`,
`tokens`, `core`, `confidence`, `evidence` and the version. `Clarification`
and `Rejection` are alternative results. `frame_confidence()` assembles
confidence from the rules that fired.

### 3.2. Backends

| Backend | Module | Behavior |
|---|---|---|
| `legacy` | `nlu.py` (`LegacyNlu`) | wraps `ChartParser`, ellipsis and fallback into a frame |
| `shadow` | `nlu.py` + `nlu_backend.py` | the legacy answer is primary, RiveScript is computed alongside |
| `rive` | `nlu_backend.py` (`NluBackend`), `rive_runtime.py` (`RiveNlu`) | RiveScript selects the trigger and slots |

`NluBackend` maintains `NluReport`: `total`, `matched`, `fallback`,
`semantic_fallback`, `mismatches`, `recoveries`, `errors`, `elapsed_ms`,
`unavailable`, `last_error`. This is the public source of metrics for the UI,
the linter and tests.

### 3.3. RiveScript

**Compilation.** `campaign/cognition/rive_compiler.py` reads
`configs/dialogue/` (lexicon, grammar, paraphrases, actions, markers) and
writes:

- `configs/rive/dialogue.rive` — the generated scenario;
- `configs/rive/manifest.json` — `source_digest`, statistics, substitutions,
  triggers and warnings.

For English the source is `configs/en/dialogue/` and the artifacts are
`configs/en/rive/`. The compiler supports `--write` and `--check`; `--check`
proves that the artifact has not diverged from JSON.

The compiler builds:

- `! sub` — lexicon normalization (surface form → lemma);
- exact paraphrase, action and marker triggers with a ready logical form;
- grammar triggers with a rule template and slot roles (`<star>`);
- a manifest with grammar coverage.

Current shipping data (RU): 422 lexicon entries, 2056 substitutions,
95 triggers, 72 exact frames, 67 grammar rules (23 covered, 44 deferred),
63 paraphrases, 13 actions, 3 markers, 0 skipped frames. EN: 430 entries,
497 substitutions, 115 triggers, 68 exact frames, 105 rules (47 covered,
58 deferred), 63 paraphrases. Lexicon divergences (44 RU / 9 EN) remain with
the parser and are listed in `warnings`.

**Macros.** `campaign/cognition/rive_macros.py` registers object macros
`morph`, `entity`, `number`, `quality`. They work only with the lexicon, do not
call an LLM and do not change the world. `morph` normalizes tokens, `entity`
returns an entity id, `number`/`quality` parse numerals and qualitative
assessments.

**Execution.** `RiveNlu` loads the `.rive` file and manifest, picks a trigger,
gets `<star>` captures and assembles the frame:

- an exact trigger carries a ready logical form from the manifest;
- a grammar trigger carries a rule template and slot roles;
- `ChartParser` parses nested `S` slots and serves as a full fallback if no
  trigger is found or a slot is unresolved.

The engine is cached by mtime; on a load error the backend returns to legacy
parsing and increments `recoveries`.

### 3.4. Linter, corpus and parity

- `campaign/cognition/nlu_lint.py` — linter of the lexicon, triggers and
  ambiguities. It does not fail on unknown words by default: it shows which
  phrases will fall outside the vocabulary.
- `campaign/cognition/corpus.py` — `GoldenCorpus`, `CORPUS_VERSION = 1`.
  The corpus fixes `(seed, snapshot, input) → trace` and is not rewritten to
  match a result without a separate review.
- `campaign/cognition/corpus_builder.py` — builds and checks the corpus
  (`--write`/`--check`, `--seed`).
- `campaign/cognition/parity.py` — compares the semantic part of the frame
  (`core`): intent, speech act, predicate, arguments, slots, referents.
  Technical fields (`id`, `tokens`, `evidence`) are not part of exact
  comparison. `DecisionReport` compares action choices.

Current corpus: 144 frames (RU), 143 (EN), `configs/cognition/golden_corpus.json`
and `configs/en/cognition/golden_corpus.json`.

---

## 4. Soar decisions

### 4.1. Runtimes

| Runtime | Module | What it decides | Legacy analogue |
|---|---|---|---|
| `SoarNpcPolicy` | `soar_runtime.py` | NPC work by needs | `NeedPolicy` |
| `SoarAgent` | `soar_runtime.py` | long-lived agent with a JSON WM snapshot | — |
| `SoarNpcAgent`, `SoarNpcPool` | `soar_npc.py` | named NPCs and faction leaders with BDI memory | `Character` BDI |
| `SoarIntention`, `SoarIntentionPool` | `intention_runtime.py` | BDI intention choice; shared pool for crowds | `BDIState` |
| `SoarFactionPolicy` | `faction_runtime.py` | faction action/order | weighted roulette |
| `SoarReactionPolicy` | `reaction_runtime.py` | leader reaction to a report/threat | strict maximum |
| `SoarPragmatics` | `pragmatics_runtime.py` | dialogue plan and disclosure | Python choice |
| `SoarInference` | `inference_runtime.py` | forward chaining of dialogue rules | `InferenceEngine` |
| `SoarRlTrainer`, `RlPreference`, `SoarRlPolicy` | `soar_rl.py` | RL preferences and episode comparison | — |

`SoarIntentionPool` and `shared_intention(seed)` provide one shared agent for a
crowd; `SoarNpcPool` is limited by `npc_policy.agent_pool.max_agents`
(32 by default) and stores `max_beliefs`/`max_intentions`. Pools reuse agents
between turns: productions stay in Soar, input is replaced via `init-soar`,
and past WMEs do not accumulate.

Each runtime has a monitor (`IntentionMonitor`, `FactionDecisionMonitor`,
`ReactionDecisionMonitor`) that collects agreement with legacy, latency and
divergences. Reports go to `npc_outcome_report()` and `mass_npc_report()`.

### 4.2. Compilers

| Command | JSON source | Artifact |
|---|---|---|
| `python -m campaign.cognition.soar_compiler` | `configs/soar/decision.json` | `configs/soar/npc_policy.soar` |
| `python -m campaign.cognition.intention_compiler` | `configs/characters/bdi.json`, `configs/soar/intention.json` | `configs/soar/intention.soar` |
| `python -m campaign.cognition.faction_compiler` | `configs/soar/faction.json` | `configs/soar/faction.soar` |
| `python -m campaign.cognition.reaction_compiler` | `configs/soar/reaction.json` | `configs/soar/reaction.soar` |
| `python -m campaign.cognition.rl_compiler` | `configs/soar/rl.json` | `configs/soar/rl.soar` |
| `python -m campaign.cognition.pragmatics_compiler` | `configs/soar/pragmatics.json`, `configs/dialogue/disclosure.json` | `configs/soar/pragmatics.soar` |
| `python -m campaign.cognition.inference_compiler` | `configs/dialogue/rules.json`, `configs/dialogue/ontology.json`, `configs/soar/inference.json` | `configs/soar/inference.soar` |

All compilers support `--write`, `--check` and `--soar-dir`. `--check` compares
`source_digest` and fails if the artifact has diverged from the source.
`configs/en/soar/` is built from `configs/en/` with the same commands.

### 4.3. How determinism is preserved

- Python decomposes candidates into ready terms and passes numbers to Soar,
  not decisions.
- Soar selects a strict maximum: `epsilon-greedy` with `epsilon=0` turns
  `numeric-indifferent` preferences into argmax (Soar 9.6 uses softmax by
  default).
- Tie-break repeats the legacy order: candidate rank with a tiny negative step;
  for reactions — name order.
- Randomness (`rng`, `pick`, noise) stays in Python and is consumed in the same
  order as in legacy.
- For faction roulette Python computes cumulative bounds and `pick`; Soar
  selects the first candidate whose bound is not less than `pick`.

### 4.4. The `soar_bridge.v1` bridge

`campaign/cognition/soar_bridge.py` does not depend on how Soar is launched
(SML, subprocess, Tcl). Request:

```text
{version, agent_id, tick, snapshot_version, input}
```

Response:

```text
{version, commands, trace, timing_ms}
```

Commands: `say`, `act`, `clarify`, `remember`, `order`, `move`, `wait`.
`validate_command()` is the only admission point for commands; required fields
depend on the kind. Python sends a snapshot and accepts only validated
commands; Soar does not write to game state.

### 4.5. Working memory snapshot

`campaign/cognition/soar_snapshot.py`:

- `SNAPSHOT_SCHEMA = "soar_snapshot.v1"`, `SNAPSHOT_VERSION = 1` — a JSON
  mirror of one agent's `input-link`;
- `STORE_SCHEMA = "soar_snapshots.v1"`, `STORE_VERSION = 1` — a store of
  several agents;
- `validate_snapshot()` rejects an unknown schema and a version newer than the
  build; a known old version passes the migration table;
- `SoarSnapshotStore` reads/writes the store, `build_snapshot()` builds a
  snapshot, `load_wm()`/`load_wm_handles()` restore WM;
- restore always creates a clean agent, reapplies productions and loads WM, so
  repeated loading does not double WMEs.

Soar's native binary format is not used.

---

## 5. Dialogue backends

`campaign/dialogue/pragmatics.py` and `campaign/dialogue/inference_backend.py`
read the same `dialogue_backend`/`inference_backend` flags.

- Pragmatics: Python decomposes verified plans, the frame class and the
  disclosure policy input; Soar goes through three steps
  (`interpret-frame` → `select-plan` → `disclose`) and writes the decision and
  trace. Text synthesis stays in Python.
- Inference: Soar builds a forward closure of rules over facts; Python selects
  decisions from the closure in legacy order and cuts proofs with a repeated
  `(rule, arguments)`. Depth is limited by `^height`, so recursive rules
  terminate.
- Without `soar-sml` both modes downgrade to `legacy` with
  `unavailable=True`, `ok=False`.

---

## 6. Configs and data

| Path | What it contains | Who reads/writes |
|---|---|---|
| `configs/cognition/backends.json` | flags, modes, thresholds, timeouts | `campaign.cognition.load_flags()` |
| `configs/cognition/golden_corpus.json` | 144 recorded NLU frames | `GoldenCorpus`, `corpus_builder` |
| `configs/dialogue/` | lexicon, grammar, paraphrases, actions, rules, ontology, disclosure | `rive_compiler`, `inference_compiler` |
| `configs/rive/dialogue.rive` | generated RiveScript | `RiveNlu` |
| `configs/rive/manifest.json` | `source_digest`, statistics, triggers, warnings | `RiveNlu` |
| `configs/soar/*.json` | formulas, thresholds, selection parameters | Soar compilers |
| `configs/soar/*.soar` | generated productions | Soar runtimes |
| `configs/characters/bdi.json` | intention weights and coefficients | `intention_compiler` |
| `configs/dialogue/disclosure.json` | disclosure policy | `pragmatics_compiler` |
| `configs/dialogue/rules.json`, `ontology.json` | inference rules and depth | `inference_compiler` |

English copies live in `configs/en/` with the same structure. With
`language: en` loaders read the English tree; `configs/en/rive/` and
`configs/en/soar/` are built from English sources.

---

## 7. Commands

```bash
# Rebuild artifacts
venv/bin/python -m campaign.cognition.rive_compiler --write
venv/bin/python -m campaign.cognition.soar_compiler --write
venv/bin/python -m campaign.cognition.intention_compiler --write
venv/bin/python -m campaign.cognition.faction_compiler --write
venv/bin/python -m campaign.cognition.reaction_compiler --write
venv/bin/python -m campaign.cognition.rl_compiler --write
venv/bin/python -m campaign.cognition.pragmatics_compiler --write
venv/bin/python -m campaign.cognition.inference_compiler --write

# Check that artifacts have not diverged from JSON
venv/bin/python -m campaign.cognition.rive_compiler --check
venv/bin/python -m campaign.cognition.soar_compiler --check
venv/bin/python -m campaign.cognition.intention_compiler --check
venv/bin/python -m campaign.cognition.faction_compiler --check
venv/bin/python -m campaign.cognition.reaction_compiler --check
venv/bin/python -m campaign.cognition.rl_compiler --check
venv/bin/python -m campaign.cognition.pragmatics_compiler --check
venv/bin/python -m campaign.cognition.inference_compiler --check

# Corpus and linter
venv/bin/python -m campaign.cognition.corpus_builder --check
venv/bin/python -m campaign.cognition.nlu_lint
```

For the English tree add `--dialogue-dir configs/en/dialogue`,
`--rive-dir configs/en/rive` or `--soar-dir configs/en/soar`.

---

## 8. Tests

The cognition layer is covered by separate files:

- frame and facade: `test_cognition_frame.py`, `test_cognition_boundaries.py`,
  `test_cognition_backends.py`;
- NLU: `test_cognition_nlu.py`, `test_nlu_backend.py`,
  `test_cognition_rive.py`, `test_cognition_macros.py`,
  `test_cognition_lint.py`;
- corpus and parity: `test_cognition_corpus.py`,
  `test_cognition_corpus_builder.py`, `test_cognition_parity.py`;
- Soar: `test_cognition_soar.py`, `test_soar_bridge.py`,
  `test_soar_snapshot.py`, `test_soar_full_runs.py`,
  `test_cognition_soar_npc.py`, `test_cognition_crowd.py`,
  `test_cognition_intention.py`, `test_cognition_faction.py`,
  `test_cognition_reaction.py`, `test_cognition_rl.py`;
- NPC and dialogue: `test_npc_decisions.py`, `test_npc_policy.py`,
  `test_d6_pragmatics.py`, `test_d6_inference.py`, `test_d6_bridge.py`.

Quick check:

```bash
venv/bin/python -m pytest -q tests/test_cognition_*.py \
    tests/test_soar_*.py tests/test_nlu_backend.py \
    tests/test_npc_decisions.py tests/test_npc_policy.py
```

---

## 9. Boundaries and open items

- Soar and RiveScript are not mandatory dependencies: without the packages the
  game runs on `legacy`; this is normal degradation, not an error.
- New rules, phrases and weights are added to JSON, then artifacts are rebuilt.
  Manual editing of `.soar`/`.rive` is forbidden.
- `nlu_backend = rive` uses `ChartParser` as a fallback for nested slots; a
  complete abandonment of the legacy parser is not claimed.
- Open: full coverage of RiveScript grammar rules (23/67 in RU, 47/105 in EN),
  lowering the fallback share to `fallback_rate_max`, extending RL preferences
  and aligning shadow reports with production thresholds.
- Migration history, phases and rejected decisions —
  [`../history/SOAR_RIVESCRIPT_MIGRATION.md`](../history/SOAR_RIVESCRIPT_MIGRATION.md).
