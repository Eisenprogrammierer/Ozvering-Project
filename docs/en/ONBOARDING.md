# Onboarding: a map of the project by needs

> **Role of this document.** This is a navigation map for the first entry into
> `Ozvering-Project`: what to launch, where the layer you need lives, which
> tests and documents to read. The document does not replace the canon and the
> specifications but helps you find the right one quickly.
>
> **Verification date:** 2026-12-08. Checked against code and tests, not only
> against the README. The full suite is 2408 tests, the run is green (the Soar
> timing test under full load is unstable and passes separately). If the document
> diverges from the code, trust the code and tests; a divergence is better fixed
> immediately.
>
> **Source of truth:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md). The order of
> document priorities is described at its start.
>
> **Demo:** [`DEMO.md`](DEMO.md) — quick launch, a verified path and an honest
> list of limitations.
>
> **Update date of §3.2, §3.3, §4.1, §4.3, §5.9, §5.10, §6:**
> 2026-11-14 (after D3.2, D5.4, D6.2a–d and D6.3).

---

## 1. In five minutes: launch and see the game

All commands are run from the repository root.

### 1.1. Environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
# optional: Soar SML for Phase 2 (manylinux x86_64 only)
pip install -r requirements-soar.txt
```

Use `venv/bin/python`: the system Python may not have `pygame-ce`.
The GUI needs a real display. For tests and rendering checks — dummy SDL:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy venv/bin/python -m pytest -q
```

### 1.2. Main launch

```bash
venv/bin/python main.py
```

Without a flag, the modern client `view/` opens — the main menu
"Operation Ozverin". This is the main game path.

### 1.3. First game scenario

1. "New game".
2. Choose a role: Emperor, Speaker of Parliament, High Priest,
   Director General or Free Citizen. On the left is the list, on the right the
   full description of the role; the choice is highlighted, but the campaign
   does not start yet.
3. Press "Continue".
4. Fill in the hero's identity: name, gender, origin, vocation, value,
   weakness and main trait. Each section shows a full description
   and its effect on needs/traits; there are "Random name" and "Random
   personality".
5. Press "Start campaign" and page through the novella
   ("Next"/"Skip").
6. For a lore role, the `gameplay` scene starts after the novella; for
   `free_citizen` — a world scene, where the archetype sets the starting office.
7. A lore role opens the automata campaign: four factions, the player's works
   with a performer organ, the log, buttons "Start · 1 slot", "Speed up · ×N",
   "Slower · ×N" and "Codex". The campaign runs in real time: `1×` is
   a physical second, the speed-up button raises the multiplier (by default
   up to `×32`), and "Slower" cancels one speed-up and never drops below
   `1×`; there is no pause and no rewind. A side has no action budget: each work
   occupies the personal slot of the selected performer for the duration of the
   process. While suitable characters have no free slot, a new work does not
   start. One-shot works
   show "already completed" after execution, works with a limit —
   "exhausted", and conditions like "first you need: …" are visible right in the
   list.
8. The "COMMS" button in the free area at the top right opens the in-game chat
   with the agent (`view/screens/dialogue_chat.py`): choice of faction, character and
   response style. The agent's answer passes through the parser, dialogue state,
   inference, plan, social and discursive layers, then register synthesis. If
   the phrase is parsed as an order, threat or promise, the chat first tries
   `act` and changes the campaign; an ordinary question stays read-only. Orders
   are available only for your own side. Details — §5.9.
9. "Codex" shows all characters and automata, including faction organs.
   For an entry of your own faction, the bottom of the card has action buttons: a character
   can be promoted, rewarded, supported or interrogated; an organ — reinforced,
   reformed, purged or supplied. An action occupies the performer's personal slot
   and is applied when the process completes. Your own character
   cannot be reinforced — such actions show the reason "cannot be applied to
   yourself".
10. "Network" opens the grid of your faction's organs connected by the field
    `links`: `Panzerwaffe ↔ Wehrmacht ↔ Imperial Headquarters` — this is
    adjacency, not a vertical chain of command; the selected node highlights itself and its neighbours.
    On the "AUTOMATA" tab the selected organ gives an order to another automaton
    (the target is chosen by clicking a node), on the "INFLUENCE" tab you can reinforce the
    organ, on the "PERSONNEL" tab — influence a person. For a transfer,
    choose the `transfer` action, then the target organ by clicking a node:
    available targets are highlighted, the old post is freed and goes into
    the vacancies. Clicking an organ from "PERSONNEL" without a selected transfer
    returns to "INFLUENCE". Other factions are unavailable in the network.
    Each interaction or order occupies the performer's personal slot;
    there is no separate end-turn button.
11. There is no hard turn limit. The campaign runs continuously and ends
    when the defeat threshold fires or there is a stable advantage in
    progress (`score_after` + `score_streak`), after which the
    finale assembled from the state is shown. As the campaign goes on, the feed fills with
    a chronicle: episodes of works, interactions and decisions on reports.

"Continue" in the main menu opens only compatible saves —
automata, strategy or world. Legacy military snapshots are skipped: the game does not
throw the player back onto the old "Valley-1" map.

Verified by a headless run: menu → role selection → identity editor →
novella → `AutomataScreen`, then a run on personal slots,
codex, network, chat and rendering without exceptions. The automated tests of this path are
`tests/test_identity.py`, `tests/test_campaign.py`,
`tests/test_automata_campaign.py`, `tests/test_d4_social.py`.

### 1.4. Other modes

| What to open | Command | State |
|---|---|---|
| Modern campaign (default) | `venv/bin/python main.py` | works |
| The same explicitly | `venv/bin/python main.py --view` / `--campaign` | works |
| Automata editor | `venv/bin/python main.py --automata` | works |
| Alternative entry points | `venv/bin/python -m view`, `-m automata` | work |

`--fullscreen`/`-f`, `--checkpoint`, `--no-auto-checkpoint`,
`--checkpoints-dir` are passed through to the selected application.
`--list-checkpoints` prints the list and does not open a window.
The log is enabled only by the `--log` flag; `--log-file PATH` sets its own
path and also enables writing. The file is overwritten on each launch, and its
size is limited.

`-m` accepts a module name with dots, not a path: `python3 -m campaign/world`
and `python3 -m core41/arena` are syntactically invalid commands. The modules
`campaign.world` and `core41.arena` are libraries, so the correct
`python3 -m campaign.world`/`-m core41.arena` only print a hint.
The game is launched via `main.py --view`, and help and the core demo — via
`python3 -m core41` and `python3 -m core41 --demo`.

---

## 2. Navigator: need → route

| Need | Where to start | Key files | Check |
|---|---|---|---|
| "I just want to play" | §1.3, [`HOWTO.md`](HOWTO.md) §1 | `main.py`, `view/app.py` | `tests/test_gui_smoke.py` |
| "I want to launch a specific mode" | §1.4, [`CAMPAIGN_UI.md`](CAMPAIGN_UI.md) | `main.py` | `tests/test_view_strategy.py` |
| "I want to understand the world model" | §5.1, [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) | `core41/`, `campaign/core41_world.py`, `campaign/agent_model.py` | `tests/test_core41.py`, `tests/test_lore_characters.py`, `tests/test_free_mode.py` |
| "I want to understand the formulas" | [`FORMULAS.md`](FORMULAS.md) | `core41/model.py`, `core41/arena.py`, `campaign/` | `tests/test_math_model.py`, profile tests |
| "I want to edit content without code" | §5.2, [`CONTENT.md`](CONTENT.md) | `configs/` | `tests/test_content_pipeline.py` |
| "I want to edit the modern GUI" | §5.3, [`CAMPAIGN_UI.md`](CAMPAIGN_UI.md) | `view/` | `tests/test_gui_smoke.py`, `tests/test_view_*.py` |
| "I want to change the automata campaign" | §5.4, [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) | `campaign/automata.py`, `campaign/fractal.py`, `campaign/geometry.py`, `configs/campaigns/` | `tests/test_automata_campaign.py`, `tests/test_automata_network.py`, `tests/test_geometry.py` |
| "I want to train an agent" | §5.6, [`AGENTS.md`](AGENTS.md), [`HOWTO.md`](HOWTO.md) §2 | `agents/`, `core41/` | `tests/test_train_cli.py` |
| "I want to add a mechanic" | §5.5 | layer per §3.2 | profile tests |
| "I want to understand saves" | §5.7 | `view/support/save_system.py` | `tests/test_save_system.py` |
| "I want to understand dialogue with agents" | §5.9 | `campaign/dialogue/`, `configs/dialogue/` | `tests/test_d0*.py` … `tests/test_d5_*.py` |
| "I want to understand how Soar and RiveScript work" | [`COGNITION.md`](COGNITION.md) | `campaign/cognition/` (facade, compilers, `RiveNlu`, `SoarNpcPolicy`, `SoarNpcPool`, `SoarIntentionPool`, `SoarRlTrainer`, macros, `corpus_builder`; legacy `ChartParser`/`InferenceEngine`/`NeedPolicy` — explicit fallback with `LEGACY_ROLE`), `campaign/npc_decisions.py`, `configs/rive/`, `configs/soar/` and `configs/cognition/golden_corpus.json` | `tests/test_cognition_*.py`, `tests/test_soar_full_runs.py`, `tests/test_npc_decisions.py`, `tests/test_soar_bridge.py`; `python -m campaign.cognition.rive_compiler --check`; `python -m campaign.cognition.nlu_lint`; `python -m campaign.cognition.corpus_builder --check`; `python -m campaign.cognition.soar_compiler --check`; `python -m campaign.cognition.intention_compiler --check`; `python -m campaign.cognition.faction_compiler --check`; `python -m campaign.cognition.reaction_compiler --check`; `python -m campaign.cognition.rl_compiler --check` |
| "I want to check that I broke nothing" | §5.10 | `tests/` | `pytest -q` |

---

## 3. Where things live

### 3.1. Entry point and clients

`main.py` — the single entry point. It only parses flags and hands
control to one of the applications.

| Path | What it is | Role |
|---|---|---|
| `main.py` | launch dispatcher | flags → `view/`, `automata/` |
| `view/` | modern client | menu, roles, novella, automata campaign, civil strategy, daily world, chat, saves |
| `automata/` | automata editor | state/transition graph, JSON storage, no game model |
| `core41/` | target 4-2-1 slice | arena, duel, health/illness/wounds, clock, environment |
| `campaign/` | daily world and campaign | roles, presets, the active `Core41WorldEngine` (`core41_world.py`), the compatible `WorldEngine` (`world.py` + `world_*.py`) for `CampaignEnv` and parity tests, `CampaignEnv`, `AutomataCampaign`, BDI of the player and NPCs (`actor.py`, `character.py`), daily routine `routine.py`, NPC policy `npc_policy.py` and decision metrics `npc_decisions.py`, organ network `fractal.py`, derived assets `faction_state.py`, reports (`dispatch.py` + `dispatch_*.py`), metrics `qualitative.py`, audit `audit.py`, saves |
| `campaign/dialogue/` | deterministic dialogue | parser, inference, answer plan, synthesis, styles, discourse, comparisons, counterfactuals, speech acts, memory |
| `agents/` | trainable policies | BDI/QTable/MLP, checkpoints, `agents.train` |
| `campaign/agent_model.py` | campaign character-agent | BDI, 16 needs, traits, morale, panic, role divisions; death by health |
| `docs/history/WARFARE.md` | historical specification | legacy squads, orders and simulation; not part of production |

### 3.2. Layers and dependencies

Simplified:

```text
main.py
  ├─ view/        modern GUI + story
  │    ├─ campaign/  world, presets, automata campaign
  │    │    ├─ campaign/dialogue/  dialogue layer (D0–D5.4, D3.2, D6.2a–d, D6.3, D6.4, D7.0–D7.4)
  │    │    └─ agent_model.py / core41
  │    ├─ view/support/  adapters, saves, time, effects
  │    └─ view/ui/       screen manager, HUD, widgets, assets
  └─ automata/    independent editor
```

Practical rules:

* `core41/` — the target 4-2-1 core; arena physics changes belong here.
* `campaign/` — daily world and campaign rules; do not rewrite arena
  constants without recalibration.
* `campaign/core41_world.py` — the active daily world of free mode
  (`Core41WorldEngine`); this is what the main "New game" flow opens.
  The quick campaign from the menu remains on `CampaignEnv`/`WorldEngine`.
  `campaign/world.py` and `world_*.py` remain the compatible `WorldEngine`
  for `CampaignEnv` and parity tests, and `campaign/world_campaign.py` is a
  data adapter (in particular `free_start_entry`); they are not a second
  game engine.
* `campaign/dialogue/` — dialogue layer: parser, inference, plans, synthesis,
  styles, state, speech acts, discursive layer, comparisons,
  counterfactuals, goals/bridge to actions and the headless text client. Fully
  data-driven: data lives in `configs/dialogue/`, Python only
  interprets it. The cross-cutting constraints of counterfactuals and negation
  are described in §5.9.
* `campaign/agent_model.py` — campaign character: BDI, traits, morale,
  panic and role divisions. The automata campaign and organizations use
  it for faction composition; death is counted by health, and `force` is
  the influence of a post. Legacy `warfare*.py` is removed; production imports
  do not depend on it, and the boundary is guarded by
  `tests/test_architecture_boundaries.py`.
* `view/` — presentation and input. Logic is best kept in pure modules
  (`campaign/`, `interaction/`), with a thin screen.
* `configs/` — data, not code. New content should be added by a
  JSON file and a loader where possible, without a new `if` branch in Python.

### 3.3. Content: what the package already ships

The state may change; look at the directory itself before editing.

| Path | Contents | Loader |
|---|---|---|
| `configs/roles/roles.json` | four lore campaign roles and `free_citizen` | `campaign.roles.RoleCatalog` |
| `configs/storylines/*.json` | storylines of four factions, `agora_campaign` and their scenes | `view.support.storyline` |
| `configs/campaigns/*.json` | automata campaign templates | `campaign.preset` |
| `configs/content/payload_kinds.json` | registry of `payload` kinds; other UI content — on demand via `Content` | `core41.payload`, `view.support.content.Content` |
| `configs/characters/traits.json` | 12 traits, archetypes, influence | `character_traits.load_traits()` |
| `configs/characters/bdi.json` | 16 desires | `bdi.py`, `campaign.agent_model` |
| `configs/characters/divisions.json` | 15 divisions | `campaign.divisions` |
| `configs/systems/*.json` | environment, events, dramatist | `systems.*` |
| `configs/naming/*.json` | lexicon and names | `naming.*` |
| `configs/dialogue/` | dialogue layer: ontology, lexicon, grammar, rules, facts, plans, synthesis, styles and auto-selection, state, social actions, discourse, comparisons, counterfactuals, goals, action aliases, text interface, bridge to the world | `campaign.dialogue.loader` |
| `configs/worlds/` | production world: `agora_world.json` (44 nodes, 72 offices, 65 actions after merging the catalogs, 8 items, 6 scenes), `actions/`, `scenes/`, `handlers/` (70 rules), `agora_strategies.json`, `biography.json` | `campaign.world.load_world()`, `campaign.actions`, `campaign.scenes`, `campaign.node_strategy` |
| `configs/automata/*.json` | **empty** (only `.gitkeep`): the editor reads the directory, but there are no automaton graphs in the package | `automata.storage.AutomataStore` |
| `configs/campaigns/base/automata/*.json` | executable automata of factions and organs (schema 2) | `campaign.state_machine` |
| `configs/strategy/`, `configs/automata/`, `configs/view/` | empty (`.gitkeep`) | the corresponding loaders |

The content test suite lives separately: `tests/fixtures/content/`.
`tests/conftest.py` substitutes the working directories with fixtures, so tests
do not depend on production storylines. The production world for a quick campaign —
`configs/worlds/agora_world.json`; the same copy in
`tests/fixtures/content/configs/worlds/` is needed only by tests.

---

## 4. GUI: what is ready and what is not

### 4.1. Actual state

The GUI exists and is playable, but it is a **working first slice, not release
polish**.

Verified:

* `tests/test_gui_smoke.py` raises the real `view.App.run()` loop under
  dummy SDL: menu, transition to the campaign, world screen, quick campaign.
* `tests/test_view_world.py`, `tests/test_view_strategy.py`,
  `tests/test_campaign.py` contain
  headless checks of the modern client.
* Full suite on 2026-12-08: **2408 tests**, green (the Soar timing
  test under full load is unstable and passes separately).
* Profile dialogue tests D0–D5.4 are green: `test_dialogue.py`,
  `test_d1_dialogue.py`, `test_d1_5_synthesis.py`, `test_d2_state.py`,
  `test_d3_comparison.py`, `test_d4_social.py`, `test_d5_discourse.py`,
  `test_d5_registers.py`, `test_d5_discourse_paragraph.py`.
* For D3.2 (counterfactuals), D6.2a (negation), D6.2b ("that"-clause) and
  D6.2c (`predicate_relations`) there is `tests/test_d3_counterfactual.py`
  (17 tests).
* For D6.2d (conditions, concessions, indirect/direct speech) —
  `tests/test_d6_grammar.py` (16 tests).
* For the D6.2d beam — `tests/test_d6_parse_beam.py` (11 tests):
  kind priority, width, determinism, canonical order.
* For the D6.2d paraphrase corpus — `tests/test_d6_paraphrases.py`
  (58 tests, 52 phrases in `configs/dialogue/paraphrases.json`).
* For D6.3 (disclosure and lies) — `tests/test_d6_disclosure.py`
  (19 tests).
* The full path "New game → role → novella → automata campaign →
  personal slots → network → chat → outcome" executed headless without exceptions.

### 4.2. What is playable now

* Main menu `view/`: new game, continue, quick campaign,
  saves, settings, exit.
* Four lore campaigns via `configs/roles/roles.json` and
  `configs/storylines/`: Empire, Republic, Cult of Earth, Trade Planet.
* Free citizen `free_citizen`: `agora_campaign` leads into the daily world
  `agora_world.json`; the archetype chooses the starting office, and without an
  archetype the player chooses it in the world.
* Visual novella, automata campaign screen with works,
  cost, chances, log and outcome; the story — a chronicle from
  `AutomataCampaign.narrative`, the finale and starting summary from the state.
* In-game chat with the agent: the "COMMS" button on the automata screen opens
  `DialogueChatScreen` (§5.9); an order or speech act changes the campaign,
  an ordinary question stays read-only.
* The automata editor.

### 4.3. Known limitations

* **The quick campaign from the menu uses the production world.**
  `configs/worlds/agora_world.json` is part of the package, so the screen
  starts immediately. If the file is deleted, a request appears to add a world to
  `configs/worlds/*.json`. "New game" does not depend on this: it goes
  through automata campaigns or the free `agora_campaign` mode.
* **The quick campaign remains on the compatible `WorldEngine`.**
  `CampaignQuickScreen` uses `CampaignEnv` (the training layer), while the
  main "New game" free flow uses `Core41WorldEngine`.
* **Assets are placeholders.** `configs/view/presentation.json` is absent from
  the package, so `AssetLoader` uses procedural stubs;
  real JPG/PNG files are not required to launch.
* **The "How to play" screen exists, but it is brief.** The menu item opens
  `view/screens/how_to_play.py` with the goal, controls and first steps;
  the extended reference remains in [`HOWTO.md`](HOWTO.md).
* **`view/` settings are saved, but not all are applied.** Sound,
  volume and fullscreen are applied immediately and survive a restart
  (`view/support/settings_store.py`); `animations` and `text_speed`
  are saved but do not yet affect rendering and text.
* **Saves, settings and logs are written to the user data-dir**:
  `OZVERING_DATA_DIR`, otherwise XDG `~/.local/share/ozvering`
  (`view/support/paths.py`). The log is created only with
  `--log`/`--log-file` and is overwritten on launch.
* **The `view/` save schema is versioned.** `SAVE_VERSION = 4`,
  `migrate_save()` covers the 1→2→3→4 path; when the snapshot changes,
  update the version, the migration and `tests/test_save_system.py`.
* **Balance and polish are a first slice.** The automata campaign is playable, but
  subjective balance, HUD readability and long progression are not yet
  calibrated as "a game for the player".
* **The dialogue layer — D6.2a–d and D6.3 are closed.** Done: D0
  (lexicon and parsing), D1 (questions about the world), D1.5 (compositional
  synthesis), D2 (QUD, referents, memory), D3.1 (comparisons, extended
  "why"), D4 (speech acts), D5.1 (discursive planner),
  D5.2 (auto-selection of register in the session API), D5.3 (aggregation, anaphora,
  theme-rheme), D5.4 (paragraph mechanism via `topics`), D3.2 (counterfactual
  engine), D6.2a (negation), D6.2b ("that"-clause), D6.2c
  (`predicate_relations`), D6.2d (conditions, concessions, indirect and direct
  speech, deterministic beam over `parsing.json`),
  D6.3 (disclosure policy and deterministic lies),
  D6.4 (conversation goals, planner, bridge to actions, imperatives and
  action aliases), D7.0 (headless text client, history, rollback,
  hints), D7.1 (speech acts via the bridge: `social_command`
  and other interactions, `has_authority`/`trusts` gates), D7.2
  (movement via text: `movement.json`, a route over the player's geometry,
  "near/far", read-only by default), D7.3 (time via
  text: `time.json`, waiting and phases of the day, pace, read-only plan),
  D7.4 (narrative layer: `narrator.json`, visible story events,
  works from `log`, `/look`, read-only).
  Cross-cutting counterfactuals are reachable: `believe → considers_outlaw`,
  `have → has_organ`, `fight → at_war_with` give `changed`. In the chat the style
  is chosen manually; the auto mode `DialogueSession(style_id=None)`
  is available only through the session API. Open: extending domain
  aliases as content grows and a runtime hook for style hints;
  `has_leverage`/`blackmail` are closed.

---

## 5. Routes by task

### 5.1. "I want to understand the model"

Reading order:

1. [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) — goal, 4-2-1 ontology,
   accepted decisions and boundaries.
2. [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md) — a detailed account of the target
   world model.
3. [`history/MODEL.md`](../history/MODEL.md) — historical specification of the
   archived legacy engine (`experiments/simulation.py`).
4. [`history/WARFARE.md`](../history/WARFARE.md) — archived specification of
   legacy squads and orders; it is not in production.
5. [`ALGORITHMS.md`](ALGORITHMS.md) — exact arena formulas, policy features,
   TD(0), checkpoints.
6. [`SUMMARY.md`](SUMMARY.md) — a condensed map, but verify it against the code.

Code:

* `core41/model.py`, `core41/arena.py`, `core41/duel.py` — the target core and
  the library arena;
* `campaign/agent_model.py` — campaign character: BDI, needs,
  traits, morale and panic; death by health;
* `campaign/core41_world.py` — the active daily world of an official
  (`Core41WorldEngine`) on `core41`: nodes, offices and characters are
  automata, actions are `Work`, resolution is `resolve_work`. This is the
  engine behind the `view/` screens; a library module, to launch the game —
  `main.py --view`, not `python3 campaign/core41_world.py`;
* `campaign/world.py` — the compatible `WorldEngine` (implementation in
  `world_core.py`, `world_entities.py`, `world_relations.py`,
  `world_career.py`, `world_actions.py`, `world_day.py`,
  `world_snapshot.py`, shared primitives in `world_support.py`). It is used
  by `CampaignEnv`, parity tests and the quick campaign from the menu; the
  main free flow in `view/` no longer relies on it. To launch the game —
  `main.py --view`, not `python3 campaign/world.py`;
* `campaign/automata.py` — the faction-automata campaign: the
  `AutomataCampaign` facade, implementation in `automata_core.py`,
  `automata_actions.py`, `automata_processes.py`, `automata_ai.py`,
  `automata_characters.py`, `automata_orders.py`, `automata_reports.py`,
  `automata_snapshot.py`, shared primitives in `automata_support.py`;
* `view/app.py` — the `App` and `main` facade; implementation in `app_core.py`,
  `app_storyline.py`, `app_scenes.py`, `app_flow.py`, `app_dialogue.py`,
  `app_saves.py`, `app_menu.py`, shared helpers in `app_support.py`;
* `view/screens/world_screen.py`, `automata_network.py` — screen
  facades; their methods are split across `*_core.py`, `*_events.py`,
  `*_draw.py` and profile modules (`world_screen_detail.py`,
  `world_screen_personality.py`, `automata_network_selection.py`,
  `automata_network_actions.py`), constants in `*_support.py`.

Supporting tests: `test_core41.py`, `test_canon.py`,
`test_lore_characters.py`, `test_campaign_env.py`, `test_math_model.py`.

### 5.2. "I want to edit content without code"

Start with [`CONTENT.md`](CONTENT.md). Typical actions:

* a new role — `configs/roles/*.json`;
* a new storyline — `configs/storylines/<id>.json` + `_scenes.json`;
* a new automata campaign — `configs/campaigns/<id>.json` and a role record
  with a `storyline_id` reference;
* shared factions, organs and works — `configs/campaigns/base/lore_factions.json`;
* hero personality options — `configs/characters/identity.json`;
* starting archetypes — `configs/characters/archetypes.json` and
  `free_start` in `configs/storylines/agora_campaign.json`; the launch mode
  is set by the storyline's `mode` and the role's `story_mode` (`free`/`chapter`);
* a new world — `configs/worlds/*.json` (production example —
  `agora_world.json`; test one — in `tests/fixtures/content/`); for
  free mode the world sets `sandbox`, `realtime`,
  `seconds_per_day` and `time_speeds`; the free world does not set
  `days` or a chapter — the story is not limited;
* a new automaton for the editor — `configs/automata/*.json`;
* events/environment/dramatist — `configs/systems/*.json`;
* names — `configs/naming/*.json`;
* character traits — `configs/characters/traits.json`;
* dialogue data — `configs/dialogue/*.json` (§5.9).

Check after editing:

```bash
venv/bin/python -m pytest -q tests/test_content_pipeline.py
venv/bin/python -m pytest -q tests/test_docs_consistency.py
```

If you added a new loader type or fields, you also need a test in
`tests/test_content_pipeline.py`.

### 5.3. "I want to edit the GUI"

First decide which client you need:

| Client | Folder | When to use |
|---|---|---|
| modern | `view/` | main game path, campaigns, new screens, chat |
| editor | `automata/` | graph automata editor |

Skeleton of a modern screen:

1. Create `view/screens/my_screen.py`, a descendant of
   `view.ui.screen_manager.BaseScreen`.
2. Implement `draw(screen)`, and if needed `handle_event(event)`,
   `update(dt)`, `on_escape()`.
3. Register the transition in `view/app.py` (facade) or in an existing
   screen. Large screens are assembled from mixins: see
   `world_screen.py`/`automata_network.py` and their
   `*_core.py`/`*_draw.py` modules.
4. Add a headless test: constructor, `draw` on a `pygame.Surface`,
   navigation and one or two clicks/events.

The automata editor screen uses `automata.kit.scene.Scene` and
`SceneManager`; see [`AUTOMATA.md`](AUTOMATA.md).

Tests:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  venv/bin/python -m pytest -q tests/test_gui_smoke.py
```

### 5.4. "I want to change the automata campaign"

Read [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md).

* Campaign template: `configs/campaigns/<id>.json` — factions, `scenario.mode:
  "automata"`, `action_process`, success model, outcome conditions, environment,
  events. Production campaigns have no hard `turns`.
* Automata data: `configs/campaigns/base/automata_defaults.json` —
  base needs and morale of characters, formulas and drivers of derived
  assets (`faction_state`), the organ model, statuses, interactions,
  personal slots (`action_process.character_slots`), real-time
  intervals and speeds.
  The core (`campaign/automata.py` + `campaign/automata_*.py`,
  `campaign/fractal.py`, `campaign/faction_state.py`,
  `campaign/preset.py`) reads these values through `campaign/defaults.py`;
  a template can override them via `scenario.realtime` and
  `scenario.model`.
* BDI, divisions and events: `configs/characters/bdi.json` (16 desires,
  beliefs and intentions), `configs/characters/divisions.json` (15 divisions),
  `configs/systems/events.json` (conditions, probability, visibility).
* Role: `configs/roles/roles.json` — `storyline_id` links a role to a
  storyline.
* Storyline: `configs/storylines/<id>.json` and `_scenes.json` — metadata and
  `gameplay`, the `identity_editor` flag. Lore campaigns have no authored
  scenes, choices and finales: they are assembled by `campaign/chronicle.py` from
  `AutomataCampaign.narrative`.
* Hero identity: `configs/characters/identity.json`, loader
  `campaign/identity.py`, screen `view/screens/identity_editor.py`.
* Logic: `campaign/automata.py` (`AutomataCampaign`: facade, works,
  cooldowns, personal slots, outcomes, interactions with organs,
  characters and automata orders to each other; implementation in
  `automata_*.py`), `campaign/work.py` (capability →
  `WorkPlan`/`Work`), `campaign/handlers.py` (JSON rules of the recipient by
  `form`), `campaign/work_trace.py` (trace and balance),
  `campaign/effects.py` (`apply_report` projection engine),
  `configs/campaigns/base/handlers/*.json` (effects instead of `effects` in the
  record), `campaign/fractal.py` (integrity and
  organ links, `links`, downscale/upscale, damage), `campaign/geometry.py`
  (metric graph without global axes, local angles, shortest paths,
  `distance`/`angle` in conditions), `campaign/faction_state.py` (derived
  assets, context, drivers), `view/screens/automata_screen.py` (main
  screen with a description of the selected work), `view/screens/automata_network.py`
  (grid of your faction, tabs "AUTOMATA"/"INFLUENCE"/"PERSONNEL"),
  `view/screens/dialogue_chat.py` (in-game chat, §5.9).

Checks:

```bash
venv/bin/python -m pytest -q tests/test_automata_campaign.py
venv/bin/python -m pytest -q tests/test_identity.py
venv/bin/python -m pytest -q tests/test_automata_network.py
venv/bin/python -m pytest -q tests/test_lore_characters.py
venv/bin/python -m pytest -q tests/test_gui_smoke.py
```

Do not change `score_margin`/`score_bias`/`outcome` without running the full set of
campaigns: this is balance, not just text.

### 5.5. "I want to add a mechanic"

1. Identify the layer: `core41` (arena physics), `campaign` (daily world,
   campaigns), `campaign/dialogue` (dialogue), `campaign/agent_model.py`
   (character-agent), `view/` (presentation only; widgets — `view/ui/`).
2. State the invariant and write the test before the implementation. For the model —
   `tests/test_math_model.py`/`test_core41.py`; for the campaign —
   `test_campaign_env.py`/`test_world.py`; for the GUI — `test_gui_smoke.py`;
   for dialogue — `test_d0*.py` … `test_d5_*.py`.
3. If the behaviour must be data-driven, first add the field/schema in
   JSON and the loader, then the code.
4. Update the profile document; for the arena — `ALGORITHMS.md`, for the
   campaign character — `SOURCE_OF_TRUTH.md`.
5. Run `pytest -q` and `git diff --check`.

### 5.6. "I want to train an agent"

In brief:

```bash
# arena, self-play
venv/bin/python -m agents.train --episodes 500 --seed 0

# duel slice
venv/bin/python -m agents.train --episodes 500 --seed 0 --env duel

# daily campaign (production world; --world overrides the path)
venv/bin/python -m agents.train --episodes 100 --seed 0 --env campaign \
  --policy bdi \
  --world tests/fixtures/content/configs/worlds/agora_world.json

# with saving and a held-out matrix
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
  --eval-episodes 50 --eval-seed 100000 \
  --eval-opponents bdi,qtable,random,mlp \
  --out saves/bdi.json --eval-out saves/eval.json
```

The full list of flags and interpretation of results — [`HOWTO.md`](HOWTO.md)
§2 and [`AGENTS.md`](AGENTS.md). An arena checkpoint is not suitable for a campaign:
the `supports_campaign` contract rejects it before `act()`.

### 5.7. "I want to understand saves"

* `view/support/save_system.py` — campaign slots, `SAVE_VERSION`, migrations.
* `saves/` — working directory (not committed).
* `tests/test_save_system.py` — versions, broken JSON, write/read,
  loading from pause.

When the shape of the snapshot changes, add a migration and a test with an old file.
The full arena state is not serialized: a match is deterministic by seed and
is replayed up to the saved tick.

### 5.8. "I want to debug"

* The log is enabled by a flag: `venv/bin/python main.py --log` (file
  `operation_ozverin.log` in the root, overwritten on launch, 5 MiB limit)
  or `--log-file PATH`. Without the flag no file is created. Watch `view.*`,
  `asset_loader`, `core.storyline`, `view.automata`,
  `view.dialogue_chat`.
* Headless launch without a window:

  ```bash
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy venv/bin/python main.py
  ```

* Checkpoints without a window: `venv/bin/python main.py --list-checkpoints`.
* Targeted tests are faster than a full run:

  ```bash
  venv/bin/python -m pytest -q tests/test_gui_smoke.py
  venv/bin/python -m pytest -q tests/test_automata_campaign.py
  venv/bin/python -m pytest -q tests/test_campaign.py
  venv/bin/python -m pytest -q tests/test_d4_social.py
  venv/bin/python -m pytest -q tests/test_d5_discourse.py
  venv/bin/python -m pytest -q tests/test_d5_registers.py
  venv/bin/python -m pytest -q tests/test_d5_discourse_paragraph.py
  venv/bin/python -m pytest -q tests/test_d3_comparison.py
  ```

### 5.9. "I want to understand dialogue with agents"

Read [`DIALOGUE_NLG.md`](DIALOGUE_NLG.md) and
[`CHAT_STYLES_PLAN.md`](../history/CHAT_STYLES_PLAN.md). In brief:

* dialogue is a read-only layer over BDI and the campaign, without LLM and statistics;
* dialogue is fully data-driven: ontology, lexicon, grammar, inference
  rules, plans, state policies, synthesis constructions, styles,
  `style_context`, `discourse`, `comparison`, `counterfactual`, `social`
  live in `configs/dialogue/`, Python only interprets them;
* check D0–D5.4:

  ```bash
  venv/bin/python -m campaign.dialogue.lint
  venv/bin/python -m campaign.dialogue.repl --side red --ask "Why does the Empire consider the Republic illegal?"
  venv/bin/python -m campaign.dialogue.repl --side blue --ask "Who rules the Republic?" --debug
  venv/bin/python -m pytest -q tests/test_dialogue.py \
    tests/test_d1_dialogue.py tests/test_d1_5_synthesis.py \
    tests/test_d2_state.py tests/test_d3_comparison.py \
    tests/test_d5_discourse.py tests/test_d5_discourse_paragraph.py \
    tests/test_d5_registers.py tests/test_d4_social.py
  ```
* input: a free Russian phrase → normalization → morphology →
  grammatical parsing → typed logical form;
* coherence: `campaign/dialogue/state.py` keeps the QUD, active referents
  and memory according to the `configs/dialogue/state.json` policy; short lines
  ("And for the Republic?", "Why?", "And he?") are restored from
  the previous turn;
* content: an immutable snapshot of the agent's knowledge → logical inference with
  tracing;
* answer: the plan chooses the meaning → a construction from `synthesis.json` →
  compositional synthesis (`realize.py`) → word forms (`morph.py`,
  the `pymorphy3` dictionary, not a neural network);
* **D5.1 — discursive planner**: `discourse.json` (moves,
  patterns, connectives), `_discourse` in `answers.py`,
  `render_moves` in `realize.py`. The neutral style does not split the answer
  into moves;
* **D5.2 — register auto-selection**: `style_context.json` (rules with
  `fact`/`field` conditions), `StyleEngine.resolve_for_context`.
  The player's explicit style wins over the rules. `DialogueSession(style_id=None)`
  = auto mode; the chat screen `DialogueChatScreen` does not show auto mode
  and always passes the manually selected style;
* **D5.3 — aggregation, anaphora, theme-rheme**: `discourse.connectives
  [].mode: plain|clause`, `discourse.patterns[].topic`,
  `discourse.anaphora` (types, move kinds, pronouns, min_length);
* **D5.4 — a 4+ move paragraph**: `DiscoursePattern.topics`, the order
  `topics → topic → moves` in `_ordered_moves`, the `detail` and
  `connectives` flags, the linter `_discourse_problems`. The production pattern
  `explanation_detailed` is enabled by the request "More detail" or
  the clarification "Why?"; tests — `test_d5_discourse_paragraph.py`
  and `test_d5_discourse_detail.py`;
* **D3.1 — comparisons**: `comparison.json` (relation, args,
  key_prefix, outcome constructions), `_answer_comparison` without
  `if a > b`. Extended "why" via `max_premises` in the plan;
* **D3.2 — counterfactuals**: `counterfactual.py`
  (`CounterfactualEngine.with_facts`/`compare`/`_differences`),
  `counterfactual.json` (whitelist `belief`/`asset`/`at_war_with`/
  `considers_outlaw`/`has_organ`, `max_steps`, `outcomes`), plans
  `cf_explain`, `cf_explain_with` and `cf_explain_yesno`; grammar
  `s_counterfactual*` including consequent and past forms. Parsed are
  "What if …?", "What if … were …?", "What would have happened if …?" and
  "…, then …". `world.predicate_relations` resolves the parse predicate into a
  world relation, so `believe`, `have` and `fight` give `changed`;
* **D6.2a–c — negation, consequence and predicate mapping**:
  `part:not` in `NEG`, rules `np_neg_v_np*`, `negated: true` and the exchange
  `remove`/`add`; `concept:then` and `consequent` as the comparison target;
  `predicate_relations` with the source fact `remove` for derived
  relations. Tests — `tests/test_d3_counterfactual.py`;
* **D6.2d — conditions, concessions, speech and beam**:
  `s_conditional` (`if … then …`), `s_concessive` (`although …`,
  "despite"), `s_indirect_speech` (`NP said that S`),
  `s_direct_speech` (a quote in "…"), the lexemes `concept:although`/
  `concept:despite`/`concept:that`/`quote:*`/`verb:say`; beam —
  `parsing.json` (`beam_width`, `kind_priority`, `prefer_depth`);
  paraphrase corpus — `paraphrases.json`.
  Tests — `tests/test_d6_grammar.py`, `tests/test_d6_parse_beam.py`
  and `tests/test_d6_paraphrases.py`;
* **D6.3 — disclosure policy and lies**: `disclosure.json` with policies
  `honest/partial/withhold/evasive/lie`, `disclosure` and
  `lie_probability` of the persona, a SHA-256 roll from seed/turn/topic,
  tracing `lied`/`truth_text` in `Answer.data`. Tests —
  `tests/test_d6_disclosure.py`;
* speech acts: `social.json` — acts (`command/promise/threat/
  offer/apology`), reactions (`accept/reject/evade/counter/clarify`),
  conditions (`AtomSpec`), effects (`commitment/refusal/evasion/
  counter_offer/clarification`). In the in-game chat an order phrase for your own
  side goes through `DialogueSession.act`: the bridge checks the available
  action and executes it in the campaign, and on refusal returns the reason.
  An ordinary question always goes through `respond` and does not change the world;
* memory: `DialogueMemoryStore` keeps significant facts and summaries by
  agents in the `dialogue` block of save version 3;
* extension: a new relation, type, lexeme, construction, phrase,
  word form, ellipsis fragment, speech act, style, auto-selection
  rule, connective, move, comparison, counterfactual relation are added by
  JSON;
* debugging: `--debug` prints the plan, the logical form and the inference tree;
  `Answer.data["discourse_trace"]` — the trace of the discursive layer
  (`connective`/`anaphora`); `Answer.data["social_trace"]` — the trace
  of the speech act;
* status: **D0, D1, D1.5, D2, D3.1, D3.2, D4, D5.1–D5.4, D6.1,
  D6.2a–d, D6.3, D6.4, D7.0–D7.4 — done**. Open: extending
  domain aliases and a runtime hook for style hints;
  `has_leverage`/`blackmail` are closed.

Related documents: open dialogue tasks —
[`TODO.md`](TODO.md), architecture —
[`DIALOGUE_NLG.md`](DIALOGUE_NLG.md) (history of phases D0–D7 —
[`history/DIALOGUE_NLG_PHASES.md`](../history/DIALOGUE_NLG_PHASES.md)),
style layer — [`CHAT_STYLES_PLAN.md`](../history/CHAT_STYLES_PLAN.md).

### 5.10. "I want to check that I broke nothing"

```bash
venv/bin/python -m pytest -q
venv/bin/python -m campaign.dialogue.lint
venv/bin/python -m pycodestyle $(git ls-files '*.py')
git diff --check
```

For GUI changes additionally:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  venv/bin/python -m pytest -q tests/test_gui_smoke.py tests/test_view_world.py
```

For content:

```bash
venv/bin/python -m pytest -q tests/test_content_pipeline.py tests/test_docs_consistency.py
```

For dialogue:

```bash
venv/bin/python -m campaign.dialogue.lint
venv/bin/python -m pytest -q tests/test_dialogue.py \
  tests/test_d1_dialogue.py tests/test_d1_5_synthesis.py \
  tests/test_d2_state.py tests/test_d3_comparison.py \
  tests/test_d5_discourse.py tests/test_d5_discourse_paragraph.py \
  tests/test_d5_registers.py tests/test_d4_social.py
```

---

## 6. Test map

| Area | Files | What they check |
|---|---|---|
| Archived canon and determinism | `test_canon.py`, `test_checks.py`, `test_math_model.py`, `test_advanced.py` | reproducibility, invariants, check scripts |
| 4-2-1 core and arena | `test_core41.py`, `test_clock.py`, `test_health.py`, `test_sickness.py`, `test_environment.py` | energy/force/health, illness, wounds, clock, environment |
| Campaign character | `test_lore_characters.py`, `test_archetypes.py` | needs, traits, role divisions, morale |
| Architecture boundaries | `test_architecture_boundaries.py` | no top-level imports of legacy in `campaign/`; `campaign.automata` does not load legacy combat |
| Daily world | `test_world.py`, `test_campaign_env.py`, `test_campaign_planner.py`, `test_campaign_clock.py`, `test_campaign_energy.py`, `test_free_mode.py`, `test_view_world.py`, `test_world_campaign.py` | `Core41WorldEngine`, compatible `WorldEngine`, `CampaignEnv`, planner, time |
| Automata campaign | `test_automata_campaign.py`, `test_identity.py` | works, cooldowns, outcomes, organs, identity, codex, determinism, snapshots |
| Reports and news | `test_campaign_dispatch.py`, `test_campaign_reports_overlay.py`, `test_campaign_overlays.py` | report queue, distortion, player choice, source memory, rumours, interceptions and countermeasures |
| Routine, metrics, audit | `test_campaign_routine.py`, `test_campaign_stats.py` | BDI daily routine, `CampaignStats`, qualitative levels, summaries |
| Work and content schemas | `test_world_work.py`, `test_action_processes.py`, `test_content_lint.py`, `test_content_schema.py` | single Work path, action processes, semantic linter and JSON Schema |
| Perception and provenance | `test_perception.py`, `test_provenance.py`, `test_items.py`, `test_free_clock.py` | visibility, source of knowledge, automaton items, free clock |
| Dialogue D0 | `test_dialogue.py` | ontology, lexicon, grammar, golden parses, JSON-only extension |
| Dialogue D1 | `test_d1_dialogue.py` | questions about the world, evidence, ignorance, determinism, read-only |
| Dialogue D1.5 | `test_d1_5_synthesis.py` | compositional synthesis, morphology, extension by JSON |
| Dialogue D2 | `test_d2_state.py` | QUD, pronouns, ellipsis, match memory, save |
| Dialogue D3.1 (comparisons) | `test_d3_comparison.py` | greater/less/equal/unknown, key_prefix, max_premises |
| Dialogue D3.2 (counterfactuals) | `test_d3_counterfactual.py` | outcomes, whitelist, read-only, `predicate_relations`, consequent |
| Dialogue D4 | `test_d4_social.py` | acts, reactions, conditions, effects, `commitments`, JSON-only extension |
| Dialogue D5.1 | `test_d5_discourse.py` | moves, patterns, connectives, neutral path, anti-repetition of connectives |
| Dialogue D5.2–D5.3 | `test_d5_registers.py` | registers, auto-selection by context, explicit style wins, empty catalog |
| Dialogue D5.3–D5.4 | `test_d5_discourse_paragraph.py` | mode plain/clause, anaphora, theme-rheme, `topics` and the 4+ move order |
| Dialogue D6.2a–c | `test_d3_counterfactual.py` | `NEG` parsing, `remove`/`add` exchange, "that"-clause, predicate mapping |
| Dialogue D6.2d | `test_d6_grammar.py`, `test_d6_parse_beam.py`, `test_d6_paraphrases.py` | conditions, concessions, indirect/direct speech, beam, paraphrase corpus, JSON-only, determinism |
| Dialogue D6.3 | `test_d6_disclosure.py` | policies, outcomes, deterministic lies, topic, read-only |
| Dialogue D6.4 | `test_d6_planner.py`, `test_d6_bridge.py`, `test_d6_actions.py` | goals from JSON, step order, `done`/`blocked` checks, bridge off by default, real action, read-only `ask`, imperatives and action aliases |
| Dialogue D6.1 | `test_d6_lexicon.py` | an alias does not duplicate its own form, the linter notices a duplicate, useful aliases are preserved |
| D7.0 (text client) | `test_d7_console.py` | history, dialogue and campaign rollback, hints from data, commands and history limit |
| D7.1 (social actions) | `test_d7_social.py` | `interaction` of acts, five campaign interactions, authority/trusts gates, actions_disabled, TextGame routing, rollback |
| D7.2 (movement) | `test_d7_movement.py` | `movement.json`, `move` parsing, route and band by the player's geometry, read-only, `already`/unknown/no path, TextGame and location rollback |
| D7.3 (time) | `test_d7_time.py` | `time.json`, `wait`/`speed` parsing, waiting and phases of the day, pace multiplier, limits, read-only, TextGame and time rollback |
| D7.4 (description) | `test_d7_narrator.py` | `narrator.json`, story visibility, works from `log` without duplication, event kinds, fallback, importance/forms/outcomes, limit and chronology, read-only, `/look` |
| GUI `view/` | `test_gui_smoke.py`, `test_campaign.py`, `test_view_world.py`, `test_view_strategy.py` | live loop, screens, navigation, rendering |
| Content | `test_content_pipeline.py`, `test_story_arcs.py`, `test_docs_consistency.py` | loading/editing/deleting JSON, links |
| Agents | `test_train_cli.py`, `test_checkpoints.py`, `test_health.py`, `test_sickness.py` | CLI, checkpoints, policies |
| Tools | `test_automata.py`, `test_automata_ui.py`, `test_naming.py`, `test_people.py`, `test_organizations.py`, `test_systems.py`, `test_interaction.py` | editor, names, organizations, systems, interactions |
| Saves and long runs | `test_save_system.py`, `test_soak.py` | migrations, compatibility, long play |

`tests/conftest.py` substitutes production content with
`tests/fixtures/content/`. If a test must read a production config,
it does so explicitly.

---

## 7. Documentation map

| Document | When to read |
|---|---|
| [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) | first; goal, ontology, decision priority |
| [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md) | details of the target 4-2-1 model |
| [`COGNITION.md`](COGNITION.md) | Soar and RiveScript: flags, runtimes, compilers, corpus and tests |
| [`history/MODEL.md`](../history/MODEL.md) | historical specification of the legacy `simulation.py`, constants |
| [`history/BASELINE.md`](../history/BASELINE.md), [`history/DESIGN_ADVANCED.md`](../history/DESIGN_ADVANCED.md) | historical baseline and design of lossy/LOD/entropy |
| [`history/WARFARE.md`](../history/WARFARE.md) | archive: legacy squads, orders, simulation |
| [`CAMPAIGN_UI.md`](CAMPAIGN_UI.md) | modern client `view/`, campaign flows |
| [`history/UI.md`](../history/UI.md) | historical legacy client `ui/`, scenes, saves, RTS |
| [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) | campaigns of four faction-automata, the work pipeline and handler rules |
| [`history/WORK_MECHANIC_GAP.md`](../history/WORK_MECHANIC_GAP.md) | the original GAP analysis of work as a message and the closure status (§0.1) |
| [`WORK_MECHANIC_PLAN.md`](../history/WORK_MECHANIC_PLAN.md) | status and remainder of the work migration |
| [`AUTOMATA_GEOMETRY.md`](AUTOMATA_GEOMETRY.md) | semantic geometry: metric graph, local angles, paths |
| [`CONTENT.md`](CONTENT.md) | JSON content, loaders, adding/editing |
| [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md) | BDI, 15 divisions, events and derived faction assets |
| [`DATA_DRIVEN_CORE_GAPS.md`](../history/DATA_DRIVEN_CORE_GAPS.md) | only open GAP items; the full audit is in `history/` |
| [`DATA_DRIVEN_CORE_PLAN.md`](../history/DATA_DRIVEN_CORE_PLAN.md) | only open phases; the full plan is in `history/` |
| [`DIALOGUE_NLG.md`](DIALOGUE_NLG.md) | dialogue without LLM: architecture, parsing, synthesis, epistemics |
| [`CHAT_STYLES_PLAN.md`](../history/CHAT_STYLES_PLAN.md) | style layer: register profile, auto-selection, discourse |
| [`CONTENT_PLAN_LORE.md`](../history/CONTENT_PLAN_LORE.md) | content plan based on `лор.pdf`: predicates, entities, works, automata |
| [`AGENTS.md`](AGENTS.md), [`ALGORITHMS.md`](ALGORITHMS.md) | policies, training, formulas, checkpoints |
| [`AUTOMATA.md`](AUTOMATA.md) | automata editor |
| [`ORGANIZATIONS.md`](ORGANIZATIONS.md), [`NAMING.md`](NAMING.md), [`SYSTEMS.md`](SYSTEMS.md), [`INTERACTION.md`](INTERACTION.md) | profile tools and layers |
| [`WORLD.md`](WORLD.md), [`history/STRATEGY.md`](../history/STRATEGY.md) | the world of an official and the legacy strategy |
| [`SUMMARY.md`](SUMMARY.md) | condensed map, but verify against the code |
| [`TODO.md`](TODO.md) | what is open and what to do next |
| [`HOWTO.md`](HOWTO.md) | practical commands: play, training, contribution |

---

## 8. Invariants and prohibitions

* `.gitignore` contains a rule for PDF (`лор.pdf` and similar) — do not
  delete it.
* Campaign work goes through a single path: capability → `campaign/work.py` →
  `campaign/handlers.py` → `WorkReport` → `campaign/effects.apply_report`.
  Do not add `effects`/`failure` back into the capability: the effect lives in
  `configs/campaigns/base/handlers/*.json`.
* `campaign/agent_model.py` — campaign character: its death is counted
  by health, and `force` is influence; do not mix this with the legacy arena.
* `core41/` — the target core; changes to arena physics require tests and
  calibration.
* `campaign/` — daily world; do not rewrite arena constants for the sake of
  campaign rules.
* `campaign/dialogue/` — dialogue layer; data-driven rules are
  mandatory. A new act, reaction, construction, phrase, style, auto-selection
  rule, connective, move, comparison or lexeme are added by JSON;
  Python only interprets. LLM, embeddings, statistical
  ranking are prohibited. Do not touch the 16 needs in
  `configs/characters/bdi.json`. `realization.json` is only an
  emergency fallback.
* `configs/` — data. New content must not require code changes if
  a loader already exists for it.
* Determinism by seed is part of the contract; do not add unjustified
  `random`/time to game calculations.
* Saves are versioned; changing the shape of the snapshot requires a migration and a
  test.
* Public modules and functions have docstrings; style — `black`/`pycodestyle`,
  line length 79.

---

## 9. First-day checklist

- [ ] `venv/bin/python main.py` opens the main menu.
- [ ] "New game" → role → novella → automata campaign.
- [ ] "COMMS" opens the chat, the agent answers, the style changes.
- [ ] After a work, a chronicle episode appears in the feed, and the finale contains
  the score, thresholds and decisive episodes.
- [ ] `venv/bin/python main.py --automata` opens the editor.
- [ ] `venv/bin/python main.py --list-checkpoints` works without a window.
- [ ] `venv/bin/python -m campaign.dialogue.lint` prints
  "dialogue data is in order".
- [ ] `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy venv/bin/python -m pytest -q
  tests/test_gui_smoke.py` passes.
- [ ] `venv/bin/python -m pytest -q` passes (or you understand which
  failures already exist).
- [ ] You know where the layer you need lives per §3.2, and which document
  to read per §7.

If your need is not covered by the §2 table, start with §3.2: identify the layer
(core, campaign, dialogue, troops, GUI, content, agents), then open the
profile document from §7 and the corresponding test from §6. This is the shortest
path to the code you need.
