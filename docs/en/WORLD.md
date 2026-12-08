# WORLD.md — the shared world of an officeholder

> **Scope.** The document describes the **current** implementation of the
> day-based world on ``core41`` (``Core41WorldEngine`` in
> ``campaign/core41_world.py``). In the distribution it is opened by the
> ``free_citizen`` role through the ``agora_campaign`` storyline; in test fixtures
> the same engine runs the ``world_actor`` role. The target model is an infinite
> RTS with real time and 4-2-1; see [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md)
> and [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md). The current flow is not the
> target one. Day and organization formulas are in
> [`FORMULAS.md`](FORMULAS.md) §6–§9.
>
> The day world works on ``core41`` automata 4-2-1: nodes, offices,
> characters and factions are ``core41.Automaton`` instances, actions are
> ``core41.Work``, resolution is ``core41.resolve_work``, relations are
> ``Automaton.relations``. The transitional facades ``free_facade``,
> ``free_characters`` and ``free_time`` have been removed. The compatible
> ``WorldEngine`` (``campaign/world.py`` + ``world_*.py``) and the
> ``campaign/world_campaign.py`` adapter remain in the tree:
> ``WorldEngine`` is used by ``CampaignEnv``, parity tests and the quick
> campaign, and the screen takes ``free_start_entry`` from
> ``world_campaign``. The main free mode in
> ``view/`` runs only through ``Core41WorldEngine``; the quick campaign from
> the menu remains on ``CampaignEnv``/``WorldEngine``. Coalitions are
> cancelled as a free-mode layer, LOD is deferred indefinitely, storyline
> chapters are not implemented. There are no finale scenes
> (win/lose/neutral) — this is a project invariant.

The document describes the main flow of the day-based world: the player creates
a person, takes an office inside a chosen automaton and acts in a world where
all structures move by themselves. In the distribution this flow is opened by
`free_citizen`: the archetype sets the starting office, and without an archetype
the player chooses it themselves. The `world_actor` role with a full biography
and a separate automaton choice remains in the test fixtures and runs the same
`Core41WorldEngine`. This is not a separate simulator per role and not the civic
strategy "Charter of Agora"; that flow remains legacy.

## 1. Status and boundaries

* `free_citizen` is the main role of a new game, leading into the day-based
  world: a role without a mandate and a faction. The `agora_campaign` storyline
  declares `mode: free`, and the role's `story_mode` confirms the choice; the
  same scheme with `mode: chapter` starts a campaign chapter. The starting
  point is chosen by the archetype's `free_start` (`street_musician`,
  `school_student`, `artisan` and others), and the game runs on
  `Core41WorldEngine` (`campaign/core41_world.py`) on the basis of
  `core41` automata 4-2-1, without legacy RTS state.
  The production world is `configs/worlds/agora_world.json` (44 nodes,
  72 offices, 65 actions after merging `action_catalogs`, `norms`,
  `sandbox`).
* **World on core41.** `campaign/core41_world.py` assembles `Core41WorldEngine`
  from `agora_world.json`: node → `core41.Automaton`, office → post automaton,
  character → automaton with relations to the hero, action → `core41.Work`.
  The free resident is a separate player automaton that is not auto-played.
  The screen uses `Core41WorldEngine` directly. Coalitions are cancelled as a
  free-mode layer; LOD is deferred indefinitely; storyline chapters are not
  implemented.
* `world_actor` is the role of the test fixtures
  (`tests/fixtures/content/configs/roles/roles.json`): full biography,
  choice of automaton and office, the same `Core41WorldEngine`. The compact test
  world lies in `tests/fixtures/content/`.
* The storylines of the four factions lie in `configs/storylines/` and lead
  into automaton campaigns, not into the day-based world.
* `agora_campaign` is an infinite RTS sandbox: time runs in physical
  seconds, speed is not below `1x`, without rewind; `days`, the world chapter
  and `world_outcome` are disabled by the `sandbox`/`realtime` flags, and the
  production world does not define `days`. Storyline chapters are not
  implemented for free mode (project invariant — no finale scenes). Details
  are in §5 and invariant 16 of [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md).
* `faction_leader` remains only in the test fixtures and the legacy
  "Charter of Agora" flow; it is absent from the production catalog
  `configs/roles/roles.json`. The role has the `legacy` tag, so
  `RoleSelectScreen` does not show it in the ordinary list.
* The legacy combat layer (`warfare*.py`) has been removed. `campaign/lod.py`
  remains in the tree, but in free mode LOD is deferred and the layer is not
  used. `campaign/world.py` does not import pygame and does not depend on RTS
  state.
* **`campaign/core41_world.py` is a library module, not an entry point.** The game
  must be launched via `venv/bin/python main.py --view` (or `--campaign`), and
  presets via `venv/bin/python -m campaign ...`. A direct
  `python3 campaign/core41_world.py` is not supported: when a file is launched, Python
  puts the `campaign/` directory into `sys.path`, and the package imports
  `core41`/`campaign` are not found. For access from code use
  `from campaign.core41_world import Core41WorldEngine`.
* **The `-m` notation is a dotted module name, not a path.** The command
  `python3 -m campaign/core41_world` fails with
  `No module named campaign/core41_world`: a slash separates directories, while `-m`
  expects `campaign.core41_world`. The correct library form
  `python3 -m campaign.core41_world` prints a hint about launching the game, because
  it is a module, not a CLI. Similarly `python3 -m core41/arena` is an error,
  while `python3 -m core41.arena` is a hint: this is the duel library, not a
  client. There is no separate arena client any more.
* The world screen is a view over `campaign/core41_world.py`. World data lies in
  JSON; action validation and the world turn are in pure Python.

## 2. Game flow

```text
choice of the free_citizen role
  -> personality editor (name, sex, origin, vocation,
     value, weakness, main trait)
  -> world_briefing
  -> WorldScreen: the archetype has set the starting office
     (without an archetype — choice of an office in the world)
  -> role change on dismissal or when choosing a new office
  -> defeat: death or collapse of the organization (game stops)
  -> infinite play without finale scenes (project invariant)
```

The test/legacy `world_actor` flow differs only in the entry point:
`role -> visual_novel -> biography (12 steps) -> choice of automaton and
office -> intro -> WorldScreen`.

> **Historical frame.** By the decision of the discussion, objective victory and
> the condition "survived to day 31" have been removed; the target model is an
> infinite RTS with real time in seconds and acceleration, as in Uboat. In free
> mode this already works: `FreeClock` converts physical seconds into days and
> slots, speed can be raised and lowered back, but not below `1x` and without
> rewind. **Project invariant: there are no finale scenes (win/lose/neutral) —
> no victory or defeat scenes at all.** The game stops only on character death
> (`health <= 0`) or organization collapse; dismissal is a role change.
> The main free mode does not use `WorldEngine`; clock and intraday slots work
> through `Core41WorldEngine`. `FreeClock` converts physical seconds into days
> and slots via `Core41WorldEngine.tick()`/`advance_days()`. The production world
> of free mode declares `sandbox`/`realtime`; authored worlds with `storyline`
> do not get chapters — storyline chapters are not implemented. The target
> model is described in [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md).

`CharacterCreationScreen` assembles a profile from answers: origin, family,
education, a formative event, vocation, two values, a flaw, a patron and
reputation. Skills, traits, relations, biography lines and suitability for
domains are derived from the answers.

`AutomatonSelectScreen` shows the world tree, polities, structures and
offices. Each office shows its powers, rank and the reason for unavailability.
The player takes an **office**, not the entire automaton.

## 3. World model

> A critical review of the formulas, experiments and open questions:
> [`history/WORLD_MODEL_REVIEW.md`](../history/WORLD_MODEL_REVIEW.md).
>
> The core of the 4-2-1 model, the decisions of the discussion and the
> expansion of questions 3–4:
> [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md).

The world is defined by a JSON file in `configs/worlds/`. The production set is
`agora_world.json`; the table below describes the schema sections and the volume
of the production world, while the compact test set lies in
`tests/fixtures/content/`:

The time mode is set by the world's fields: `sandbox: true` disables the chapter
and `world_outcome`, `realtime: true` enables `FreeClock`,
`seconds_per_day` sets the length of a day in physical seconds, and
`time_speeds` — the available multipliers `>= 1`. Details are in §5 and
invariant 16 of [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md).

Local scenes are connected by the `scene_catalog` field. `SceneSpec`
(`campaign/scenes.py`) defines the location, tags, public, works and
entry/exit rules; `public` becomes ordinary world characters with relations,
health and `entity_ref` addressing, and `works` — a subset of existing
`ActionSpec`. A scene does not create a second engine and does not replace a
node: it describes a local context on top of it.

| Element | In production | Meaning |
|---|---:|---|
| domains | 7 | `order`, `meaning`, `provision`, `status`, `knowledge`, `care`, `exchange` |
| polities | 10 | states, churches, leagues, houses, orders and city structures |
| nodes | 44 | institutions and property with hierarchy, interests and resources |
| offices | 72 | office templates by domain and semantic level |
| actions | 65 | shared actions with validation, price and outcome data; world `actions` + `action_catalogs` |
| scenes | 6 | street, school, temple, palace, market, barracks |
| characters | 20 + 17 | named people in three circles of acquaintance and the local public of scenes |
| personal actions | 6 | conversations and requests with relations and resources |
| norms | 1 | "Charter of Agora" — the `entity_ref` addressee for references to law |
| items | 8 | personal inventory with an `I/O/H/S/F/E/W` automaton or without one |
| skill branches | 3 | nine skills with ranks and descriptions |

Hierarchy depth differs by domain. A state has the chain
`government -> ministry -> agency -> precinct`, a church —
`patriarchate -> diocese -> parish`, knowledge — `academy -> faculty ->
department -> workshop`, while exchange and status have their own levels. The
semantic level sets the meaning of an office; the organization's design scale
remains a secondary LOD measure.

A node has a `kind` (`institution` or `asset`), political affiliation,
tags, interests by domain, statistics (`power`, `wealth`, `legitimacy`,
`cohesion`, `reach`, `capacity`) and relations with other nodes.

## 4. The player and their resources

After appointment the player has:

* `player_node_id` and `player_office_id` — place of service and office;
* `player_authority` — powers depending on the office template, skill and
  relations;
* personal resources `standing`, `influence`, `favor`, `evidence`;
* career history, world journal and action counter;
* personal items selected by the office domain and the profile.

Powers are limited. The player cannot cancel the interests of their automaton,
dispose of other structures without an action, or take an office that their
profile does not match.

### 4.1 Characters

`characters` are divided into three circles: `close` (inner circle), `companion`
(companions) and `acquaintance` (acquaintances). Each person has
`affinity` and `trust` in the range `-1..1`, a related structure `node_id`,
tags and a description. Relations change only through `character_actions` and
are saved in the world snapshot.

`character_actions` are separate actions on a person, not on a node:
a heart-to-heart talk, help, a request for a favour, an exchange of information,
pressure and support for an undertaking. The validator checks the circle of
acquaintance, relation requirements, skills, personal resources, price,
remaining actions and cooldown. Success and failure apply effects to `affinity`,
`trust` and the player's personal resources; the journal gets a separate record.

### 4.2 Forms, catalogs and `entity_ref`

World actions are divided into two layers. Legacy actions without `form` remain
direct effects and work as before. Actions with `form` pass the
`configs/campaigns/forms.json` manifest and the linter: the form must
exist, have a handler and allow the kind of addressee. External
catalogs are connected by the `action_catalogs` field and merged by `id` after
the world's own `actions`; the later source overrides the earlier one, while a
duplicate inside a single file is a load error.

`entity_ref` is a universal reference `{"kind": "...", "id": "..."}`.
Supported kinds: `character`, `organization`, `organ`, `institution`, `asset`,
`item`, `place`, `norm` and `obligation`. `validate()`, `execute()`,
`action_options()` and `preview()` accept `target_ref`;
`action_targets()` lists the allowed addressees of a declared
action. Effects on a character change their
`affinity/trust/fear/respect`, as well as `health/sickness/wound`, not the
node's indicators. Improvisation `Intent → ActionSpec → WorkPlan`
is disabled by default and, when enabled, marks the plan
`source: "improvised"`.

P4 adds six primitive forms: `contact` (a kiss, an embrace),
`ritual` (an offering to a place or community), `law` (a norm), `art`
(a performance), `education` (a lesson) and `personal_care` (comfort). The
catalog `configs/worlds/actions/agora_primitives.json` declares
`kiss`/`embrace`/`offer_sacrifice`/`propose_law`/`perform_song`/
`teach_lesson`/`comfort_person`/`ask_favor`. Consent is expressed by the fields
`requires.affinity_min`/`trust_min`, the price may require an item
(`cost.items`), and success may create a `norm` or `obligation` and grant an
item. A consumed item is recorded in `consumed_items` and is not returned when
the inventory is rebuilt; old saves without these fields are read as before.
`repeal_law` strips a norm of force: `requires.target_status`
allows only `active`, the effect `"id": "$target"` changes the status of the
selected norm to `repealed`, and a repeated repeal is rejected with the reason
"the norm is no longer in force".

### 4.3 Items and skills

`items` describe the personal inventory. Items with `always` are granted
always, the rest are selected by the domain of the current office or minimum
skills. The maximum is set by `max_items`; after a career transition the
inventory is rebuilt.

An item can be an `I/O/H/S/F/E/W` automaton (`campaign/item_automaton.py`):
`inputs`/`outputs`, `handlers`, numeric `state`, `force` and `energy` are set in
JSON. The `use_item` action launches the handler from the item's data:
a lute plays, a seal certifies, a draft charter turns into a norm.
The handler itself spends `E`/`F`, changes `S`, may consume the item
and applies its effects; the `W` journal stores the latest works. The world
snapshot saves the mutable `F/E/S/W`, while an old save without `item_automata`
gets its initial state from the current JSON.

`skill_tree` defines three branches of three skills each. The screen shows the
rank, the progress bar and the next threshold; exact percentages are not
displayed in the interface. Skills grow through service and actions, not through
a separate currency.

## 5. World turn

`actions_per_day` actions are available per day. In an authored world the
"End day" button calls `Core41WorldEngine.end_day()`. In free mode time runs by itself:
`FreeClock` converts physical seconds into days and calls
`Core41WorldEngine.tick()`/`advance_days()`; there is no "End day" button.

`Core41WorldEngine.end_day()`:

1. each node chooses an action by interests, resources, relations,
   polity and hierarchy;
2. a deterministic roll determines success or failure;
3. immediate and outcome effects are applied, statistics and
   relations change;
4. daily changes are accrued;
5. the day is incremented and actions are restored;
6. grace collapse of the organization, role change at low reputation/
   legitimacy and death are checked; with `infinite=True`, passing `days` only
   marks `horizon_passed` and does not grant `win`. In `sandbox` the horizon and
   `storyline` are not checked at all, and the production world of free life
   does not define `days`.

Background (§7 No. 31): when the window is inactive, `WorldScreen.update(dt)`
accumulates real seconds in `CampaignClock` (86400 physical seconds per day, i.e.
at `1x` one real day, catch-up no more than 7 days) and calls
`Core41WorldEngine.advance_days()`. After loading, `App` performs a limited
offline catch-up by `saved_at` and `max_offline_days`. The clock is paused on
death, critical `H`/`sickness` and absence of an office.

The roll depends on the seed, day, node, action and target. The same seed and
the same sequence of decisions yield the same world.

## 6. Action validation

All world actions pass a single validator. It checks, in order:

1. **the actor** — domain, semantic level, office, structure type,
   minimum powers and tags;
2. **the target** — optionality, type, domain, level, polity, prohibition on
   self and the hierarchy branch (`self`, `child`, `descendant`, `parent`,
   `ancestor`);
3. **requirements** — skills, personal resources, resources of one's own
   structure and of the target, minimum relations;
4. **the price** — resources of the structure and the player;
5. **the context** — cooldown, remaining actions and one-shot status.

The screen does not hide unavailable actions. It shows them greyed out and
writes the specific reason: wrong level, wrong sphere, no powers, too little
evidence, no vacancy, target outside the hierarchy branch.

## 7. Career and outcome

Career actions use the same validator and journal:

* `seek_promotion` — promotion in the parent or a higher structure;
* `request_transfer` — transfer to another structure;
* `resign` — voluntary resignation (a role change, not a defeat);
* dismissal triggers at `standing <= 0.05` or structure legitimacy
  `<= 0.08` and moves the hero to another available office in the same
  structure; if there is no role, they remain outside service and choose it via
  `AutomatonSelectScreen`.

A successful transition changes `player_node_id`, `player_office_id`, powers and
adds a record to `career_history`. `resign` and dismissal do not end the
campaign. **There are no finale scenes: outcomes `win`/`lose`/`neutral` are
not implemented as a project invariant.**

## 8. Saving and state snapshot

`Core41WorldEngine.to_dict()` saves the day, profile, office, resources,
career history, personal items, character relations, statistics and relations
of all nodes, cooldowns, journal, last result, `dismissed`,
`dismissal_count`, `collapsed`, `collapse_days` and the current scene
(`scene.id`/`scene.entered_day`). `App` puts the snapshot into
`storyline_snapshot["state"]["world"]` and adds `saved_at` for
offline catch-up; on load `WorldScreen` is restored from it.
Old snapshots without `characters` and `player.items` get starting values
from the config, and without `saved_at` — zero days of offline progress.

Storyline conditions are not used for free mode (no storyline chapters and
no finale scenes).

## 9. Configs and code
|---|---|
| `configs/roles/*.json` | roles; `free_citizen` leads into the world, four leaders — into automaton campaigns; `faction_leader` — only a legacy tag in the test fixtures |
| `configs/storylines/<id>.json` | storyline, world and biography binding |
| `configs/storylines/<id>_char.json` | character creation steps |
| `configs/storylines/<id>_scenes.json` | intros, automaton choice, world scene |
| `configs/worlds/<name>.json` | domains, polities, nodes, offices, actions, characters, items, norms, skills and `scene_catalog` |
| `configs/worlds/actions/*.json` | external action catalogs connected by `action_catalogs` |
| `configs/worlds/scenes/*.json` | local scenes: public, works, entry/exit and time |
| `configs/campaigns/forms.json` | manifest of work forms and allowed addressees |
| `configs/worlds/biography.json` | tables of origin, skills, traits and relations |
| `campaign/core41_world.py` | profile, hierarchy, validator, world turn, characters, items, scenes, career, snapshots on `core41` |
| `campaign/scenes.py` | `SceneSpec`/`LocalPublic`/`SceneCatalog`: scene loading, entry/exit, time |
| `campaign/clock.py` | campaign background clock, offline catch-up and auto-pause reasons |
| `view/screens/character_creation.py` | biography and profile assembly |
| `view/screens/automaton_select.py` | world tree, office selection and re-selection |
| `view/screens/world_screen.py` (facade) + `world_screen_{core,events,draw,detail,personality}.py` | three tabs, cards, actions with reasons, forecast, journal, role change and background catch-up |
| `view/support/world_text.py` | qualitative forecasts, relations, ranks and refusal reasons |
| `view/ui/world_art.py` | portraits, coats of arms, icons and tileset background |
| `view/support/storyline.py` | world loading, storyline selection by `storyline_tags` and `world_*` conditions |
| `view/app.py` (facade) + `app_storyline.py`/`app_saves.py` | routing, saving and loading of the world snapshot |
| `assets/README.md` | file names of portraits, coats of arms, items, skills and tilesets |

The distribution already contains roles, storylines, biography and the
production world.
`configs/worlds/agora_world.json` is the main world, `agora_strategies.json`
— its node strategies, `biography.json` — origin tables. A new world
is added as `configs/worlds/<name>.json`; `list_worlds()` finds all
valid worlds in the folder, and `load_world(path)` loads the selected one. If the
path is not given, `load_world()` takes `agora_world.json`, and if it is absent —
the first valid world from the folder. Biography is not considered a world and
does not appear in the list. The full map of JSON content is
[`CONTENT.md`](CONTENT.md).

## 10. World interface

`WorldScreen` is a view over `Core41WorldEngine`, without a separate
simulation. The top panel shows the day, remaining actions, office and
qualitative personal resources; in free mode the time of day and
speed are shown there as well. The main field consists of four tabs:

| Tab | Sub-tabs | Contents |
|---|---|---|
| Characters | inner circle, companions, acquaintances | portraits, relations, conversations |
| Organizations | allied, hostile, neutral | coats of arms, statistics, shared actions |
| Norms | active | a law or custom, its sphere and actions |
| Personality | characteristics, skill tree, items | profile, ranks, inventory |

Selecting a person, organization, norm or item opens the action field.
The addressee is passed to the engine as `entity_ref` (`character`, `item`,
`norm`, `organization`), so the interface also offers declared actions with a
form, not only legacy actions of a node or a conversation. Unavailable actions
are not hidden: they are shown greyed out with the refusal reason. For the
selected action, the qualitative chance of success, the success and failure text
and verbal effects are shown on the right — without exact percentages. After the
action is performed or the day is ended, the result and a qualitative summary of
the changes are shown there as well. In free mode, at the bottom, instead of
"End day", there are `−`/`+` and the current speed (`1x`…`8x`);
time runs by itself, and the free-mode snapshot stores the clock together with
the world.

The screen background is assembled from the world tileset. `WorldArt` first
looks for a real file via `AssetLoader.load_asset()`, then for a solid background,
and then uses a procedural placeholder. Portraits, coats of arms, item and skill
icons follow the same rules. File names are described in
[`assets/README.md`](../../assets/README.md).

## 11. Checks

```bash
pytest -q tests/test_world.py
pytest -q tests/test_view_world.py
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  python -m pytest -q tests/test_view_world.py
```

`Core41WorldEngine` is checked against `WorldEngine` on nodes,
posts, characters and conversations. The tests check the seven domains,
several polities and different hierarchy depths, profile assembly, office
availability, refusal reasons, powers, resources,
actions of all nodes per turn, determinism, promotion/transfer, dismissal as a
role change, grace collapse, the infinite horizon,
`advance_days`, the background clock and offline catch-up, character
relations, personal actions, items, the skill tree, organization grouping, the
world snapshot, qualitative forecasts, asset-first loading with a placeholder
and the day-based world flow up to `WorldScreen` (in tests — through the
`world_actor` role, in the distribution — through `free_citizen`).
