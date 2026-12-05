# Source of truth for the project

**Status:** the main project document and navigation map. The decisions below
are agreed with the project author. Implementation of the target model has
begun: there is a vertical slice `core41`, the active arena runtime, the layer
of trainable agents `agents` and the dialogue layer `campaign/dialogue/`; the
full migration of the world is not yet complete.

**Date:** 2026-11-19.

**Formulas:** exact formulas, units, examples and code references are collected
in [`FORMULAS.md`](FORMULAS.md). This document gives only a summary and a route
to them.

**Role of the document.** This is the top level of truth for the project's
goals, ontology and boundaries. If documents diverge, the following order
applies:

1. **Project decisions and target ontology** — this document.
2. **Detailed target world model** — [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md),
   if it does not contradict this document.
3. **Current behavior of legacy code** —
   [`../history/MODEL.md`](../history/MODEL.md),
   [`../history/BASELINE.md`](../history/BASELINE.md) and the tests, until the
   code is ported to the target model.
4. **Current campaign flow** — [`WORLD.md`](WORLD.md); this is a description of
   the current implementation, not the target world.
5. **History and reviews** — [`../history/`](../history/); they record the past
   and are not canon.

You must not silently change code to match a document or a document to match
code. A change to canon is a separate change: first this document and/or
[`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md), then code, tests and the other
documents.

---

## 0. Navigator: need → route

This section exists so that from a single need you can immediately understand
**which layer to read, where to change code, where the data is and how to
verify it**. Row format:
`need` → `layer` → `code` · `configs` · `tests` · `document`.

### 0.1. Understand the project and its boundaries

| Need | Where to go |
|---|---|
| Understand what the project is and what its ontology is | §1–§3 of this document; [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md) |
| Understand where the current implementation is, where the target is, and where legacy is | §4 and the status table in §6 |
| Understand how formulas are computed | [`FORMULAS.md`](FORMULAS.md); [`ALGORITHMS.md`](ALGORITHMS.md) |
| Understand what is already done and what is open | §7 (only open items), §9; [`TODO.md`](TODO.md) |
| See the history of decisions, not canon | [`../history/`](../history/) |

### 0.2. Run and see the game

| Need | Layer | Code · configs · tests · document |
|---|---|---|
| Set up the environment and run | entry | `main.py`, `view/` · — · `test_gui_smoke.py` · [`ONBOARDING.md`](ONBOARDING.md), [`DEMO.md`](DEMO.md), [`HOWTO.md`](HOWTO.md), `README.md` |
| Run a specific mode | entry | `main.py --view/--automata` · — · `test_view_strategy.py` · [`ONBOARDING.md`](ONBOARDING.md) §1.4 |
| Enable the file log | entry | `main.py --log` / `--log-file PATH`, `view/support/log_journal.py` · — · `test_logging_setup.py` · [`ONBOARDING.md`](ONBOARDING.md) §5.8 |
| Play the automata campaign | campaign | `campaign/automata.py`, `campaign/fractal.py`, `campaign/faction_state.py`, `campaign/preset.py` · `configs/campaigns/`, `configs/characters/` · `test_automata_campaign.py`, `test_automata_network.py` · [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) |
| Play the daily world of an official | world | `campaign/world.py`, `view/screens/world_screen.py` · `configs/roles/`, `configs/storylines/`, `configs/worlds/agora_world.json` · `test_campaign.py`, `test_world.py`, `test_view_world.py` · [`WORLD.md`](WORLD.md) |
| Play a free resident without a mandate | world | `configs/roles/roles.json` (`free_citizen`), `configs/storylines/agora_campaign.json`, `configs/characters/archetypes.json`, `view/screens/archetype_select.py` · `campaign/world.py` (`profile_from_identity`), `view/app.py` (`_free_start_entry`, `_save_world_game`) · `test_free_mode.py`, `test_archetypes.py`, `test_player_avatar.py` · [`WORLD.md`](WORLD.md) §1 |
| Library duel (arena) | arena | `core41/arena.py` · `configs/content/` · `test_health.py`, `test_core41.py` · [`AGENTS.md`](AGENTS.md), [`ALGORITHMS.md`](ALGORITHMS.md) |
| Talk to an agent in chat | dialogue | `view/screens/dialogue_chat.py`, `campaign/dialogue/` · `configs/dialogue/` · `test_dialogue.py`, `test_d1_dialogue.py`, `test_d5_registers.py`, `test_d5_style_hints.py`, `test_view_dialogue_chat.py` · [`DIALOGUE_NLG.md`](DIALOGUE_NLG.md), [`../history/CHAT_STYLES_PLAN.md`](../history/CHAT_STYLES_PLAN.md) |

`-m` takes a module name separated by dots, not a path. `python3 -m campaign`
launches the roles/presets CLI, `python3 -m core41` shows the core help and
demo. The entries `python3 -m campaign/world` and `python3 -m core41/arena`
are syntactically invalid; `campaign/world.py` and `core41/arena.py` are
libraries, so `python3 -m campaign.world`/`-m core41.arena` only print a hint.
The game is `python3 main.py --view`.

### 0.3. Change combat, health and the arena

| Need | Layer | Code · configs · tests · document |
|---|---|---|
| Damage, health, death | core | `core41/model.py` (`HEALTH_*`, `apply_force_damage`, `tick_health`) · — · `test_health.py` · [`FORMULAS.md`](FORMULAS.md) §3 |
| Sickness, wound, contagion | core | `core41/model.py` (`SICKNESS_*`, `WOUND_*`, `transmit_sickness`) · — · `test_sickness.py` · [`FORMULAS.md`](FORMULAS.md) §3 |
| Success probability | core | `core41/model.py`, `success_probability()` · action coefficients in content · `test_math_model.py` · [`FORMULAS.md`](FORMULAS.md) §2 |
| Actions, preparation, pressure | arena | `core41/arena.py` (`CORE_ACTIONS`, `work_amount`, `resolve_pair`) · — · `test_core41.py` · [`ALGORITHMS.md`](ALGORITHMS.md) §4 |
| Capture and match outcome | arena | `core41/arena.py`, `check_capture()` · — · `test_core41.py` · [`FORMULAS.md`](FORMULAS.md) §4 |
| Arena reward and profiles | training | `core41/arena.py`, `reward_delta()` · — · `test_core41.py` · [`FORMULAS.md`](FORMULAS.md) §5 |
| Arena environment, seasons, windows | arena | `core41/environment.py` · `configs/environments/` (empty) · `test_environment.py` · [`ALGORITHMS.md`](ALGORITHMS.md) §2.4 |
| Typed work payload | core | `core41/payload.py`, `core41/types.py` · — · `test_payload.py` · [`ALGORITHMS.md`](ALGORITHMS.md) |
| Composite automaton | core | `core41/composite.py` · — · `test_composite.py` · [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md) |

### 0.4. Train, evaluate and connect a policy

| Need | Layer | Code · configs · tests · document |
|---|---|---|
| Train an arena policy | training | `agents/train.py`, `agents/policies.py`, `core41/env.py` · — · `test_train_cli.py` · [`AGENTS.md`](AGENTS.md) §3 |
| Train a campaign policy | training | `agents/train.py --env campaign --world PATH`, `campaign/env.py` · `configs/worlds/agora_world.json` (production) · `test_campaign_env.py` · [`AGENTS.md`](AGENTS.md) §3 |
| Add a new policy type | training | `agents/policies.py`, `agents/__init__.py` · — · `test_core41.py`, `test_train_cli.py` · [`AGENTS.md`](AGENTS.md) §4 |
| Load/find a checkpoint | training | `agents/checkpoints.py`, `agents/__init__.py` · `checkpoints/` · `test_checkpoints.py` · [`AGENTS.md`](AGENTS.md) §3 |
| Understand features and checkpoint versions | training | `agents/policies.py`, `core41/env.py` · — · `test_core41.py` · [`ALGORITHMS.md`](ALGORITHMS.md) §5–6 |
| Domain randomization and held-out | training | `agents/train.py` · `configs/content/combat_defaults.json` · `test_train_cli.py` · [`AGENTS.md`](AGENTS.md) §3 |

### 0.5. Change the automata campaign

| Need | Layer | Code · configs · tests · document |
|---|---|---|
| Factions, organs, works | campaign | `campaign/automata.py`, `campaign/preset.py` · `configs/campaigns/*.json`, `configs/campaigns/base/lore_factions.json` · `test_automata_campaign.py` · [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) |
| Work: capability → `Work` → handler | campaign | `campaign/work.py`, `campaign/handlers.py`, `campaign/work_trace.py`, `campaign/effects.py` · `configs/campaigns/base/handlers/*.json` · `test_automata_campaign.py` · [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) §3 |
| Organ network and interactions | campaign | `campaign/fractal.py` · `links` field in `configs/campaigns/base/lore_factions.json` · `test_automata_campaign.py`, `test_automata_network.py` · [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) §3.2 |
| Derived faction assets | campaign | `campaign/faction_state.py` · `faction_state` in `configs/campaigns/base/automata_defaults.json` · `test_automata_campaign.py` · [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md) §3 |
| Player knowledge: map and metrics | campaign | `campaign/intel.py`, `campaign/automata_support.py` (`_build_world_map`), `campaign/automata_reports.py` (`refresh_intel`, `mark_report_read`) · `map` block in `configs/campaigns/base/lore_factions.json` · `test_intel.py`, `test_campaign_reports_overlay.py` · [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) §2, [`AUTOMATA_GEOMETRY.md`](AUTOMATA_GEOMETRY.md) §6.4, [`CAMPAIGN_UI.md`](CAMPAIGN_UI.md) |
| Character BDI, bands, health | campaign | `bdi.py`, `campaign/agent_model.py` (`Character`), `campaign/actor.py`, `campaign/character.py`, `campaign/routine.py` · `configs/characters/bdi.json` (`bands`, `neglect_health`, `death`), `bdi_routine` in the world · `test_bdi.py`, `test_automata_campaign.py`, `test_world_needs.py` · [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md) §1, [`../history/NEEDS_AND_ACTION_DURATION_PLAN.md`](../history/NEEDS_AND_ACTION_DURATION_PLAN.md) |
| NPC policy over BDI | campaign | `campaign/npc_policy.py` (`NeedPolicy` — fallback decision, `LEGACY_ROLE = "decision-fallback"`), `campaign/automata_ai.py` (`npc_outcome_report`), `campaign/npc_decisions.py` (`NpcDecisionMonitor`, `job_diversity`) · `ai_model.npc_policy` (`backend`, `backends`, `timeout_ms`, `tick_timeout_ms`) in `configs/campaigns/base/automata_defaults.json` · `test_npc_policy.py`, `test_npc_decisions.py` · — |
| 16 needs and 15 divisions | campaign | `organizations/needs.py`, `campaign/divisions.py`, `character_traits.py` · `configs/characters/bdi.json`, `configs/characters/divisions.json`, `configs/characters/traits.json` · `test_organizations.py`, `test_divisions.py`, `test_people.py` · [`ORGANIZATIONS.md`](ORGANIZATIONS.md), [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md) §1–§2 |
| Events and their conditions | campaign | `systems/events.py` · `configs/systems/events.json` · `test_events_runtime.py`, `test_automata_campaign.py` · [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md) §4 |
| Pace, actions, speeds | campaign | `campaign/defaults.py` · `configs/campaigns/base/automata_defaults.json` · `test_automata_campaign.py` · [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) |
| Outcomes, defeat, collapse | campaign | `campaign/automata.py` · campaign template · `test_automata_campaign.py` · [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) |
| Campaign AI and priorities | campaign | `campaign/automata.py` · campaign template · `test_automata_campaign.py` · [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) |

### 0.6. Change the daily world (`free_citizen`/`world_actor`)

| Need | Layer | Code · configs · tests · document |
|---|---|---|
| Nodes, offices, world actions | world | `campaign/world.py`, `campaign/actions.py` · `configs/worlds/agora_world.json`, `configs/worlds/actions/*.json`, `configs/campaigns/forms.json`, `configs/worlds/agora_strategies.json`, fixtures · `test_world.py`, `test_action_catalog.py`, `test_world_primitives.py`, `test_items.py`, `test_free_mode.py` · [`WORLD.md`](WORLD.md), [`CONTENT.md`](CONTENT.md) |
| World canon of forms: kinds, social strata, personality sections, skills, circles | world | `campaign/canon.py` (single source), `campaign/world_support.py` (re-export) · skill labels and world data in `configs/worlds/*.json` · `test_canon.py` · [`WORLD.md`](WORLD.md) |
| Character `E/F/H`, BDI and action budget | world | `campaign/actor.py`, `campaign/character.py`, `campaign/routine.py`, `campaign/projections.py` · `bdi_routine` in `configs/worlds/agora_world.json` · `test_projections.py`, `test_campaign_energy.py`, `test_world_needs.py` · [`WORLD.md`](WORLD.md) |
| Relations and obligations | world | `campaign/relations.py`, `campaign/obligations.py` · — · `test_campaign_relations.py` · [`FORMULAS.md`](FORMULAS.md) §2.3 |
| Values and coalitions | world | `campaign/values.py`, `campaign/coalitions.py` · `values`/`coalitions` blocks of the world · `test_campaign_values.py`, `test_campaign_coalitions.py` · [`FORMULAS.md`](FORMULAS.md) §8 |
| Economy, poverty, credit | world | `campaign/economy.py` · `economy` block of the world · `test_campaign_economy.py` · [`FORMULAS.md`](FORMULAS.md) §7 |
| Planner and autonomy | world | `campaign/planner.py`, `campaign/control.py` · — · `test_campaign_planner.py`, `test_campaign_control.py` · [`WORLD.md`](WORLD.md) |
| Log and LOD | world | `campaign/logbook.py`, `campaign/lod.py` · `logging`/`lod` blocks · `test_campaign_logbook.py` · [`WORLD.md`](WORLD.md) |
| Drift, collapse, role change | world | `campaign/world.py` (`_apply_organizational_drift`, `_check_dismissal`) · world thresholds · `test_campaign.py`, `test_campaign_clock.py` · [`FORMULAS.md`](FORMULAS.md) §6 |
| Background and offline catch-up | world | `campaign/clock.py` · — · `test_campaign_clock.py` · [`WORLD.md`](WORLD.md) |
| Story chapter and finale | world | `campaign/world.py` (`_check_storyline`) · `storyline` block · `test_story_arcs.py` · [`WORLD.md`](WORLD.md) |
| Career and labor market | world | `campaign/world.py` (`office_options`) · `labor_market` block · `test_campaign.py` · [`WORLD.md`](WORLD.md) |
| Node strategies | world | `campaign/node_strategy.py` · `configs/worlds/*_strategies.json` · `test_node_strategy.py` · [`CONTENT.md`](CONTENT.md) |

### 0.7. Change content without code

| Need | Where to go |
|---|---|
| General JSON and loader map | [`CONTENT.md`](CONTENT.md) |
| Player roles | `configs/roles/roles.json`, `configs/characters/archetypes.json`, `campaign/roles.py`, `campaign/identity.py`; tests `test_campaign.py`, `test_archetypes.py` |
| Controlled character (avatar) | `campaign/avatar.py`, `campaign/preset.py` (`select_player_character`), `campaign/automata.py` (`avatar_character`, `avatar` snapshot), `view/screens/character_select.py`; test `test_player_avatar.py` |
| Storylines and scenes | `configs/storylines/` (`storyline_tags`, metadata and `gameplay`), `configs/worlds/scenes/`; `view/support/storyline.py`, `campaign/scenes.py`; automata-campaign storyline — `campaign/chronicle.py` and `AutomataCampaign.narrative`; tests `test_view_world.py`, `test_storyline_flex.py`, `test_narrative_emergence.py`, `test_scene.py` |
| Campaign worlds | `configs/worlds/agora_world.json` (production), `configs/worlds/agora_strategies.json`; `campaign/world.py::load_world`; the `bdi_routine` block enables daily needs |
| Hero biography and personality | `configs/worlds/biography.json`, `configs/characters/identity.json`, `configs/characters/archetypes.json`; `campaign/identity.py`, `campaign/world.py::profile_from_identity`, `test_identity.py`, `test_archetypes.py` |
| Character traits | `configs/characters/traits.json`; `character_traits.py`; `test_people.py` |
| Character BDI | `configs/characters/bdi.json`; `bdi.py`, `campaign/agent_model.py` (`Character`), `campaign/actor.py`, `campaign/character.py`, `campaign/routine.py`; `test_bdi.py`, `test_automata_campaign.py`, `test_world_needs.py`; [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md) §1 |
| 15 divisions | `configs/characters/divisions.json`; `campaign/divisions.py`; `test_divisions.py`; [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md) §2 |
| Faction asset formulas | `configs/campaigns/base/automata_defaults.json` → `faction_state`; `campaign/faction_state.py`; `test_automata_campaign.py` |
| Environment, events, playwright | `configs/systems/`; `systems/`; `test_systems.py`, `test_events_runtime.py` |
| Names and naming policies | `configs/naming/`; `naming/`; `test_naming.py`, `test_people.py`; [`NAMING.md`](NAMING.md) |
| Orders, documents, dialogues, time | `configs/content/`; `view/support/content.py`; `test_content_pipeline.py` |
| Dialogue: lexicon, grammar, plans, styles, discourse, counterfactuals | `configs/dialogue/`; `campaign/dialogue/loader.py`; `test_dialogue.py`, `test_d5_registers.py`; [`DIALOGUE_NLG.md`](DIALOGUE_NLG.md) |
| Dialogue action registry | manual `configs/dialogue/actions.json` (including `markers` for orders, threats and promises) + projection `campaign/dialogue/projection.py`; `test_d6_actions.py`, `test_dialogue_projection.py` |
| Speech acts | `configs/dialogue/social.json`, `grammar.json`, `lexicon.json`; `test_d4_social.py`, `test_d7_social.py`, `test_d7_social_acts.py` |
| Dialogue answer kinds | `configs/dialogue/answer_kinds.json`; `campaign/dialogue/answers.py` (`answer_handler_name`); `test_answer_registry.py` |
| World adapters | `campaign/perception.py` (`WorldView`, `AutomataCampaignAdapter`, `WorldEngineAdapter`, `SceneAdapter`); `configs/dialogue/world.json.adapters`; `test_world_adapters.py` |
| Relations and emotional axes | `campaign/relations.py`; `relation_axes`/`relation_effect_weights`/`relation_effect_limit` blocks of the world; `target`/`relation_axes` effects in `configs/worlds/actions/`; `test_relation_axes_config.py` |
| Common-sense facts | `configs/knowledge/commonsense/` (`schema.json` with `style_hints`, `speech_acts.jsonl`, `mode_markers.jsonl`, `social_causes.jsonl`, `entities.jsonl`; `raw/` — raw LLM dumps); `campaign/commonsense.py`; `python -m campaign.commonsense --check`; console command `/смысл`; runtime style hook in `DialogueSession`; paraphrase corpus with `"source": "commonsense"`; `test_commonsense.py`, `test_d5_style_hints.py`, `test_d7_console.py` |
| Live action bridge | `campaign/dialogue/bridge.py` (`ActionBridge`, `ActionResult.work`/`.trace`); `campaign/actions.py` (`build_spec_work`, `improvised_work`); `test_d6_bridge.py` |
| Cognitive facade and AI migration | `campaign/cognition/` (`understand`, `decide`, `UtteranceFrame`, `soar_bridge.v1`, `GoldenCorpus`, parity, `rive_compiler` with `grammar_patterns`, `RiveNlu` with `report`, macros, `nlu_lint`, `corpus_builder`, `soar_compiler`, `intention_compiler`, `faction_compiler`, `reaction_compiler`, `pragmatics_compiler`, `inference_compiler`, `SoarNpcPolicy`, `SoarIntention`/`IntentionMonitor`/`SoarIntentionPool`, `SoarFactionPolicy`/`FactionDecisionMonitor`, `SoarReactionPolicy`/`ReactionDecisionMonitor`, `SoarAgent` with `soar_snapshot.v1`/`soar_snapshots.v1`, `soar_npc` (`bdi_memory`, `SoarNpcAgent`, `SoarNpcPool`), `SoarInference`, `NluBackend`, `InferenceBackend.for_knowledge` for counterfactuals), `campaign/dialogue/state.py` (`ConversationState.to_dict/restore`) and `campaign/dialogue/stores.py` (`DialogueMemoryStore`, `DialogueStateStore`), `campaign/npc_decisions.py` (`NpcDecisionMonitor`), `mass_npc_report`/`intention_report` in `automata_characters.py`; `configs/cognition/backends.json` (including `fallback_rate_max`) and `golden_corpus.json`; generated `configs/rive/` and `configs/soar/`; flags `ai_backend`/`nlu_backend`/`dialogue_backend`/`inference_backend` and `npc_policy.backend`/`backends`/`agent_pool`, `character_agency.tick_budget_ms`, `faction_policy.backend`/`backends`, `reaction_policy.backend`/`backends`; `test_cognition_*.py`, `test_soar_full_runs.py`, `test_d2_state.py`, `test_soar_snapshot.py`, `test_d6_pragmatics.py`, `test_d6_inference.py`, `test_nlu_backend.py`, `test_npc_decisions.py`, `test_soar_bridge.py`; [`../history/SOAR_RIVESCRIPT_MIGRATION.md`](../history/SOAR_RIVESCRIPT_MIGRATION.md) |
| Editor automata | `configs/automata/*.json` (directory empty); `automata/storage.py`; `test_automata.py` |

### 0.8. Change names and naming policies

In brief: the Empire — European names only, Germanic more likely than other
European ones; the Republic — mostly ordinary names without nicknames and
epithets, with a rare fantasy theme; the Trade Planet — any names without
nicknames and epithets; the Cult — religious nicknames only. A male character
gets only male names, a female one — only female names. Full specification and
alias table — [`NAMING.md`](NAMING.md); code — `naming/people.py`,
`configs/naming/policies.json`; tests — `test_naming.py`, `test_people.py`,
`test_lore_characters.py`.

### 0.9. Change the UI

| Need | Where to go |
|---|---|
| Campaign UI `view/` | `view/app.py`, `view/screens/`, `view/ui/`; [`CAMPAIGN_UI.md`](CAMPAIGN_UI.md); tests `test_view_strategy.py`, `test_view_world.py` |
| Interaction model | `interaction/` (the screen was in the removed `ui/`); [`INTERACTION.md`](INTERACTION.md); `test_interaction.py` |
| Automata editor | `automata/`; [`AUTOMATA.md`](AUTOMATA.md); `test_automata_ui.py` |
| Assets and placeholders | `assets/`, `configs/view/presentation.json` (not in the distribution); `test_gui_smoke.py` |

### 0.10. Saves, snapshots, compatibility

| Need | Where to go |
|---|---|
| `view/` saves | `view/app.py`, `view/support/save_system.py` (`SAVE_VERSION = 4`); test `test_save_system.py` |
| Product metrics and dead ends | `view/support/product_metrics.py` (local, opt-in `OZVERING_METRICS=1`), `view/support/playability.py` (read-only check of available actions); `test_product_metrics.py`, `test_playability.py` |
| World and automata-campaign snapshot | `SCHEMA_VERSION = 3` (avatar, `entity_ref`/obligations, scene, outcome window); `migrate_snapshot()`; `WorldEngine.to_dict()/load_snapshot()`; `test_projections.py`, `test_migrations.py` |
| Content without Python | `test_content_without_python.py`; `configs/schemas/` and `campaign/content_schema.py`; `content_lint`; `test_content_lint.py`, `test_content_schema.py` |
| Campaign stability | `test_campaign_golden.py`; `tests/fixtures/golden/empire_seed13.json` |
| Perception and provenance | `campaign/perception.py`; `build_knowledge(view=...)`; `configs/dialogue/world.json` block `perception`; `test_perception.py`, `test_provenance.py` |
| Transfer of `health/sickness/wound` | `core41/model.py` (`condition_state`, `load_condition`); `test_health.py`, `test_sickness.py` |
| Checkpoint versions | `agents/policies.py`, `agents/checkpoints.py`; `test_checkpoints.py`; [`AGENTS.md`](AGENTS.md) §4 |

### 0.11. Build, package, verify

| Need | Where to go |
|---|---|
| Packaging | `packaging/`, `packaging/README.md` |
| All tests | `venv/bin/python -m pytest -q`; map below in §0.14 |
| Style | `venv/bin/python -m pycodestyle`; `setup.cfg` (`max-line-length = 79`) |
| Compilation check | `venv/bin/python -m compileall core41 agents campaign automata naming systems organizations interaction view` |
| Documentation consistency | `tests/test_docs_consistency.py`, `tests/test_docs_core41.py` |

### 0.12. Package map

| Package/file | Role | Status |
|---|---|---|
| `main.py` | single entry point | active |
| `core41/` | 4-2-1 core: `Work`, `Automaton`, arena, environment, clock, payload | active slice |
| `agents/` | policies, training, checkpoints | active |
| `campaign/` | automata campaigns (work: `work.py` → `handlers.py` → `work_trace.py`, projections `effects.py`, open forms/actions `actions.py`, source reports `dispatch.py` + `dispatch_*.py`, engine `automata.py` + `automata_*.py`), daily world (`free_citizen`/`world_actor`: `world.py` — facade, implementation in `world_*.py`), local scenes `scenes.py`, daily routine `routine.py`, qualitative levels `qualitative.py`, audit `audit.py`, perception `perception.py`, item automata `item_automaton.py`, free clock `free_clock.py` | active |
| `campaign/dialogue/` | deterministic dialogue: parser, inference, plans, synthesis, styles, discourse, comparisons, counterfactuals, speech acts; `ChartParser`/`InferenceEngine` — explicit deep fallback (`LEGACY_ROLE = "deep-fallback"`) | active |
| `campaign/cognition/` | cognitive facade: `understand`/`decide`, `UtteranceFrame`, `soar_bridge.v1`, golden corpus, parity; the only place for future Soar/RiveScript imports | active foundation |
| `automata/` | automata editor | active tool |
| `naming/` | names and titles | active tool |
| `systems/` | environment/events/playwright | active tool |
| `organizations/` | organization supersystems, 16 needs | active tool |
| `interaction/` | domain-neutral interactions | active tool |
| `view/` | campaign UI | active |
| `campaign/agent_model.py` | campaign character: BDI, traits, morale, panic, role divisions; death by health | active production |
| `experiments/simulation.py` | archival copy of the full legacy engine (`RLAgent`, `play_game`, `run_batch`) | experiments archive |
| `observability.py`, `information.py` | observability and entropy for archival experiments | archive |

### 0.13. Config map

| Directory | What is in the distribution | Loader |
|---|---|---|
| `configs/roles/` | `roles.json` — 5 roles (4 leaders + `free_citizen`) | `campaign/roles.py` |
| `configs/storylines/` | 5 storylines + scenes (4 lore ones + `agora_campaign`), each with `storyline_tags`; the `mode` field (`free`/`chapter`/`auto`) sets the launch, and the role's `story_mode` overrides it. The 4 lore ones have only metadata and a `gameplay` scene, the storyline is assembled from `AutomataCampaign.narrative`; `agora_campaign` has `mode: free`, `world_briefing` + `world`, without a chapter and `days` | `view/support/storyline.py`, `view/app_storyline.py`, `campaign/chronicle.py` |
| `configs/campaigns/` | 4 templates + `base/`; `base/handlers/*.json` — recipient rules by work form; `forms.json` — manifest of 19 forms; `base/chronicle_phrases.json` — language templates of the chronicle | `campaign/preset.py`, `campaign/defaults.py`, `campaign/handlers.py`, `campaign/actions.py`, `campaign/chronicle.py` |
| `configs/content/` | orders, documents, dialogues, time, LOD | `view/support/content.py` |
| `configs/characters/` | `traits.json` (12 traits), `bdi.json` (16 desires), `divisions.json` (15 divisions), `identity.json`, `archetypes.json` | `character_traits.py`, `bdi.py`, `campaign/divisions.py`, `campaign/identity.py` |
| `configs/systems/` | `environment.json`, `events.json`, `playwright.json` | `systems/` |
| `configs/dialogue/` | ontology, lexicon, grammar, rules, facts, plans, synthesis, styles, `style_context`, discourse, comparisons, counterfactuals, goals and steps, action aliases, text interface, bridge to the world | `campaign.dialogue.loader` |
| `configs/cognition/` | `backends.json` — flags `ai_backend`/`nlu_backend`/`dialogue_backend`/`inference_backend`, modes, thresholds and timeouts; `golden_corpus.json` — 144 fixed dialogue frames | `campaign.cognition.load_flags()`, `python -m campaign.cognition.corpus_builder --check` |
| `configs/rive/` | generated `dialogue.rive` and `manifest.json` (do not edit by hand) | `python -m campaign.cognition.rive_compiler --write` |
| `configs/soar/` | `decision.json` — formula, thresholds and NPC choice settings; `intention.json` — BDI intention choice; `faction.json` — faction action/order choice; `reaction.json` — reaction to a report/threat; `rl.json` — RL preferences and comparison thresholds; `pragmatics.json` — plan/disclosure; `inference.json` — runtime logical inference; `*.soar` are generated and not edited by hand | `python -m campaign.cognition.soar_compiler --write`, `python -m campaign.cognition.intention_compiler --write`, `python -m campaign.cognition.faction_compiler --write`, `python -m campaign.cognition.reaction_compiler --write`, `python -m campaign.cognition.rl_compiler --write`, `python -m campaign.cognition.pragmatics_compiler --write`, `python -m campaign.cognition.inference_compiler --write` |
| `configs/naming/` | lexicon, classes, interactions, people, policies | `naming/` |
| `configs/worlds/` | production: `agora_world.json` (44 nodes, 72 offices, 65 actions after catalog merging, 8 items, 6 scenes, `norms`, `sandbox`/`realtime`/`time_speeds`; without `days` and a chapter), `actions/*.json`, `scenes/*.json`, `agora_strategies.json`, `biography.json` | `campaign/world.py`, `campaign/actions.py`, `campaign/scenes.py`, `campaign/node_strategy.py` |
| `configs/knowledge/commonsense/` | curated facts "subject — relation — object": speech acts, modes, causes of emotions, item properties; `style_hints` link a mode to a response style; `raw/` — raw LLM dumps for provenance only. Used by the `/смысл` hint and the paraphrase corpus | `campaign/commonsense.py` |
| `configs/strategy/` | **empty** | `campaign/strategy.py` |
| `configs/automata/` | **empty** | `automata/storage.py` |
| `configs/environments/` | **empty** | `core41/environment.py` |
| `configs/presets/`, `configs/classes/`, `configs/view/` | **empty** | corresponding layers |
| `configs/en/` | English copies of content with the same path structure; with `language: en` loaders read this tree | `ozvering_i18n.config_root()`, `config_path()` |
| `configs/i18n/en.json` | translation catalog of hard-coded interface strings, including templates with `%s`/`%d` | `ozvering_i18n.translate_text()` |
| `checkpoints/` | production checkpoints | `agents/checkpoints.py` |
| `tests/fixtures/content/` | test content, including a world | tests |

### 0.13.1. Localization

- The language is stored in `settings.json` (`language`: `ru` or `en`) and is
  chosen by the RU/US flags in the main menu or by the "Language" line in the
  settings.
- After changing the language the client saves the setting and restarts the
  process: config paths are computed at module import.
- `ozvering_i18n.config_root()` returns `configs/` or `configs/en/`;
  `config_path()` falls back to the Russian file if an English copy is missing.
- `view/app_support.py` replaces `pygame.font.Font` with a localized font: all
  labels go through `translate_text()`, including templates such as
  `"День %d"`.
- English documentation — `docs/en/`; the Russian originals remain the source
  of truth. SWOT analyses live only in the repository root, are not published
  and are not translated.
- English NLU is separate data in `configs/en/dialogue/`: `lexicon.json`
  with English lemmas and forms, `grammar.json` with English rules,
  `paraphrases.json`, `actions.json`, `fallback.json`, `state.json` and
  `parsing.json`. Keywords, patterns and order phrases are translated; these
  files compile into `configs/en/rive/` and `configs/en/soar/`. English
  phrases are parsed by the same chart parser and Rive as Russian ones, with
  no separate code branch.
- Only machine data that needs Russian morphology and does not participate in
  English dialogue stays Russian: `configs/en/naming/lexicon.json` and
  `configs/en/naming/*/keywords`, the input of the name generator. Name
  lists, culture labels, lines, `label`, `description`, answer templates and
  the golden corpus `configs/en/cognition/golden_corpus.json` are translated
  and rebuilt for English phrases.

### 0.14. Test map

| Area | Tests |
|---|---|
| Core and arena | `test_core41.py`, `test_health.py`, `test_sickness.py`, `test_payload.py`, `test_composite.py`, `test_environment.py`, `test_clock.py`, `test_math_model.py` |
| Agents | `test_train_cli.py`, `test_checkpoints.py`, `test_core41.py` |
| Automata campaign | `test_automata_campaign.py`, `test_automata_network.py`, `test_campaign_golden.py`, `test_bdi.py`, `test_divisions.py`, `test_events_runtime.py` |
| Source reports | `test_campaign_dispatch.py`, `test_campaign_reports_overlay.py`, `test_campaign_overlays.py`, `test_perception.py`, `test_provenance.py` |
| Daily world | `test_campaign.py`, `test_world.py`, `test_world_primitives.py`, `test_world_work.py`, `test_scene.py`, `test_free_clock.py`, `test_campaign_energy.py`, `test_campaign_economy.py`, `test_campaign_relations.py`, `test_campaign_values.py`, `test_campaign_coalitions.py`, `test_campaign_planner.py`, `test_campaign_control.py`, `test_campaign_clock.py`, `test_campaign_logbook.py`, `test_campaign_routine.py`, `test_campaign_stats.py`, `test_campaign_success.py`, `test_projections.py`, `test_node_strategy.py` |
| Content and documents | `test_content_pipeline.py`, `test_content_lint.py`, `test_content_schema.py`, `test_action_processes.py`, `test_docs_consistency.py`, `test_docs_core41.py`, `test_identity.py`, `test_archetypes.py`, `test_player_avatar.py`, `test_story_arcs.py`, `test_narrative_emergence.py`, `test_storyline_flex.py`, `test_lore_characters.py`, `test_commonsense.py`, `test_items.py` |
| Cognitive facade | `test_cognition_frame.py`, `test_cognition_backends.py`, `test_cognition_nlu.py`, `test_cognition_corpus.py`, `test_cognition_corpus_builder.py`, `test_cognition_parity.py`, `test_cognition_rive.py`, `test_cognition_macros.py`, `test_cognition_lint.py`, `test_cognition_soar.py`, `test_cognition_boundaries.py`, `test_npc_decisions.py`, `test_soar_bridge.py` |
| Dialogue | `test_dialogue.py`, `test_d1_dialogue.py`, `test_d1_5_synthesis.py`, `test_d2_state.py`, `test_d3_comparison.py`, `test_d4_social.py`, `test_d5_discourse.py`, `test_d5_discourse_paragraph.py`, `test_d5_registers.py`, `test_d5_style_hints.py`, `test_dialogue_fallback.py`, `test_d6_pragmatics.py`, `test_d6_inference.py`, `test_view_dialogue_chat.py` |
| Tools | `test_automata.py`, `test_automata_ui.py`, `test_naming.py`, `test_people.py`, `test_systems.py`, `test_organizations.py`, `test_organization_runtime.py`, `test_interaction.py` |
| UI and saves | `test_view_world.py`, `test_view_strategy.py`, `test_gui_smoke.py`, `test_save_system.py`, `test_world_text.py`, `test_logging_setup.py` |
| Legacy and misc | `test_canon.py`, `test_strategy.py`, `test_advanced.py`, `test_soak.py`, `test_checks.py` |

### 0.15. Quick commands

```bash
venv/bin/python -m pytest -q                       # all tests
venv/bin/python -m pycodestyle                     # style
venv/bin/python -m agents.train --episodes 500 --seed 0
venv/bin/python -m campaign.dialogue.lint         # validate dialogue data
python3 main.py                                    # view/ client
python3 main.py --automata                         # automata editor
python3 main.py --log                              # file log (overwrite)
python3 main.py --log-file /tmp/game.log           # custom log path
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy venv/bin/python -m pytest -q tests/test_gui_smoke.py
```

---

## 1. What the project is

`Ozvering-Project` is a project simulating a world, not only a society. The
target world includes nature, characters, organizations, items and social
structures. All of them are described by one ontology **4-2-1**, not by a set of
unrelated simulators.

The repository simultaneously contains:

- **current code** — `campaign/agent_model.py` (campaign character),
  `campaign/world.py` (campaign with a daily turn), `core41/` (library
  arena), `agents/`, the UI and tools; the full legacy engine is archived in
  `experiments/simulation.py`;
- **target world model** — 4-2-1, one universal energy, BDI/non-BDI, real
  time, infinite RTS;
- **transition period** — the target model is described; `core41` and `agents`
  already work in the active arena, but the campaign and the rest of the world
  are not yet migrated.

The current `WorldEngine` is **not the core** of the future world. It is a
narrow special case for offices and organizations. It should be treated as a
legacy layer; whether to derive it from the general model or keep it as a
compatible layer is a matter for the migration.

---

## 2. The 4-2-1 core

Every entity of the world is a finite automaton or part of an automaton:

```text
A_i = (I_i, O_i, H_i, S_i; F_i, E_i; W_i)
```

| Element | Meaning |
|---|---|
| `I` | inputs: which influences the automaton is able to accept |
| `O` | outputs: which influences it is able to send |
| `H` | handlers: rules transforming inputs into outputs/work |
| `S` | states: internal configuration, memory, health, relations |
| `F` | force: the ability to exert/withstand work and resist |
| `E` | universal energy: the ability to perform work |
| `W` | work: a process/flow of interaction |

### 2.1. Interaction

All interaction is the sending of work. Work **has no built-in effect**: the
result is determined by context:

- the sender's output;
- the recipient's input;
- the handlers of both sides;
- states;
- force and energy;
- the participation of third automata.

The same bread can feed, become a commodity, a gift, a bribe or evidence. These
are not different kinds of energy, but different contexts of one work.

### 2.2. Adopted semantics of `F`, `E`, `W`

Adopted:

- `E` — a non-negative scalar of universal energy. Work spends `E`; inputs can
  replenish or convert `E` through a handler; losses go into entropy/waste.
- `F` — a non-negative scalar of force/throughput/resistance. `F` is not
  energy; it limits the maximum work per interval and protects against input
  work; it can be damaged and restored.
- `W` — a flow of work:

```text
W = {amount, form, payload, duration}
```

`amount` is measured in units of energy. `form` — the channel/form of influence
(physical, informational, monetary, coercive), but **not a separate type of
energy**. `payload` — the useful load. `duration` — the duration.

Energy balance:

```text
E_i -= amount
E_j += amount * efficiency(context)
loss  = amount * (1 - efficiency(context))
```

This is only the balance. The direction of the effect — healing, damage,
persuasion, enrichment, infection — is determined by the recipient's handler
`H_j`. Work can both add energy and take it away or damage `F`.

---

## 3. Adopted decisions

| Question | Decision |
|---|---|
| Ontology | 4-2-1: inputs, outputs, handlers, states; force and energy; work |
| Energy | one universal; there is no typed energy |
| Conversion | through context and handlers; with losses, entropy and lossy aggregation |
| Success | a logistic formula from skills, authority and resistance |
| Relations | asymmetric; `R_ij ≠ R_ji` |
| Reason | BDI / non-BDI; without division into three types |
| BDI entities | all entities with individual or collective consciousness |
| Player | a BDI automaton under human control |
| Items | have no consciousness, no BDI; can act autonomously through handlers |
| Time | infinite RTS; at `1x` one real second equals one game second |
| Speeds | explicit multipliers `≥ 1x`; pause, slowdown below `1x` and rewind are forbidden |
| Acceleration | automatically interrupted on critical events |
| Background | first slice: limited background catch-up while the window is inactive and offline catch-up after loading (`saved_at`, `MAX_CATCHUP_DAYS`) |
| Victory | there is no objective victory; the condition "survived to day 31" has been removed |
| Defeat | in the world, quick and automata campaigns — the death of the character at `health <= 0`; `force = 0` — loss of influence; organization collapse |
| Organization collapse | first slice: `power`/`cohesion <= 0.05` for 2 days in a row (full zero — immediately) |
| Dismissal | a role change: another office in the same structure or a choice of a role outside service; not a defeat |
| Old scales | projections of the core, not independent resources |
| Layers | skills grow, characters act on their own, items are automata |
| Current `WorldEngine` | not the core, but a legacy special case |
| Implementation | started: the `core41` slice and trainable agents |

### 3.1. Logistic success

Minimum form:

```text
p = sigmoid(
    β0
  + β_skill * skill
  + β_authority * authority
  - β_resistance * resistance
  + β_context * context
)
```

`resistance` is not only the target's force, but also its handler, state I and
input. The same act can be accepted, rejected, reprocessed or amplified. The
exact list of predictors, coefficients and the binary/margin nature of success
are still open.

### 3.2. BDI and non-BDI

There are two modes:

- **BDI automata** — beliefs, desires, intentions. They choose work based on
  expectations, memory, goals and relations. Characters, organizations and all
  entities with individual or collective consciousness have BDI.
- **Non-BDI automata** — fixed handlers, thresholds, reflexes. A tank, a car,
  a tool, a river, the weather. Items have no consciousness, so they have no
  BDI.

BDI is not a third type and not a separate ontology. It is a property of a
handler and a state. A BDI automaton still has `I/O/H/S/F/E/W` and sends work.

**Boundary of the current implementation.** `BDIState` with 16 desires exists
in `campaign.agent_model.Character` — these are the characters of automata
campaigns and organizations. Characters of the daily world
(`campaign/character.py`, `CampaignCharacter`) and the world player
(`campaign/actor.py`, `CampaignActor`) are simplified `Automaton` wrappers
without BDI; their relations, trust, health and sickness live in separate
fields. That is, the thesis "all characters have BDI" is the target model, not
the current coverage.

The player is a BDI automaton under human control. The human makes decisions,
but the automaton itself has a state, needs, relations and constraints. The
boundary between human control and BDI autonomy is still open.

### 3.3. One universal energy

There is no typed energy. This means:

- bread can turn into money through trade;
- conversion goes through the market/trade handler, requires a suitable input
  and state, and happens with a loss;
- without a market, a buyer or a handler, bread will not become money;
- the same energy in different contexts produces different effects;
- a direct "bread → political campaign" without a chain of exchanges and
  losses is impossible;
- force does not turn into energy automatically; a handler is needed
  (destruction, burning, selling property) with a loss.

One energy does not mean the same effect. Context — input, output, handler,
state and third automata — decides what will happen.

### 3.4. Defeat and framing

Removed:

- objective victory;
- the condition "survived to day 31 — won";
- the final `win` as a goal.

Only defeats remain:

- in the world campaign and the quick campaign (`CampaignActor`/
  `CampaignCharacter`), death at `health <= 0`: neglect of needs accelerates
  the decay of health, and `force = 0` means loss of influence, but not death;
- in the automata campaign (`campaign.agent_model.Character`), death is also
  counted by `health <= 0`; `force = 0` — loss of influence;
- organization collapse.

For a start, organization collapse is considered a loss of force: the hero's
node `power` or `cohesion` is not above `0.05` for `COLLAPSE_GRACE_DAYS = 2`
days in a row (a full zero of both scales — immediately). Legitimacy below
`0.02` for now only strengthens the fragility signal from
`organization_status()`, but does not end the game by itself. A deeper criterion
(legitimacy, handlers, coalitions, energy) remains open.

Dismissal is not a defeat, but a transition to another role. At
`standing <= 0.05` or structure legitimacy `<= 0.08`, the hero loses the office
and gets another available role in the same structure; if there is no role, they
remain outside service and choose it through the UI. Voluntary resignation
(`resign`) uses the same path. The player can continue after losing the office;
after death — no. The labor market, the candidate queue and negotiations with a
rival are implemented; automatic career of the policy and the full economy of
coalition collapse are open.

Infinite frame: `WorldEngine.infinite = True` by default, passing `days` only
marks `horizon_passed`; the narrative finale is set by
`end_storyline()`/`effects["ending"]` (`win`, `lose`, `neutral`), where
`neutral` does not give an objective victory and a terminal bonus. The
`storyline` block in the world config adds a chapter: `deadline_day` and
thresholds `win.standing_at_least` / `lose.standing_at_most` + `lose.days`;
without the block the world remains infinite. In free mode `sandbox: true`
disables the chapter and the horizon, the production world `agora_world.json`
does not set `days`, and `realtime: true` enables `FreeClock`; the speed does
not drop below `1x`, there is no rewind.

### 3.5. Old scales are projections

The core stores `F`, `E`, `S`, relations and automata. The old scales are
computed from the core:

| Old | In 4-2-1 |
|---|---|
| `wealth` | the monetary form of `E` |
| `power` | projection of `F` + authority + relations |
| `legitimacy` | state `S` |
| `cohesion` | state `S` |
| `reach` | limit of output `O`/channel |
| `capacity` | limit of handler `H` |
| `standing` | state/reputation; story finale condition when `storyline` is set |
| `influence`, `favor`, `evidence` | states, rights or obligations |
| `health` | a new state/need |

You cannot keep two independent models. During migration, projections can be
temporarily computed for the UI and old content, but the source remains the
core.

### 3.6. Formula summary

The full breakdown with notation, units, examples and constant tables is in
[`FORMULAS.md`](FORMULAS.md). Here only the map:

| Block | Main formula | Where to look |
|---|---|---|
| Work conversion | `loss + entropy + stored = amount` | [`FORMULAS.md`](FORMULAS.md) §1 |
| Core success | `p = sigmoid(intercept + skill·S·… − resistance·R + …)` | §2 |
| Campaign chance | `clamp(base + 0.30·(core−0.5), 0.05, 0.95)` | §2.2 |
| Relations | `shift = Σ weight·axis`, limit `±0.20` | §2.3 |
| Damage | `health_damage = overflow · 0.25 · multipliers` | §3.1 |
| Sickness | `sickness += 0.004·decay` without rest, `H −= 1.5·sickness` | §3.3 |
| Wound | `H −= 0.60·wound`, heals with rest and `TREAT` | §3.4 |
| Neglect | `health −= per_day·severity·dt·(critical ? multiplier : 1)`, `severity = (value−threshold)/(1−threshold)` | `configs/characters/bdi.json`, [`../history/NEEDS_AND_ACTION_DURATION_PLAN.md`](../history/NEEDS_AND_ACTION_DURATION_PLAN.md) §3 |
| Process duration | `(base + Σ procedures)·route·executor·supply·urgency` | [`../history/NEEDS_AND_ACTION_DURATION_PLAN.md`](../history/NEEDS_AND_ACTION_DURATION_PLAN.md) §6 |
| Capture | `dom ≥ 36` at `E ≥ 1.5·E_opp` and `F > F_opp` | §4.2 |
| Arena reward | losses of the sides + price of `E` + terminal `±1` | §5 |
| Organization drift | `d_cohesion/d_power` from legitimacy and treasury | §6.2 |
| Collapse | `power`/`cohesion ≤ 0.05` two days in a row | §6.4 |
| Economy | `price = effect/efficiency`; exchange of money with a loss | §7 |
| Coalitions | `0.5·(avg(R_a→b)+avg(R_b→a)) + 0.06·min(oblig, 3)` | §8.1 |
| Campaign reward | normalized deltas `standing/power/cohesion/H` + outcome | §9 |
| Time | arena `1 s/tick`; automata campaign `1:1`, cycle `86400 s`, works are processes with their own duration | §10 |
| Legacy | `p = P_BASE/(1+e^(−K_MASS·ln(mass)+penalty))` | §11 |

**Reading rule.** Core formulas and their constants live in the core code
(`core41/model.py`, `core41/arena.py`); world data (pace, prices, content
thresholds) — in `configs/`. If a number is needed both by code and by content,
it must have an explicit override, not two independent copies.

---

## 4. Current state and target

| Area | Now | Target |
|---|---|---|
| `campaign/agent_model.py` | campaign character: BDI, 16 needs, traits, morale, panic, role divisions; death by health, `force` — influence | development of character autonomy without legacy combat |
| `core41/` | 4-2-1 slice: `Work`, `WorkReport`, `Automaton`, `DuelWorld`, `DuelEnv`, `ArenaAgent`, `ArenaMatch`, `run_duel_tick`, `SimulationClock`; one universal energy, handlers, logistic success, conversions with losses, health/death, second tick and speeds | full world, campaign planner |
| Automata campaign (work) | `campaign/work.py` builds `WorkPlan`; `campaign/handlers.py` selects a JSON rule by `form`; `apply_report` applies projections; `trace` version 1 | daily world on the same pipeline (phase 4b), automata campaigns and the P6 scene |
| `campaign/actions.py` | form manifest (`FormCatalog`), `ActionSpec` normalization and linter, catalog merging by `id`, `entity_ref`, `build_spec_work`, improvisation disabled by default | UI addressing P6 |
| `campaign/item_automaton.py` | item as an automaton `I/O/H/S/F/E/W`: JSON normalization, handlers, `F/E/S`, `W` log, snapshot and restore; effects are applied by `WorldEngine` | autonomous item reactions without player action |
| `agents/` | `BDIPolicy`, `QTablePolicy`, `ArenaAgent` policies, `load_policy`, online update and training CLI; BDI has separate `campaign_weights` | production model, evaluation and campaign checkpoint loading |
| Health | `H=100`, rest `+0.78/tick`, starvation `-0.20/tick`, damage overflow with coefficient `0.25` after `F=0`; factors `aging/illness/stress/care`; sickness `sickness ∈ [0,1]` with progress, damage, rest, `treat()` and the sixth action `TREAT`; contact transmission `CONTAGION_*`; environmental sickness reservoir and acute wounds `ArenaEnvironment`; campaign transmission in one node; `condition_state()` and saving of current `health`/`sickness`; daily slice of sickness/death/collapse in the campaign; calibration §2.3.2–2.3.5 | production planner of the end-to-end player loop |
| `campaign/world.py` | daily turn; production world `configs/worlds/agora_world.json` (44 nodes, 72 offices, 65 actions after merging `action_catalogs`, `norms`, `sandbox`/`realtime`, without `days` and a chapter), test world in `tests/fixtures/content/configs/worlds/`; `power/wealth/...`, `CampaignActor` on `E/F/H`, planner, economy, relations, values, coalitions; `entity_ref`/`target_ref` for a character, item, norm, obligation and node; effects `item`/`item_work`/`norm`/`obligation` and `cost.items`; `requires.target_status` to cancel a norm and `requires.item_handler` for an item; `relation_axes`/`relation_effect_weights` from the world config, emotional axes `romance/family/ritual/vassalage`; grace collapse, role change, infinite horizon, limited catch-up; `profile_from_identity` assembles the free-mode profile without a faction; skills grow from actions with saturation `CAMPAIGN_SKILL_CAP`; office income returns influence/favors; the `storyline` block sets a chapter with `deadline_day`, `sandbox` disables it | full migration of organizational scales into `F/E/H`, automatic policy career |
| `campaign/free_clock.py` | RTS clock of free mode: physical seconds, speed `>= 1x`, no rewind, clock snapshot | — |
| `campaign/clock.py` | `CampaignClock`, `offline_days`, `background_pause_reason`; `86400` physical seconds per day, catch-up no more than 7 days | production planner of the end-to-end player loop |
| `campaign/dialogue/` | read-only dialogue over BDI and the campaign: parsing, inference, plans, synthesis, styles and discourse D5.1–D5.4, comparisons D3.1, counterfactuals D3.2/D6.2a–c, conditions/concessions/indirect and direct speech, beam and paraphrase corpus D6.2d, disclosure and lies D6.3, speech acts D4 and 7 new acts P5, memory, goals/bridge/imperatives/aliases D6.4, action catalog projection F-13, perception prism F-23, answer type registry F-15, world adapters F-16, live bridge F-17 (`declared`/`improvised`, `work`/`trace`), headless text UI D7.0, speech acts as campaign interactions D7.1, movement along the player's geometry D7.2, time and pace D7.3, scene description D7.4, lexicon audit D6.1, `has_leverage`/`blackmail` D7.1 | — |
| `WorldScreen` | infinite day, office change, background catch-up, win/lose/neutral in authored worlds; tabs "Characters/Organizations/Norms/Personality", addressing of a character, item and norm through `entity_ref`; in free mode — RTS time, `−`/`+` speeds, sandbox (`test_view_world_targets.py`) | infinite RTS, defeats only |
| Arena AI | `core41.ArenaAgent`: QTable/BDI policies, `UtilityAI` — baseline and experiments only | BDI/non-BDI, cost of work, energy |
| Campaign AI | action rating, cost of `E`/resources, relations, strategies and coalitions in `_ai_score` | BDI/non-BDI, full cost of work and energy |
| Energy | active scenes — one universal through `core41.arena`; legacy energy types removed | one universal energy throughout the world |
| Items | automata `I/O/H/S/F/E/W` (`campaign/item_automaton.py`): `inputs`/`outputs`/`handlers`/`state`/`force`/`energy`/`work`, action `use_item`, state snapshot | extension of handlers and autonomous reactions without the player |
| Characters | partially autonomous | BDI automata, act on their own |
| Old scales | primary | core projections |

**Important:** the legacy core `warfare*.py` has been removed from the tree. The
campaign character lives in `campaign/agent_model.py`, the library arena — in
`core41/`, and the archival legacy engine — only in `experiments/simulation.py`.
The historical warfare specification is preserved in
[`../history/WARFARE.md`](../history/WARFARE.md).

**Boundary of campaign and legacy.** There are no direct imports of
`warfare`/`simulation` in `campaign/` at either the top level or lazily:
`campaign.automata` and `campaign.preset` create `campaign.agent_model.Character`.
`organizations.runtime.OrganizationRuntime` no longer inherits the legacy
environment. The independence of the imports of `view`, the campaign and the
economy is fixed by `tests/test_architecture_boundaries.py`.

---

## 5. Project invariants

These are **target** invariants. The current code may not match them;
differences are listed in section 4 and in [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md).

1. **Context matters more than influence.** The effect of work is determined by
   the input, the handler, the recipient's state and third automata.
2. **No direct changes of statistics without work.** Any change of state has an
   input/work/handler.
3. **No free actions.** Work costs energy/force/time.
4. **One universal energy.** Conversions go through handlers, with losses and
   entropy.
5. **Force and energy are different things.** They cannot be mixed without a
   handler.
6. **BDI only in conscious entities.** Items have no consciousness.
7. **Nature is not decoration.** It has handlers, states and work.
8. **Items and characters are automata.** Not bonuses to a stat line.
9. **There is no victory.** There are goals of the player/scenario and defeat
   conditions.
10. **Relations are asymmetric.**
11. **Composition.** An organization is an automaton of automata.
12. **Time is continuous.** Actions have duration; acceleration does not cancel
    causality and cost.
13. **Observability.** The player must see why work succeeded/failed.
14. **Old scales are projections.** Not two parallel worlds.
15. **Epistemic opacity.** The objective state of the world is not directly
    available to a character. A character knows about the world only what is in
    their beliefs. Information enters beliefs only through an individual
    perception prism — with a source, channel, confidence and possible
    distortion. A direct write "world → belief" is forbidden. Lines, rumors and
    lies live in the conversation layer and do not replace the world; world
    facts belong to the campaign, not to the dialogue or the scene.
16. **Physical time.** At speed `1×`, one real second equals one game second.
    Acceleration is only an explicit `speed` multiplier; slowdown below `1×`,
    pause and rewind are forbidden. The content field
    `realtime.game_seconds_per_real_second` cannot violate the correspondence:
    it is normalized to `1.0`, and old values such as `3600` are ignored. Free
    days are physical too: `seconds_per_day = 86400`.
17. **People are subjects, not bonuses.** A faction character has a personal
    goal, trust, grievance and memory of orders. The goal drives the choice of
    work, the executor influences its effect, and the order forms support or
    sabotage. Autonomy is set by `ai_model.character_agency` data, not hard-coded.

---

## 6. Documentation map and statuses

Statuses mean:

- **canon** — a project decision; other documents are subordinate to it;
- **current implementation** — describes the code today, may lag behind the target;
- **legacy** — preserved for reproduction, not an active flow;
- **guide** — how to do something, not a source of ontology;
- **historical** — frozen, numbers and conclusions refer to their date;
- **tracker** — a list of work, not a description of the model.

### 6.1. Active documents

| Document | Role | Status |
|---|---|---|
| `SOURCE_OF_TRUTH.md` | main source of truth and navigator | canon |
| [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md) | target 4-2-1 model, registry of closed decisions and open items (§7.0) | target model canon |
| [`NARRATIVE_INVARIANT.md`](NARRATIVE_INVARIANT.md) | storyline is a projection of the simulation; ban on authored arcs in automata campaigns | canon-invariant |
| [`FORMULAS.md`](FORMULAS.md) | formulas of the core, arena, campaign and legacy: notation, units, examples | reference of current code + target constants |
| [`WORLD.md`](WORLD.md) | current daily world flow of `WorldEngine` (`free_citizen`; in fixtures `world_actor`) | current implementation |
| [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) | automata campaigns: factions, organs, pace, outcomes, work pipeline | current implementation |
| [`CAMPAIGN_EVENTS_BDI.md`](CAMPAIGN_EVENTS_BDI.md) | BDI, reports, rumors, intercepts, countermeasures and the campaign event feed | current implementation |
| [`AUTOMATA_GEOMETRY.md`](AUTOMATA_GEOMETRY.md) | semantic geometry of automata: distances, angles, orientation from JSON | current implementation (stage A) + plan |
| [`AGENTS.md`](AGENTS.md) | layer of trainable agents and the RL slice `core41` | current implementation |
| [`ALGORITHMS.md`](ALGORITHMS.md) | exact algorithm reference: tick, formulas, features, Duel-MLP, training | current implementation |
| [`CONTENT.md`](CONTENT.md) | JSON content, folders and loaders | guide |
| [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md) | BDI, 15 divisions, events and derived faction assets | guide |
| [`NARRATIVE_CONTENT_MAP.md`](NARRATIVE_CONTENT_MAP.md) | manual editing of events, reports and the feed; map of slots and categories | guide |
| [`NAMING.md`](NAMING.md) | names, cultures, faction policies | current implementation |
| [`ORGANIZATIONS.md`](ORGANIZATIONS.md) | organizations, 16 needs, runtime | current implementation |
| [`SYSTEMS.md`](SYSTEMS.md) | environment, events, playwright | current implementation |
| [`INTERACTION.md`](INTERACTION.md) | domain-neutral interactions | current implementation |
| [`AUTOMATA.md`](AUTOMATA.md) | automata editor | current tool |
| [`../history/WARFARE.md`](../history/WARFARE.md) | archive: military automata, squad psychology | historical record |
| [`CAMPAIGN_UI.md`](CAMPAIGN_UI.md) | campaign UI `view/` | current implementation |
| [`DIALOGUE_NLG.md`](DIALOGUE_NLG.md) | deterministic dialogue without LLM: architecture, parsing, synthesis, epistemics | current implementation |
| [`DEMO.md`](DEMO.md) | quick start, verified demo path, limitations and what remains | guide |
| [`RELEASE.md`](RELEASE.md) | single-release format, readiness checklist and packaging | guide |
| [`ONBOARDING.md`](ONBOARDING.md) | project map by needs | guide |
| [`HOWTO.md`](HOWTO.md) | how to play, train, contribute | guide |
| [`SUMMARY.md`](SUMMARY.md) | condensed summary | not a source of truth |
| [`TECH_DEBT_MAP.md`](TECH_DEBT_MAP.md) | technical debt by code and order of resolution | tracker |
| [`TODO.md`](TODO.md) | open tasks | tracker |

### 6.2. Legacy and historical documents

These documents are **not rewritten** to match current code. Their numbers and
conclusions refer to their date; if they diverge, this document, the code and
the tests apply.

| Document | Role | Status |
|---|---|---|
| [`../history/STRATEGY.md`](../history/STRATEGY.md) | civic grand strategy "Charter of Agora" | legacy flow |
| [`../history/NEEDS_AND_ACTION_DURATION_PLAN.md`](../history/NEEDS_AND_ACTION_DURATION_PLAN.md) | needs, health and dynamic action duration | historical contract (implemented) |
| [`../history/WORK_MECHANIC_PLAN.md`](../history/WORK_MECHANIC_PLAN.md) | work pipeline and the remainder of the migration | historical status |
| [`../history/CONTENT_PLAN_LORE.md`](../history/CONTENT_PLAN_LORE.md) | content plan by lore | historical plan |
| [`../history/SOAR_RIVESCRIPT_MIGRATION.md`](../history/SOAR_RIVESCRIPT_MIGRATION.md) | migration of AI to Soar + RiveScript | historical migration plan |
| [`../history/CHAT_STYLES_PLAN.md`](../history/CHAT_STYLES_PLAN.md) | style layer of communication | historical plan |
| [`../history/DATA_DRIVEN_CORE_GAPS.md`](../history/DATA_DRIVEN_CORE_GAPS.md) | open GAP items of the data-driven core | historical audit |
| [`../history/DATA_DRIVEN_CORE_PLAN.md`](../history/DATA_DRIVEN_CORE_PLAN.md) | open phases of the data-driven core | historical plan |
| [`../history/GAME_ENGINE_CHANGES.md`](../history/GAME_ENGINE_CHANGES.md) | chronology of game_engine.py edits as of 2026-10-17 | historical |
| [`../history/RELEASE_READINESS.md`](../history/RELEASE_READINESS.md) | estimate of the scope of work before release | historical slice 2026-11-01 |
| [`../history/WORLD_MODEL_REVIEW.md`](../history/WORLD_MODEL_REVIEW.md) | criticism of the engine and experiments | review, not canon |
| [`../history/FIX_HYPOTHESIS.md`](../history/FIX_HYPOTHESIS.md) | verification of hypothesis H-A | historical |
| [`../history/code/ANALYSIS.md`](../history/code/ANALYSIS.md) | step-by-step code analysis | historical analysis |
| [`../history/code/DOCS_ANALYSIS.md`](../history/code/DOCS_ANALYSIS.md) | documentation audit | historical analysis |
| [`../history/code/`](../history/code/) | reference on packages of an early version, including `INLINE_NOTES.md` | historical |
| [`../history/`](../history/) | history of decisions and PRs | frozen |
| [`../history/MODEL.md`](../history/MODEL.md) | specification of legacy `simulation.py` | historical |
| [`../history/BASELINE.md`](../history/BASELINE.md) | reproducible base of legacy `simulation.py` | historical |
| [`../history/DESIGN_ADVANCED.md`](../history/DESIGN_ADVANCED.md) | design of lossy/LOD/entropy in legacy `simulation.py` | historical |
| [`../history/UI.md`](../history/UI.md) | legacy client `ui/`: scenes, saves, RTS | historical |
| [`../history/WORK_MECHANIC_GAP.md`](../history/WORK_MECHANIC_GAP.md) | GAP analysis of work as a message and closure status (§0.1) | historical audit |
| [`../history/CHARACTER_ACTION_FLEXIBILITY_GAP.md`](../history/CHARACTER_ACTION_FLEXIBILITY_GAP.md) | audit F-01…F-23: flexibility of character, actions, dialogue and epistemics | historical audit (closed) |
| [`../history/CHARACTER_ACTION_FLEXIBILITY_PLAN.md`](../history/CHARACTER_ACTION_FLEXIBILITY_PLAN.md) | phases P0–P7 closing F-01…F-23 | historical plan (done) |
| [`../history/DATA_DRIVEN_CORE_GAPS_FULL.md`](../history/DATA_DRIVEN_CORE_GAPS_FULL.md) | full audit G-01…G-23 | historical audit |
| [`../history/DATA_DRIVEN_CORE_PLAN_FULL.md`](../history/DATA_DRIVEN_CORE_PLAN_FULL.md) | full plan P0–P10 | historical plan |
| [`../history/WORK_MECHANIC_PLAN_FULL.md`](../history/WORK_MECHANIC_PLAN_FULL.md) | full plan of phases 0–7 | historical plan |
| [`../history/CHAT_STYLES_PLAN_FULL.md`](../history/CHAT_STYLES_PLAN_FULL.md) | first approach and full progress of the style layer | historical plan |

**Status rule.** A document from §6.2 is not canon and is not obliged to match
the code. If its conclusion is needed for a decision, first check the current
code/tests and §0–§5 of this document. Moving into `../history/` changes only
the location and relative links; the content of historical documents is not
updated.

---

## 7. Open questions

The registry of closed decisions and open items is
[`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md) §7, the summary of open items is
§7.0 there. **Not all items of §7 are blockers:** most are marked "Closed" and
record adopted decisions. As of 2026-11-28, the following are genuinely open:

| Item | What already exists | What remains |
|---|---|---|
| `WORLD_CORE_MODEL.md` §7 No. 28 | grace collapse, drift, legitimacy restoration | exact economy of collapse; legitimacy as an independent criterion |
| §7 No. 29 | labor market, candidate queue, negotiations with a rival | automatic policy career; full economy of coalition collapse |
| §7 No. 30 | infinite horizon, `win/lose/neutral`, skill growth | pace calibration; full set of storyline finales; economy of collapse |
| §2.3.6 | JSON node strategies and a bonus to `_ai_score()` (A10) | automatic generation of goals and plans without authored JSON |
| §2.3.5 | arena environment plan (A12) | linking campaign node strategies with the arena plan |
| §2.8 | `F/E/H` of the character, projection registry | full migration of `power/cohesion/...` |
| §2.10 | `relation_effect()` on intake, `affinity` in autonomy | full influence of `trust/fear/respect` on the handler and output |
| [`AGENTS.md`](AGENTS.md) §5 | `IntentQueue`, slots, `tick()` (A5) | production planner: end-to-end player loop |
| [`AGENTS.md`](AGENTS.md) §5 | multi-phase plan and environment goals — background | full strategic environment policy (`force/defense/in_open`) |

Closed and not blockers: units of `E/F/W`, conversions and entropy, logistics
and its coefficients, relations and obligations, projections of old scales,
intraday ticks, priorities/cancellation of intents, persistent wounds, LOD and
the log, as well as dialogue D0–D5.4, D3.2 (mechanism), D6.2a–d (core), D6.3
(disclosure policy and lies), D6.4 (goals, bridge to actions, imperatives and
aliases), D7.0–D7.1 (headless text UI and speech acts through campaign
interactions), D7.2 (movement along the player side's geometry), D7.3 (waiting,
day phases and pace) and D7.4 (scene description from story/log/events).
Formula details — [`FORMULAS.md`](FORMULAS.md); current layer status — §9 below.

---

## 8. Change rules

1. A new project decision is first recorded here and/or in
   `WORLD_CORE_MODEL.md`.
2. If a formula or constant changes, update [`FORMULAS.md`](FORMULAS.md)
   and, if content is affected, [`CONTENT.md`](CONTENT.md).
3. Then the affected documents are updated; the statuses "current" and
   "target" are not mixed.
4. Then — code and tests. The behavior of current code does not change without
   a separate decision and a baseline update.
5. If a document contradicts this source, this document wins; the
   contradiction must be fixed, not ignored.
6. If code contradicts `../history/MODEL.md`, for current behavior the code
   and tests win; the discrepancy belongs to the historical snapshot, and the
   active documents describe the actual path.
7. If the target model contradicts current code, for design the target model
   wins; current code remains legacy until migration.
8. There must be no inline comments in code. A meaningful explanation lives in
   the documentation (`docs/`, docstrings, `docs/history/code/INLINE_NOTES.md`),
   not in a line of code.
9. Historical documents (`docs/history/`, including `history/code/`,
   `history/FIX_HYPOTHESIS.md`, `history/WORLD_MODEL_REVIEW.md`,
   `history/GAME_ENGINE_CHANGES.md`) are not
   rewritten to match current code. Their conclusions refer to their date.
10. `*.pdf` stay in `.gitignore`; removed legacy directories (including
    `yet_another_project/`) are not restored.

---

## 9. Nearest status

- The ontology, one energy, BDI/non-BDI, real time, defeat and projections of
  old scales are agreed.
- The vertical slice `core41` is implemented: one universal energy, work form
  as a channel, handlers, logistic success and `DuelEnv` for training.
- The active arena runtime `core41.arena` is implemented: `ArenaAgent`,
  `ArenaMatch`, `run_duel_tick`, `check_capture` and a UI-compatible facade.
- Slice A9 made the tick simultaneous (effects by the snapshot at the start of
  the tick), linked health to attack (`HEALTH_ATTACK_FLOOR`), added an `F` limit
  on work, a two-tick preparation of a strong strike, observation fog
  (`core41/intel.py`) and `info` reconnaissance with a weak point; the legacy
  pair `DuelWorld`/`DuelEnv` keeps sequential resolution.
- Campaign work is brought to canon: `campaign/work.py` builds `Work`,
  `campaign/handlers.py` selects the recipient's JSON rule by `form`,
  `WorkReport` computes `stored/loss/entropy`, and `campaign/effects.py::
  apply_report` applies projections. The arena calls
  `_receive_channel` from `resolve_work`. The daily world (phase 4b), the open
  payload registry and quintuples remain: see
  [`../history/WORK_MECHANIC_PLAN.md`](../history/WORK_MECHANIC_PLAN.md) §2.
- Source reports are split along seams: `campaign/dispatch.py` — the
  `ReportDispatcher` facade, the implementation — in `campaign/dispatch_core.py`,
  `dispatch_news.py`, `dispatch_reports.py`, `dispatch_resolve.py`,
  `dispatch_intercepts.py`, `dispatch_briefing.py`, `dispatch_effects.py`,
  `dispatch_queue.py` and `dispatch_support.py`. The public API and snapshot
  format have not changed; the full set as of 2026-12-03 — 2363 tests, green.
- `WorldEngine` is split the same way: `campaign/world.py` — a facade
  with `__init__`, loaders and `build_world`; the implementation — in
  `campaign/world_core.py` (properties, tick, day, log, LOD),
  `world_entities.py` (nodes, entities, scenes, characters),
  `world_relations.py` (relations, obligations, values, coalitions),
  `world_career.py` (offices, labor market, career, intents),
  `world_actions.py` (actions, checks, effects, AI, strategies),
  `world_day.py` (economy, health, items, storylines),
  `world_snapshot.py` (`to_dict`/`load_snapshot`) and `world_support.py`
  (constants, config loading and validation, profiles). The public API,
  monkeypatch points of `campaign.world` and the snapshot format are preserved.
- `AutomataCampaign` is split similarly: `campaign/automata.py` — a facade
  with `__init__`; `automata_core.py` (initialization, factions, geometry,
  clock, time), `automata_actions.py` (actions and interactions),
  `automata_processes.py` (processes, slots, effects), `automata_ai.py`
  (AI and autoplay), `automata_characters.py` (agency and goals),
  `automata_orders.py` (faction orders), `automata_reports.py` (reports,
  decisions, intercepts), `automata_snapshot.py` (snapshot, saving, audit),
  `automata_support.py` (constants, helpers, `FactionRuntime`).
  The aliases `interact_organ`/`interact_automaton`/`interact_character` and
  `to_dict` are preserved as class attributes; the public API is the same, the
  snapshot regained backward-compatible fields of post, organ, personal roles
  and vacancies.
- In the automata campaign there is a long-term transfer of personnel:
  `character_interactions.transfer` requires a target organ (`target: organ`),
  the duration is taken from `action_process.interaction_durations.transfer`,
  on completion `campaign_organ_id`/`campaign_post_id` change, and the old
  post goes to `vacancy_board(side)` and to the snapshot key `vacancies`.
  Posts can declare `patron`/`rival`/`debt`; at start they are resolved into
  character ids, enter `RelationStore` and `ObligationLedger` and are taken into
  account by `_choose_executor`. In the network UI the transfer target is
  chosen by clicking a node; the codex hides targeted actions.
- The view layer is cut along the same seams. `view/app.py` — the `App` facade
  and the `main` entry point; the implementation — in `app_core.py`
  (initialization, window, input, loop), `app_storyline.py` (storyline launch),
  `app_scenes.py` (scenes and transitions), `app_flow.py` (turns and outcomes),
  `app_dialogue.py` (dialogue session), `app_saves.py` (saves) and `app_menu.py`;
  shared helpers — in `app_support.py`. `view/screens/world_screen.py` — the
  `WorldScreen` facade + `world_screen_{core,events,draw,detail,personality}.py`
  and `world_screen_support.py`. `view/screens/automata_network.py` — the
  `AutomataNetworkScreen` facade +
  `automata_network_{core,selection,actions,events,draw}.py` and
  `automata_network_support.py`. Public names, class attributes and the
  order of `__init__` are preserved.
- Legacy specifications [`../history/MODEL.md`](../history/MODEL.md),
  [`../history/BASELINE.md`](../history/BASELINE.md),
  [`../history/DESIGN_ADVANCED.md`](../history/DESIGN_ADVANCED.md),
  [`../history/UI.md`](../history/UI.md) and the GAP audit
  [`../history/WORK_MECHANIC_GAP.md`](../history/WORK_MECHANIC_GAP.md)
  are moved to `docs/history/`; the §6 map and links are updated.
- Health is implemented as a separate state in the duel slice `core41`:
  death at `health <= 0`, damage overflow after `F=0`, rest/starvation and
  multipliers `aging/illness/stress/care`; the duel slice is calibrated by the
  experiment `experiments/exp_health_calibration.py`. In the world layer of the
  campaign and in the automata layer (`campaign.agent_model.Character`) death
  is determined by `health <= 0`; `force = 0` — loss of influence.
- Sickness is implemented as a process: `sickness ∈ [0,1]`, progress without
  rest, recovery by rest, damage to health and an addition to damage overflow,
  API `infect()`/`treat()`. Treatment is built in as the sixth action `TREAT`
  (`CORE_ACTIONS` of six), policies see `self_sickness`/`opponent_sickness`,
  BDI and QTable take sickness into account; `TREAT` is offered only at
  `sickness > 0`. The source is an explicit `--sickness`/`infect()`; a
  successful `force` contact can transmit sickness asymmetrically
  (`CONTAGION_CHANCE`/`CONTAGION_SEVERITY`). Initial sickness is set by
  `--sickness` (both fighters) or `--sickness-rl`/`--sickness-ai`; `illness`
  does not multiply damage from the current `sickness` again, and `SICKNESS_*`,
  `TREAT_ENERGY_FRACTION` and `CONTAGION_*` are part of `CALIBRATABLE`.
  Acute sickness reduces work success through `work_effectiveness` without
  changing skill and `E` expenditure. `health`/`sickness` are character state:
  `condition_state()`/`load_condition()` transfer it between matches; there are
  no arena client saves anymore. In the campaign the character is
  `CampaignActor` on the same core: `E` — the daily action budget
  (`CAMPAIGN_ENERGY_MAX / actions_per_day` per action), `F` — `standing`,
  `H`/`sickness` — shared with the arena; `actions_left` remains a projection of
  `E`. There is a daily slice of sickness, death of the hero/characters, grace
  collapse of the organization (`power`/`cohesion <= 0.05` two days in a row,
  the check is idempotent within a day), role change on dismissal (no more than
  once a day; loss of office without replacement ends the episode with a neutral
  outcome), an infinite horizon and office income (`_apply_daily_income()`
  returns influence/favors by authority and reputation so that `E` remains a
  real action budget). The story chapter is set by the `storyline` block
  (`min_day`, `deadline_day`, `win.standing_at_least`, `lose.standing_at_most`
  + `lose.days`): `_check_storyline()` ends it with `win`/`lose`/`neutral`, and
  without the block the world remains infinite. The production free-life world
  does not set `days`: `sandbox` disables the chapter and the horizon.
  Background and offline catch-up are limited by `campaign/clock.py` and
  `saved_at`. In `CampaignEnv` there is `TREAT_SELF` (one action of the day,
  removes `0.20` sickness) and `target_mode="all"` by default — actions on all
  available addressees. The arena UI, the tactical field and the campaign header
  show sickness; the environmental sickness reservoir and acute wounds are
  closed by the first slice of `ArenaEnvironment` (§2.3.5), campaign
  transmission — by contact in one node; persistent wounds are implemented by
  slice A2 (`wound`). The first slice of the real-time planner is
  `campaign/planner.py`: `schedule_intent()`/`IntentQueue` postpone events to
  future days, they are executed at the start of `end_day()` before the AI move
  and are included in the world snapshot; a character with `autonomous: true`
  assigns contacts itself. Slice 2 (A4, 2026-10-31): intent priorities,
  cancellation by condition (`cancel_when`/`condition_holds`) and the policy of
  autonomous characters through a common `campaign_success_chance`. Intraday
  ticks are closed by A5: `CampaignClock.slot` and `WorldEngine.tick(max_slot=...)`;
  the production planner of the end-to-end player loop is open.
- The second clock `core41.SimulationClock` is implemented: speeds
  `pause/1x/2x/4x/8x/16x`, auto-pause (including `SICKNESS_CRITICAL`) and
  limited catch-up; this is the **arena** clock. The automata campaign and free
  mode live by physical time `1:1`, where acceleration is only an explicit
  `speed` multiplier.
- The `agents` layer is implemented: `BDIPolicy` with online update,
  `QTablePolicy`, `MLPPolicy` (tanh-hidden=16, no PyTorch, with a target network)
  and the CLI `python -m agents.train`. The feature
  vector is 22 (18 previous, a stable action code and three environment features:
  `env_pressure`, `env_season` and the vulnerability window `env_window` from
  slice A1), checkpoints — `CHECKPOINT_VERSION = 3`; BDI
  v0/v1/v2 and MLP v1/v2 migrate by zero-padding, an old MLP without a target
  network copies online weights into the target. `--max-steps` by default
  depends on the environment: `arena=2000`, `duel=160`, `campaign=30`; Python API
  and CLI defaults are aligned. Held-out `qtable`/`mlp` without a checkpoint are
  warmed up (`--eval-baseline-episodes`, default 50) and marked with
  `trained_episodes`/`policy_source`; an explicit `--eval-checkpoint NAME=PATH`
  disables warm-up. `win_rate` is accompanied by a Wilson CI
  (`win_rate_ci`); for production selection there is `--save-best`/
  `--best-every`/`--best-eval-episodes`, and `--eval-campaign-baselines` adds
  warmed baseline rows to the campaign held-out matrix.
- The environment actor `ArenaEnvironment` is implemented: with `with_env=True`
  `ArenaMatch`/`BattlefieldModel` receive a real `env`, which by schedule adds
  exhaustion/relief, an environmental source of sickness
  (`ENV_ILLNESS_INTERVAL`/`ENV_SICKNESS`) and acute wounds
  (`ENV_WOUND_INTERVAL`/`ENV_WOUND_DAMAGE`), takes into account seasonality
  (`SEASONS`, `ENV_SEASON_LENGTH`) and asymmetry (the primary side receives the
  full effect, the secondary — `ENV_SECONDARY_SHARE`). `public_state()` returns
  the observable schedule in `Observation.env_pressure/env_season`, including
  `illness`/`wound`. The environment has its own logistic economy with a goal:
  `goal`/`collapse` are background events that change `work_bonus` and support
  but do not end the match. `ArenaEnv` defaults to `with_env=True` (train/serve
  alignment); with `with_env=False` there is no environment and the previous
  calibration is preserved.
- The arena client has been removed; `core41` remains the duel library, and the
  legacy war core is available only in the archive `experiments/simulation.py`.
- The dialogue layer `campaign/dialogue/` is implemented — read-only over BDI and
  the campaign, without LLM and statistics. Data lives in `configs/dialogue/`,
  Python interprets it. D0 (parsing), D1 (questions about the world), D1.5
  (compositional synthesis), D2 (QUD, referents, memory), D3.1 (comparisons),
  D4 (speech acts), D5.1–D5.4 (discourse, registers, aggregation,
  `topics`), D3.2 (counterfactual engine), D6.1 (lexicon audit),
  D6.2a–d (negation,
  the "that" clause, `predicate_relations`, conditions/concessions, indirect and
  direct speech), D6.3 (disclosure and lies), D6.4 (goals, planner,
  bridge to actions, imperatives and aliases), D7.0 (history, rollback,
  hints), D7.1 (social actions through the bridge), D7.2 (movement
  along the player's geometry), D7.3 (time and pace through text) and D7.4
  (scene description from visible story events, works and other events) are
  done.
  In chat, `DialogueChatScreen` selects the style
  manually; the auto mode `DialogueSession(style_id=None)` is available
  through the session API. End-to-end counterfactuals are reachable: `believe`,
  `have` and `fight` yield `changed`. Tests — `tests/test_d3_counterfactual.py`,
  `tests/test_d6_grammar.py`, `tests/test_d6_lexicon.py`,
  `tests/test_d6_disclosure.py`,
  `tests/test_d6_planner.py`, `tests/test_d6_bridge.py`,
  `tests/test_d6_actions.py`, `tests/test_d7_console.py`,
  `tests/test_d7_social.py`, `tests/test_d7_movement.py`,
  `tests/test_d7_time.py`, `tests/test_d7_narrator.py`.
- The full migration of the rest of the UI, saves and organizational scales of
  the campaign is **not complete**: the character is already on `E/F/H`, but
  `power/cohesion/...` remain legacy projections of the world. Persistent wounds
  and intraday actions are closed; the full migration of organizational scales,
  the link between campaign strategies and the arena plan, and the strategic
  environment policy (`force/defense/in_open`) are open.
  Health calibration must be repeated after the migration and a change of
  policies. A BDI/QTable checkpoint is loaded into active scenes explicitly
  (`--checkpoint`) or found automatically (`agents/checkpoints.py`:
  `checkpoints/`, `best.json` → `latest.json` → fresh `*.json`,
  `--no-auto-checkpoint`, `--list-checkpoints`); the campaign autopilot uses the
  same path. `--save-best` selects the best held-out checkpoint during training.
- The next step is the production planner of the end-to-end player loop,
  the automatic career of the policy, the full migration of organizational
  scales and the economy of collapse/legitimacy (see §7), without passing the
  arena slice off as the whole world.
