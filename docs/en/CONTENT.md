# Content without code: JSON files and folders

> **Purpose.** A practical map of content sources: where each
> type of data lives, how to add, change and remove it, what checks it and what
> really requires a code change. Specifications of individual subsystems —
> [`AUTOMATA.md`](AUTOMATA.md), [`NAMING.md`](NAMING.md),
> [`SYSTEMS.md`](SYSTEMS.md), [`WORLD.md`](WORLD.md),
> [`CAMPAIGN_UI.md`](CAMPAIGN_UI.md),
> [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md).

> **The distribution is not empty.** `configs/` already contains working content:
> four lore campaign templates, the production world `agora_world.json`, common
> factions/organs/works, roles, storylines (including the free `agora_campaign`),
> 12 character traits, 16 BDI desires, 15 divisions, the personality catalog,
> archetypes, names, events and UI content.
> The directories `configs/strategy/`, `configs/automata/`, `configs/view/`
> so far contain only `.gitkeep` — they are placeholders for their own data.
> The `campaigns/`
> directory remains the output directory of presets (`save_preset()`), empty in
> the distribution.
> `tests/fixtures/content/` remains an isolated set for tests and is
> not game content.

## 1. Rules

1. **One source — JSON.** Game data is not duplicated in Python code.
2. **Adding a file = adding content** where the loader scans the
   folder: `configs/automata/`, `configs/campaigns/base/automata/`,
   `configs/naming/classes/`,
   `configs/naming/interactions/`, `configs/storylines/`, `configs/roles/`,
   `configs/worlds/`, `configs/campaigns/`, `configs/content/`,
   `configs/characters/`. A new file immediately enters the traversal
   without a code change. Common factions and campaign works are connected not
   by scanning, but by the `factions_path` field from the template.
3. **Deleting a file = deleting content.** References to a removed id must
   be removed from other files; loaders report an error, and lists
   simply stop showing the entry.
4. **Changing a value does not require restarting the code.** It is enough to save
   the JSON and re-open the screen/create a loader object.
5. **Data errors are not silently substituted.** Strict loaders
   (`RoleCatalog`, `EventCatalog`, `EnvironmentCatalog`, `AutomataStore`,
   `load_world`) throw their own exception with the file/field name.
   Soft loaders (`Content`, `list_storylines`) skip a broken file,
   write a warning to the log and continue working.
6. **Code is needed only for new mechanics.** New entries, texts, roles,
   storylines, worlds, automata and classes are data. A new type of behavior,
   an action with a new formula or a new screen is code.

## 2. Folder map

The table shows where to put a new JSON and which loader will read it.
Directories without files (`.gitkeep`) are placeholders: a new file in them
starts working without a code change if the loader scans the folder.

| Path | What it is | Loader | Add | Change | Delete |
|---|---|---|---|---|---|
| `configs/automata/*.json` | editor graphs (schema 1) | `automata.storage.AutomataStore` | new `*.json` or editor button | editor/`store.save(automaton, slug)` | `store.delete(slug)` |
| `configs/campaigns/base/automata/*.json` | executable automata of factions and organs (schema 2) | `campaign.state_machine` | new `*.json` with `id`, `kind`, `states` | transitions/effects/conditions | file |
| `configs/naming/lexicon.json` | morphology dictionary | `NamingCatalog`/`PersonCatalog` | word in `words` | word value | word (check references) |
| `configs/naming/classes/*.json` | automaton classes | `NamingCatalog.load()` | new class file | class fields | file |
| `configs/naming/interactions/*.json` | interaction types | `NamingCatalog.load()` | new file | type fields | file |
| `configs/naming/people.json` | cultures and fantasy themes | `PersonCatalog.load()` | entry in `cultures`/`fantasy_themes` | entry | entry |
| `configs/naming/policies.json` | name rules by faction | `PersonPolicyCatalog.load()` | policy and aliases | weights, epithets, mode | policy (check aliases) |
| `configs/systems/events.json` | event categories and templates | `EventCatalog.load()` | element in `events` (and category) | `templates`/weight/category | element |
| `configs/systems/environment.json` | environment features | `EnvironmentCatalog.load()` | element in `features` | states/actions/drift | element |
| `configs/systems/playwright.json` | playwright weights and templates | `PlaywrightConfig.load()` | template in `templates` | weights/rhythm/template | template |
| `configs/characters/traits.json` | character traits and their influence | `character_traits.load_traits()` | trait in `traits`, archetype in `archetypes` | `base`/`scale`/`center`, `need_*`, `intent_bias`, `coefficients` | trait/archetype (check references) |
| `configs/characters/bdi.json` | 16 desires, observation bands, health damage from neglect, states, belief predicates, intention essences | `bdi.load_bdi()` | desire in `needs`, predicate, essence | numbers, `spillover`, `satisfaction`, `decision`, `conditions`, `bands`, `neglect_health`, `death` | the 16 canonical desires cannot be removed |
| `configs/characters/divisions.json` | 15 role divisions and cultural presets | `campaign.divisions.load_divisions()` | value in `dimensions.<key>.values`, preset in `presets` | `label`/`summary`/`values` | value/preset (check references) |
| `configs/characters/identity.json` | hero personality variants | `campaign.identity.load_identity_catalog()` | origin/vocation/value/flaw/gender in its section | `label`/`summary`/`text`, `needs`, `traits` | variant (check that saves do not reference it) |
| `configs/characters/archetypes.json` | starting archetypes: layer, office, needs, traits, personality sections | `campaign.identity.load_archetypes_catalog()` | archetype in `archetypes` | `social_layer`/`start_offices`/`identity_sections` | archetype (check `traits`, `needs` and `free_start`) |
| `configs/storylines/<id>.json` | main storyline; `storyline_tags` set the selection by role/archetype | `view.support.storyline.load_storyline` | new `<id>.json` | storyline fields, `storyline_tags` | file |
| `configs/storylines/<id>_char.json` | character creation steps | the same, via the `character_creation` field | new file | `steps` | file (and reference) |
| `configs/storylines/<id>_scenes.json` | storyline scenes | the same, via the `scenes` field | new file | `sequence` | file (and reference) |
| `configs/roles/roles.json` | base role catalog | `RoleCatalog.load()` | role in `roles` | role fields | role |
| `configs/roles/<name>.json` | additional role file | `RoleCatalog.load()` | one role object or `{"roles": [...]}` | fields | file |
| `configs/worlds/*.json` | campaign worlds; production — `agora_world.json` (44 nodes, 72 offices, 65 actions after merging catalogs, 8 items with `automaton`, 6 scenes, `norms`, `sandbox`/`realtime`/`time_speeds`; without `days` and chapter) | `campaign.world.load_world(path)` | new world | world fields, `action_catalogs`, `scene_catalog`, `norms` | file |
| `configs/worlds/actions/*.json` | open catalogs of worldly actions; connected via the `action_catalogs` field and merged by `id` after the world's `actions` | `campaign.actions.merge_action_catalogs` via `load_world` | new `*.json` with `actions` | `form`/`target.kinds`/`effects` | file (check `action_catalogs`) |
| `configs/worlds/scenes/*.json` | local scenes: location, public, works, entry/exit, time; connected via the `scene_catalog` field | `campaign.scenes.SceneCatalog.load` via `load_world` | new `*.json` with `scenes` | `location`/`public`/`works`/`requires`/`exit`/`time` | file (check `scene_catalog`) |
| `configs/worlds/handlers/*.json` | day-world work handlers by form: `when.id` rules and `receiver`/`failure` effects; needs are written only to `needs`, assets — only to `assets` | `campaign.handlers.HandlerRegistry` in `WorldEngine` | new `*.json` with `form`/`rules` | `form`/`rules`/`default` | file (check `form`, duplicate `when.id`; `campaign.content_lint` forbids flat need keys) |
| `configs/worlds/*_strategies.json` | long-term node strategies | `campaign.node_strategy.StrategyBook` | new file or `strategies` field | selectors/goal/weights | file |
| `configs/knowledge/commonsense/*.jsonl` | curated common-sense facts: speech acts, modes, causes of emotions, item properties; `schema.json` sets relations, file rules and `style_hints` (mode → response style), `raw/` — raw LLM dumps; the `/смысл` hint, the register runtime hook and the paraphrase corpus take from here | `campaign.commonsense.load_commonsense` | new `*.jsonl` + entry in `schema.json.files` | `s`/`r`/`o`/`weight`/`lang`/`origin` | file (check `python -m campaign.commonsense --check`) |
| environment plan (any path) | multi-phase arena environment plans; no files ship by default, an example is `tests/fixtures/content/configs/environments/agora_seasons.json` | `core41.environment.load_environment_plan()` | new file | `goals`/`ratio`/`horizon` | file |
| `configs/worlds/biography.json` | biography tables | `load_biography()` | tables | values | file (if not needed) |
| `configs/campaigns/*.json` | preset templates | `campaign.preset.load_template()` | new template | factions/scenario | file |
| `configs/campaigns/forms.json` | manifest of 19 work forms: `payload_kinds`, `target_kinds`, `default_handler`, tags | `campaign.actions.FormCatalog.load()` | form in `forms` + handler `base/handlers/<id>.json` | recipients/handler | form (check handler and actions) |
| `configs/campaigns/base/lore_factions.json` | common factions, organs, works, interactions and geometry of lore campaigns | `load_template()` via the `factions_path` field | faction in `factions`, organ in `organs`, work in `actions`, interaction in `organ_interactions`, geometry in `geometry.<side>` | goals, assets, titles, organs, works, interactions, lengths/angles | faction/organ/work/interaction/geometry (check `organ_id`, `links` and geometry nodes) |
| `configs/campaigns/base/automata_defaults.json` | base automaton campaign data | `campaign.defaults.load_defaults()` | section in JSON | model, real-time intervals, speeds, interactions, needs, personal slots and process durations | section (the core reads it without hardcoding) |
| `configs/campaigns/base/chronicle_phrases.json` | chronicle language templates: openings by significance, decision and cause templates | `campaign.chronicle.load_phrases()` | new template in the list | `openings`/`decision_patterns`/`cause_patterns` | template (check `python -m campaign.content_lint`: categories and placeholders) |
| `configs/content/payload_kinds.json` | data-driven registry of `payload` kinds: required/default/numeric fields, signature and description template | `core41.payload.load_payload_kinds()` (by default on import; env `OZVERING_PAYLOAD_KINDS`) | new kind in `kinds` | `required`/`defaults`/`numeric`/`describe_defaults` | kind (check `python -m campaign.content_lint`) |
| `configs/content/*.json` | named UI content; production ships only `payload_kinds.json`, the legacy RTS files are removed | `view.support.content.Content` | new `*.json` available via `get(name)` | file contents | file |
| `configs/cognition/backends.json` | flags and thresholds of the cognitive layer: `ai_backend`, `nlu_backend`, `dialogue_backend`, `inference_backend`, `shadow`, `thresholds` (including `fallback_rate_max`), `timeouts` | `campaign.cognition.load_flags()`; env `OZVERIN_AI_BACKEND`/`OZVERIN_NLU_BACKEND`/`OZVERIN_DIALOGUE_BACKEND`/`OZVERIN_INFERENCE_BACKEND` override only the backend | new key in JSON | backend/threshold/timeout | key (check `tests/test_cognition_backends.py`) |
| `configs/cognition/golden_corpus.json` | golden dialogue corpus: 144 entries `(seed, snapshot, input) → frame` of legacy NLU (143 in the English copy); fixes behavior before migration | `python -m campaign.cognition.corpus_builder --write` | `configs/dialogue/*` (phrases and lexicon) | frame, slots, `intent`, `evidence` | `python -m campaign.cognition.corpus_builder --check` |
| `configs/rive/` | generated `dialogue.rive` and `manifest.json` for RiveScript NLU: exact phrases plus grammatical triggers (closed classes — literals, open — slot `[*]`); **do not edit manually** | `python -m campaign.cognition.rive_compiler --write` | `configs/dialogue/lexicon.json`, `paraphrases.json`, `actions.json`, `grammar.json` | trigger, replacement, manifest | `python -m campaign.cognition.rive_compiler --check` |
| `configs/soar/decision.json` | formula and settings for choosing NPC work: evaluation thresholds, `epsilon-greedy`, `epsilon`, seed, number of cycles | `campaign.cognition.soar_compiler.load_model()` | new key in JSON | formula, threshold, selection mode | `tests/test_cognition_soar.py` |
| `configs/soar/npc_policy.soar` | generated Soar productions: candidate evaluation and decision writing to the output-link; **do not edit manually** | `python -m campaign.cognition.soar_compiler --write` | `configs/soar/decision.json` | production, digest | `python -m campaign.cognition.soar_compiler --check` |
| `configs/soar/intention.json` | settings for choosing a BDI intention: `tie_epsilon`, `epsilon-greedy`, seed, number of cycles | `campaign.cognition.intention_compiler.load_model()` | new key in JSON | formula, selection mode | `tests/test_cognition_intention.py` |
| `configs/soar/intention.soar` | generated Soar productions: intention evaluation, maximum selection and writing to the output-link; **do not edit manually** | `python -m campaign.cognition.intention_compiler --write` | `configs/soar/intention.json` | production, digest | `python -m campaign.cognition.intention_compiler --check` |
| `configs/soar/faction.json` | settings for choosing a faction action/order: `tie_epsilon`, `epsilon-greedy`, seed, number of cycles | `campaign.cognition.faction_compiler.load_model()` | new key in JSON | formula, selection mode | `tests/test_cognition_faction.py` |
| `configs/soar/faction.soar` | generated Soar productions: choosing the first candidate by accumulated weight margin and writing to the output-link; **do not edit manually** | `python -m campaign.cognition.faction_compiler --write` | `configs/soar/faction.json` | production, digest | `python -m campaign.cognition.faction_compiler --check` |
| `configs/soar/rl.json` | settings for RL preferences: training parameters, selection mode, limits of candidates/contexts/episodes, comparison thresholds | `campaign.cognition.rl_compiler.load_model()` | new key in JSON | formula, selection mode, threshold | `tests/test_cognition_rl.py` |
| `configs/soar/rl.soar` | generated Soar productions: RL template `:template`, forced action selection during training, reward and `halt`; **do not edit manually** | `python -m campaign.cognition.rl_compiler --write` | `configs/soar/rl.json` | production, digest | `python -m campaign.cognition.rl_compiler --check` |
| `configs/soar/reaction.json` | settings for reaction to a report/threat: `tie_epsilon`, `epsilon-greedy`, seed, number of cycles | `campaign.cognition.reaction_compiler.load_model()` | new key in JSON | formula, selection mode | `tests/test_cognition_reaction.py` |
| `configs/soar/reaction.soar` | generated Soar productions: strict maximum of the reaction evaluation and writing to the output-link; **do not edit manually** | `python -m campaign.cognition.reaction_compiler --write` | `configs/soar/reaction.json` | production, digest | `python -m campaign.cognition.reaction_compiler --check` |
| `configs/soar/pragmatics.json` | dialogue pragmatics settings: `tie_epsilon` and the number of decision cycles | `campaign.cognition.pragmatics_compiler.load_model()` | new key in JSON | threshold, selection mode | `tests/test_d6_pragmatics.py` |
| `configs/soar/pragmatics.soar` | generated Soar productions: frame interpretation, plan selection and disclosure outcome; **do not edit manually** | `python -m campaign.cognition.pragmatics_compiler --write` | `configs/soar/pragmatics.json`, `configs/dialogue/disclosure.json` | production, digest | `python -m campaign.cognition.pragmatics_compiler --check` |
| `configs/soar/inference.json` | settings for direct inference closure: number of cycles, timeout, node limit | `campaign.cognition.inference_compiler.load_model()` | new key in JSON | cycles, timeout, limit | `tests/test_d6_inference.py` |
| `configs/soar/inference.soar` | generated Soar productions: direct closure of `rules.json` under `^node`, height and export to the output-link; **do not edit manually** | `python -m campaign.cognition.inference_compiler --write` | `configs/dialogue/rules.json`, `configs/dialogue/ontology.json`, `configs/soar/inference.json` | production, digest | `python -m campaign.cognition.inference_compiler --check` |
| `campaigns/*.json` | saved presets | `campaign.storage.list_presets()` | `save_preset()` | re-save | file |
| `configs/view/presentation.json` | asset placeholders/labels; the file is not in the distribution, `AssetLoader` uses `use_placeholders=true` by default | `view.ui.asset_loader` | key | value | key |

`configs/view/` is a placeholder for UI data; current game loaders do not
use it directly.

## 3. Minimal schemas

### Role (`configs/roles/<name>.json`)

Two formats are allowed: a single role object or an object with a `roles` array.

```json
{
  "id": "new_role",
  "label": "New role",
  "short_label": "New",
  "description": "What the player sees.",
  "leadership": "official",
  "faction_kind": "automaton",
  "faction_slot": "office",
  "faction_choice": false,
  "storyline_id": "mini",
  "available": true,
  "sort_order": 20,
  "grants": {"player_role": "new_role"},
  "tags": ["world"]
}
```

`id` — lowercase Latin letters, digits and `_`, the first character is a letter.
`roles.json` may be absent if the folder contains at least one role file.

### World (`configs/worlds/<name>.json`)

At a minimum the non-empty `domains`, `polities`, `nodes`, `offices`
and `actions` are required; `validate_world()` checks the links. Biography is not a world
and does not appear in `list_worlds()`.

```json
{
  "id": "mini_world",
  "title": "Mini-world",
  "domains": [{"id": "court", "levels": [{"id": "low", "rank": 1}]}],
  "polities": [{"id": "city"}],
  "nodes": [{"id": "hall", "domain": "court", "level": "low"}],
  "offices": [{"id": "clerk", "domain": "court", "levels": ["low"]}],
  "actions": [{"id": "inspect", "label": "Inspect"}]
}
```

Additional data-driven world blocks:

```json
{
  "strategies_path": "configs/worlds/mini_strategies.json",
  "labor_market": {
    "rivals": 2,
    "refresh_days": 3,
    "structure_quota": 1,
    "quota": {"order": 3},
    "weights": {"skill": 0.4, "standing": 0.6, "connection": 0.1}
  }
}
```

Node strategy (in the `strategies` file or an external `strategies_path`):

```json
{
  "id": "order_consolidation",
  "label": "Strengthen order",
  "nodes": {"domains": ["order"]},
  "target": {"kinds": ["institution"]},
  "horizon_days": 8,
  "goal": {"stat": "legitimacy", "target": 0.78},
  "actions": {"reform": 0.9, "negotiate": 0.5},
  "bonus": 0.25
}
```

Selectors: `ids`/`id`, `domains`, `levels`, `kinds`, `polities`, `tags`.
Environment plan (the file is passed via `plan_path`; an example is `tests/fixtures/content/configs/environments/agora_seasons.json`):

```json
{
  "goals": [
    {"label": "calm", "ratio": 0.45, "horizon": 240},
    {"label": "trial", "ratio": 0.75, "horizon": 420}
  ]
}
```

### Storyline (`configs/storylines/<id>.json`)

The main storyline file; `*_char.json` and `*_scenes.json` — related character
and scene files. A shortened example of the real `empire_campaign.json`:

```json
{
  "storyline_id": "empire_campaign",
  "title": "Empire: order against chaos",
  "description": "A campaign for the Empire: keep the monopoly on legality...",
  "campaign_template": "configs/campaigns/empire_campaign.json",
  "campaign_seed": 11,
  "identity_editor": true,
  "scenes": "empire_campaign_scenes",
  "win_conditions": [{"type": "automata_outcome", "value": "win"}],
  "lose_conditions": [{"type": "automata_outcome", "value": "lose"}]
}
```

Automata campaigns have no `arc`, `win_scene`, `lose_scene`, `variants`,
`variant_by` and `choices`: the storyline is assembled from `AutomataCampaign.narrative`
in `campaign/chronicle.py`, and the scenes of such a campaign are only `gameplay`.
This is checked by `campaign.content_lint`; the invariant is described in
[`NARRATIVE_INVARIANT.md`](NARRATIVE_INVARIANT.md).

`character_creation` and `scenes` are **ids of neighboring files** in
`configs/storylines/` (`mini_char` → `mini_char.json`), not paths to worlds.
The launch mode is set by the storyline's `mode` field (`free`, `chapter`, `auto`), and
the role's `story_mode` overrides it. One file can contain both
`campaign_template` and `world_path`: the role of a free inhabitant chooses
`free`, a lore role — `chapter`.

The free mode `agora_campaign` uses the scenes `world_briefing` and `world`:
the world summary is assembled by `campaign/world_briefing.py` from the world config,
profile and state, not from an authorial slide. The free world does not set
`days`, chapter and deadline: the story is open, and the summary and epilogue show
the power, day, mode and reputation.
Optional fields of the main file: `world_path`, `strategy_path`,
`biography_path`, `storyline_tags`. Tags are free strings; `list_storylines(tags=...)`
sorts matches by the number of shared tags, and on zero matches
returns the full list so that the storyline choice is not empty.

`list_storylines()` shows only main files and skips
`*_char.json`/`*_scenes.json`. If `character_creation` or `scenes`
are not specified, the corresponding block remains empty. `identity_editor: true`
enables the personality editor before the start; currently the four
lore storylines are marked this way (`empire_campaign`, `republic_campaign`, `cult_campaign`,
`corporation_campaign`).

### Scene (`configs/worlds/scenes/<name>.json`)

A scene does not replace a world node: it says who is here, what is appropriate here
and by what rules one enters here. `location` references a node,
`works` — existing `ActionSpec` of the world, `public` becomes ordinary
characters of `WorldEngine`.

```json
{
  "id": "street",
  "label": "Agora Street",
  "location": "agora_street",
  "tags": ["street", "music", "free"],
  "public": [
    {"id": "street_piper", "name": "Tim the piper", "trust": 0.12}
  ],
  "works": ["perform_song", "embrace", "ask_favor"],
  "requires": {"domains": ["exchange"]},
  "exit": {"after_days": 3},
  "time": {"slots": 3}
}
```

`requires` supports `attached`, `office_ids`, `domains`,
`has_office`, `day_min`/`day_max` and `tags_any`; `exit` — `when_detached` and
`after_days`. `time.slots` — the number of actions in the scene, the remaining time fields
are taken from the world. Scenes are connected to the world by the `scene_catalog` field (a path or
a list of paths); the linter checks the structure, duplicates and empty works,
`validate_world()` — references to nodes and actions.

### UI content (`configs/content/<name>.json`)

Any JSON in the folder is loaded into `Content.files`; the attributes
`order_types`, `notebook`, `documents`, `dialogues`, `decisions` —
are simply `get("orders")`, `get("notebook")`, etc. The production set now
ships only `payload_kinds.json`; the legacy RTS files (`orders`, `documents`,
`dialogues`, time, logistics, LOD) have been removed. The loader remains
generic, so a new UI file can be added without a code change.

```python
from view.support.content import Content

content = Content("configs/content")
kinds = content.get("payload_kinds", {})
custom = content.get("my_new_file", {})
```

### Event (`configs/systems/events.json`)

```json
{
  "id": "court_intrigue",
  "category": "court",
  "title": "Intrigue",
  "templates": ["An intrigue happened at court: {cause}."],
  "severity": 0.5,
  "stakes": 0.6,
  "weight": 1.0,
  "probability": 0.8,
  "tags": ["court"],
  "conditions": [
    {"kind": "need", "key": "status", "op": ">=", "value": 0.6}
  ],
  "visibility": {"scope": "global"},
  "speed": 1.0,
  "duration": 4.0,
  "cooldown": 12.0
}
```

The category must be declared in `categories`. `conditions` set the
admission threshold, `probability` — the personal chance, `speed`/`duration` — timing,
`visibility` — who sees the event. **An event changes nothing:** it has no
`effects`, `apply` or `emit`; it only reflects processes that have already happened.
The draw share —
`weight × category.weight × probability`. Removing an event does not require
a code change if no one references its id. The full guide —
[`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md).

### Character traits (`configs/characters/traits.json`)

One file sets all 12 traits, their bases, spread, archetypes and influence
coefficients. The 16 desires and their connections live in `configs/characters/bdi.json`;
a trait only shifts the coefficients through the `coefficients` block
(`need:<desire>`, `need_growth`, `force_drain`, `energy_drain`,
`belief_weight`, `intention_weight`). What exactly each need
means for an action is the data `model.intent.need_intents` and
`bdi.intention_essences`. The `bands` block sets shares of the personal
`threshold` for the bands `calm/strained/urgent/critical` and the icon names;
`neglect_health` — the daily health damage from unsatisfied needs, and
`death.metric` records that death occurs at `health <= 0`.
The interface shows the bands, while the number `0..1` remains the internal truth.

```json
{
  "traits": {
    "courage": {
      "label": "Courage",
      "summary": "Resists fear and panic.",
      "base": 0.55,
      "need_urgency": {"fear": {"base": 0.75, "scale": 0.60}},
      "need_growth": {"fear": {"base": 1.45, "scale": -0.90}},
      "intent_bias": {
        "assault": {"base": 0.0, "scale": 0.10, "center": 0.5},
        "retreat": {"base": 0.0, "scale": -0.15, "center": 0.5}
      }
    }
  },
  "archetypes": {
    "veteran": {"label": "Veteran", "modifiers": {"courage": 0.18}}
  }
}
```

The effect is computed as `base + scale · (value − center)`. For
`need_urgency`/`need_growth` `center` is usually 0 (a multiplier), for
`intent_bias` — 0.5 (an adjustment to the neutral trait). `model.morale`,
`model.mind`, `model.intent` and `model.detachment` contain thresholds, timers
and unit aggregates.

### Hero personality (`configs/characters/identity.json`)

The file sets the variants from which the personality editor assembles the hero before
the start of an automata campaign. The sections `genders`, `origins`, `vocations`,
`values`, `flaws` — dictionaries `id → variant`. The main trait is chosen from
the 12 traits in `configs/characters/traits.json`, so there is no separate `traits` section
in the personality file.

```json
{
  "schema": 1,
  "label": "Hero personality",
  "default_name": "New ruler",
  "genders": {"male": {"label": "Male"}},
  "origins": {
    "frontier": {
      "label": "Frontier road",
      "summary": "Outposts, guides and the habit of not believing promises.",
      "text": "You grew up where power ends at the outpost.",
      "needs": {"health": 0.04, "fear": 0.03},
      "traits": {"courage": 0.05, "endurance": 0.04}
    }
  },
  "vocations": {}, "values": {}, "flaws": {}
}
```

`label` is required, `summary`/`text` are optional (then the description
coincides with the name). `needs` and `traits` are shifts to the character's values,
not absolute values. The personality is applied to the already assembled preset:
name, biography, needs, traits, leader signature and title form
change, but the seed, faction composition and balance do not. Gender selects the form
`role_title_female`/`leader_title_female`; for example, for the Empire this is
"empress", not "emperor".

### Factions, organs and works (`configs/campaigns/base/lore_factions.json`)

Common data of the four lore campaigns. The template connects the file via the
`factions_path` field. A faction has `goals`, `assets`, `actions`, `organs` and
`organ_interactions`; each work references an organ via `organ_id`, and
the preset turns each organ into a separate automaton
`automaton_organ_<side>_<organ>` and derives the organ's `action_ids` from the works itself.

```json
{
  "organs": [
    {
      "id": "justice",
      "name": "Department of Justice",
      "kind": "maintenance",
      "description": "Courts, edicts and the right to speak on behalf of the law."
    }
  ],
  "actions": [
    {
      "id": "imperial_edict",
      "label": "Publish an imperial edict",
      "description": "The edict declares rebellion illegal; doubting it itself becomes a crime.",
      "organ_id": "justice",
      "cooldown": 2,
      "form": "information"
    }
  ],
  "organ_interactions": [
    {
      "id": "reinforce",
      "label": "Reinforce the organ",
      "description": "Transfer people and resources: the organ's integrity grows.",
      "cost": {"supply": 0.04},
      "integrity": 0.12,
      "faction": {"cohesion": 0.015},
      "cooldown": 2
    }
  ]
}
```

The work `description` is optional, but the preset always fills it:
it takes the explicit text, then `effects.text`/`failure.text`, then assembles
a signature. Therefore the screen can show a description even for old works.

Organ links are set by the `links` field — it is a network:
`"links": ["wehrmacht", "guard"]`. The link is bidirectional, cycles and clusters
are allowed; `campaign/fractal.py` checks for unknown ids and a node linking to
itself. The `parent_id` field sets a separate nesting tree:
`"parent_id": "intelligence"`. A parent cycle is an error; on a tick the child is pulled toward
the parent, and the parent hears the children.

An organ can have its own scales:
`"scales": {"stealth": 0.62}`, `"scale_targets": {"stealth": 0.7}`.
Effects write `"organs": {"agents": {"scales": {"stealth": -0.1}}}`,
conditions read `{"kind": "organ", "key": "agents", "scale": "stealth"}`,
the snapshot saves the values.

The organ `kind` (`command`, `coercion`, `intelligence`, `information`,
`maintenance`, `legitimacy`, `care`, `meaning`, `exchange`) sets its
contribution to the faction's derived assets and its weight in the network model. Organ
integrity (`integrity`) is initialized by the runtime, not JSON:
`campaign/fractal.py` pulls it toward a reduced copy of the faction state,
returns part of the change back with a contextual impulse and scales
the strength of works. The player influences organs through `organ_interactions`: `reinforce`,
`reform`, `purge`, `resupply` (the set can be changed with data). An interaction
costs assets, has a cooldown, changes the organ's integrity and, through
`organ_spread`, its faction; it is executed via
`AutomataCampaign.perform_organ_interaction(...)` (and in deterministic
runs — via `advance(organ_action=...)`) or the "Network" screen.

Faction assets (`legitimacy`, `cohesion`, `supply`, `fear`, `morale`,
`influence`, `energy`) are no longer stored separately: they are derived
projections of the characters' BDI, the integrity of the organ network and the short-lived
interaction context. Formulas and drivers are in
`configs/campaigns/base/automata_defaults.json` → `faction_state`; changing
weights or adding a metric does not require editing Python.

A detailed model of works, derived assets, the organ network,
interactions and outcome is in
[`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md).

### Geometry (`geometry` in `lore_factions.json`)

The top-level `geometry` key sets, per side, the semantic
geometry of organs: edge lengths, cyclic order of neighbors and rotation
angles. These are not coordinates: `layout.x/y` remains a projection for the
editor and is not read by game calculations.

```json
"geometry": {
  "red": {
    "schema": 1,
    "model": "metric_graph",
    "dimension": 2,
    "composition": "shortest_path",
    "edges": [
      {"from": "imperial_staff", "to": "wehrmacht", "length": 1.7}
    ],
    "orientation": {
      "imperial_staff": [{"to": "wehrmacht", "turn": 6.283185307}]
    }
  }
}
```

Each orientation node must be an organ of the faction, and `turn` must cover
all of its `links`. The sum of turns around a flat node equals `2π`.
Long distances add up along the shortest path, local angles are read from the
order of neighbors. Without the `geometry` block a compatible
mode works: topology from `links`, unit lengths, equal angles. The check —
`python -m campaign.content_lint`. The full schema and limitations of the stage —
[`AUTOMATA_GEOMETRY.md`](AUTOMATA_GEOMETRY.md).

### Automaton (`configs/automata/<slug>.json`)

One file — one automaton. The full editor schema —
[`AUTOMATA.md`](AUTOMATA.md). `AutomataStore` builds the slug from the name itself,
so a new file can be created by copying and editing.

Executable campaign automata live separately, in
`configs/campaigns/base/automata/<id>.json`: schema 2 with the fields `id`, `kind`,
`initial`, `states`, `handlers`. They are read by
`campaign.state_machine.StateMachineCatalog`, and `preset.py` builds the
codex graph from them. Separating the folders prevents the editor from showing executable
states as empty graphs; the loader still skips files without
`schema: 2` if they happen to be nearby. Defaults:
`faction_default.json`, `organ_default.json` and `subfaction_default.json`.
Specialized files are chosen by a reference from the data: `faction.automaton`,
the `automaton` field of a subfaction, `organ.automaton_id`, then `organ.<kind>`.
The check — `python -m campaign.content_lint`.

Executable blocks and whole files are described by JSON Schema in
`configs/schemas/`: `automaton`, `effects`, `conditions`, `requires`,
`organ`, `subfaction`, `order`, `bdi`, `work`, `lore_factions`,
`automata_defaults`, `campaign_template`, `event`/`event_item`.
They are checked by `campaign/content_schema.py`; `content_lint` calls it
together with the semantic reference checks. The linter traverses
`configs/campaigns`, `configs/systems/events.json` and
`configs/systems/playwright.json`, so a typo in a campaign template,
event or playwright `event_id` is visible before launch.
`jsonschema` is an optional dev dependency: without it the linter works
as before. Stability of behavior after schema and content edits is fixed by
`tests/test_campaign_golden.py`.

Campaign actions run as processes. The block
`automata_defaults.json::action_process` sets `character_slots` (how many
tasks one executor leads at once; a post can override this),
`duration_scale` (game seconds per unit of
`template.duration`), `default_duration`, `min_duration`, re-checking
on completion and refunding the price on failure. A work can set
`duration` directly; the campaign scenario — override the
`scenario.action_process` block. If `template` has `procedures` and
`routes`, the duration at the start is the sum of the base `duration`,
the hours of the chosen procedures and the coefficients of
`action_process.route_model` (executor competence, supply shortage, urgency). `routes.shortcut`
skips the specified procedures and applies `consequences` on completion;
without these fields the number is computed exactly as before. The effect is applied not
on click, but when `advance_time` brings the process to zero. The instant `perform` remains
for the CLI and old calls. The AI uses the same slots: `_advance_ai`
occupies them via `start_action`, and `auto_action` chooses work by
`automata_defaults.json::ai_model`. The block sets the weights of needs,
intentions, doctrines, beliefs and damaged organs; a faction in
`lore_factions.json` can additionally describe `doctrine.forms` and
`doctrine.essences`. Neither the intent nor the work form is hardcoded in Python:
`ai_action_weights()` shows the resulting weights for diagnostics.

Personal care `feed`/`rest`/`treat` is marked `self_only`: it is available
only to the hero and does not appear in the list of actions on another person.
Others' needs are covered by the routine `run_routine_day()` in
`automata_orders.py`; its quality depends on `supply` and the faction's readiness.
The player manages resources, not satisfies every need
individually.

The `ai_model.npc_policy` block enables work selection by the
`NeedPolicy` policy; by default `enabled = true`. This is a fallback solution
(`LEGACY_ROLE = "decision-fallback"`): the main path is Soar, and legacy
remains for `legacy`, platforms without `soar-sml` and as a comparison reference.
The `backend` field sets the backend of all sides (`legacy`, `shadow`, `soar`),
`backends` — the map `faction → backend`; if there is no `backend` key, the global
`ai_backend` from `configs/cognition/backends.json` applies (by default
`soar`). `timeout_ms` — the decision budget (0 — take the common
`timeouts.decision_ms`). In `shadow` mode Soar computes the decision
in parallel, the game gets the legacy choice, and
`npc_decision_report()` shows agreement, errors and latency by
side. If the `soar-sml` package is unavailable (the wheel is not built for all
platforms), `shadow`/`soar` degrade to `legacy`: Soar repeats the
`NeedPolicy` formula and tie-break one-to-one, so the choice is the same, and
`report()["unavailable"]` and `ok: false` show that the declared
backend did not work. Rollback — `enabled = false` or
`OZVERIN_AI_BACKEND=legacy`.

The `ai_model.npc_policy.agent_pool` block sets the pool of long-lived agents
of named NPCs: `max_agents` (32 by default), `max_beliefs` (64) and
`max_intentions` (8). The leader's agent is created lazily on the first
decision, stores BDI memory (needs, beliefs, intentions, traits,
states, morale/force/energy) and is unloaded by LRU on overflow;
the snapshot remains in `SoarSnapshotStore`. SML does not allow changing
the input-link after synchronization, so the input is replaced via
`init-soar` with a repeated issuance of selection settings; productions are
preserved. `soar_agent_report()` shows the number of agents, starts,
unloads, decisions and errors; the `soar_snapshots.v1` snapshot is written to
the top-level `soar` key of the save.

Mass (non-named) characters do not create a separate agent: the intention
choice is stateless, so `SoarIntentionPool` holds one shared
selector per process (`max_agents = 1`) and unloads it by LRU if
another configuration appears. `SoarIntention` counts requests,
errors and sliding `p50/p95/max` over the last 256 measurements;
`intention_report()` adds the `pool` blocks (agents, requests, errors,
`shared`) and `latency`. `mass_npc_report()` measures the cycle
`_tick_character_autonomy` — ticks, the number of characters that reached
the choice, and the tick cost; `character_agency.tick_budget_ms` (0 — no
budget) sets the threshold, exceeding which gives `mass_npc.exceeded` and
`ok: false` in `npc_outcome_report()`, but does not change decisions.

The `ai_model.npc_policy.rl` block enables the RL+Soar hybrid (by default
`enabled = true`). `configs/soar/rl.json` is compiled into
`configs/soar/rl.soar`: the RL template `:template` receives a
numeric-indifferent preference, during training the chosen action is
raised above the rest, the reward is placed in `^reward-link`, and
`halt` triggers a value update. The campaign writes the episode
"context (side, leader archetype, satisfaction band),
candidates, chosen action, reward"; the reward is the increase in
the leader's need satisfaction per turn, so the episode closes on
the next choice of the same side. `RlPreference` from the same episodes
maintains an online table of average rewards and gives Soar relative
action preferences: they go into the candidate's `^rl` node and
are added to the score with the weight `formula.rl_weight` from
`configs/soar/decision.json`. A preference appears only when, for the
context, there are at least two actions with `preference_min_visits`
observations; the shift strength is limited by `preference_blend`. Otherwise
the dictionary is empty and Soar chooses exactly as before. The choice remains with
Soar: `rl_compare()` trains the checkpoint table on the first 70%
of the chronology and compares it on the rest, but this table is diagnostics,
not a game policy. `rl_episode_report()` shows `enabled`,
the number of episodes, contexts, unclosed moves and the `preference` block
(contexts, actions, observations, threshold, shift strength).
`save_snapshot()` saves the learned table under the key `rl_preference` and
the unclosed move under the key `rl_pending`, so that after loading the reward
is tied to the same choice; episodes and comparison are reset.
The comparison threshold is set by `min_episodes`, `coverage_threshold`,
`reward_tolerance`; failure gives `ok: false`, but does not disable
the hybrid. Preferences are passed to the Soar candidate; the `legacy` backend
ignores them and remains the parity reference, while `shadow` uses Soar
only for comparison and chooses legacy.

The `ai_model.faction_policy` and `ai_model.reaction_policy` blocks enable
Soar for faction actions/orders and reactions to reports/threats. The fields are the
same: `enabled`, `backend`, `backends`, `timeout_ms`, `tick_timeout_ms`;
the tick budget is shared with the NPC policy. `faction_decision_report()` and
`reaction_decision_report()` show agreement by kind and side,
and without `soar-sml` the `shadow`/`soar` modes degrade to legacy with
`unavailable: true`.

`npc_outcome_report()` adds long metrics: `needs` — average
pressure and satisfaction (`1 − pressure`) over the 16 needs
of each side, `jobs` — `distinct`, entropy, `evenness` and
`top_share` of chosen works, `intentions` — Soar agreement with legacy in
choosing a BDI intention together with the `pool`/`latency` of the shared selector,
`factions` — agreement on faction actions and orders, `reactions` —
agreement on reactions to reports and threats (by side and total),
`agents` — the state of the named NPC pool, `mass_npc` — the tick cost of
mass NPC autonomy and the LOD budget, `rl` — collected episodes
of RL preferences and the last comparison with the recorded choice. The metrics
live in memory and do not get into the save.

Full runs are checked by tests: 20 campaign turns and 10 world days with
`ai_backend=soar` match legacy by snapshot, 15 turns fit within
the budgets and memory, and save/load with `soar_snapshots.v1` continues
to match a continuous run (`tests/test_soar_full_runs.py`).

The budget is limited on two levels. `timeout_ms` (by default
`timeouts.decision_ms = 200`) — the ceiling of one decision;
`tick_timeout_ms` (by default `timeouts.tick_ms = 250`) — the sum of
Soar decisions per turn. Each decision receives
`min(timeout_ms, tick_remainder)`, and on a new turn the counter is
reset. Exhausting the tick budget is not a Soar error but a resource
limit: the remainder of the turn is decided by legacy, and the fact goes into
`report()["budget"]`/`errors`, so the run is honestly marked
`ok: false` (the same in `shadow` and in `soar`). Real Soar errors
(core, productions, unknown operator, exceeding `timeout_ms`)
are not masked in `soar` and interrupt the decision.
`npc_tick_budget()` shows `limit_ms`/`spent_ms`/`left_ms`
of the current turn. While the budget is not exhausted, Soar's choice is deterministic;
exhaustion depends on machine load, so such a run
is marked `ok: false` and is not suitable for parity comparisons
of backends.

Live dialogue NLU is controlled by `nlu_backend` from the same JSON
(`legacy`, `shadow`, `rive`; `rive` in the distribution). `NluBackend`
(`campaign/cognition/nlu_backend.py`) in `legacy` keeps the previous
`ChartParser`/fragments/fallback, in `shadow` builds the legacy answer and
compares it with RiveScript, in `rive` takes the trigger and slots from
RiveScript. Exact triggers carry a ready frame from the manifest,
grammatical ones — a rule template and slot roles that are filled by
`<star>`; `ChartParser` remains for nested `S`-slots and full
rollback as an explicit deep fallback (`LEGACY_ROLE = "deep-fallback"`), and
not a second NLU. Therefore the answers and `Turn.source` do not change. The report —
`session.nlu.report.to_dict()`
(`total`, `matched`, `fallback`, `semantic_fallback`, `fallback_rate`,
`mismatches`, `errors`, `recoveries`). Without the `rivescript` package `shadow`
lowers to `legacy` with `unavailable: true`, `ok: false`, and `rive`
refuses with an explicit `BackendError`; an engine error mid-turn does not abort the turn —
the backend reloads the engine once and repeats the parse, then returns the
legacy answer. Rollback — `OZVERIN_NLU_BACKEND=legacy`.

**Russian and English are supported** (decision 2026-12-05): the language is
chosen at startup and configs are read from `configs/` or `configs/en/`.
The English lexicon, grammar, paraphrases, actions, fallback, state and corpus
live in `configs/en/dialogue/` and `configs/en/cognition/`; they compile into
`configs/en/rive/` and `configs/en/soar/`. There is no code branch: both
languages go through the same chart parser, Rive and planner. The cognition
snapshot is **fully JSON**
(dialogue state and Soar working memory); the native Soar binary snapshot
is not used. The conversation state is stored in the save under
`dialogue.states` (`DialogueStateStore`: QUD, referents,
obligations, location, last meaning) and is written after each
turn; Soar working memory — under the `soar` key in the format
`soar_snapshots.v1` (one `soar_snapshot.v1` per named
agent: `agent_id`, `ai_model`, `tick`, `counters`, WM nodes).
Loading goes into a clean agent; an incompatible version is an explicit
error, not a silent reset.

Dialogue pragmatics is controlled by `dialogue_backend` from
`configs/cognition/backends.json` (`legacy`, `shadow`, `soar`; `shadow` in the
distribution). In `shadow` the answer is built by legacy, while Soar chooses the
plan and disclosure outcome alongside and writes discrepancies to
`DialoguePragmatics.report()` (`plan_mismatches`,
`disclosure_mismatches`, `decisions`, `errors`, `elapsed_ms`);
the optional `shadow_sink` receives `plan`/`disclosure` records for the
corpus. In `soar` Soar's choice is used, errors are not masked; without
`soar-sml` both modes degrade to `legacy` with `unavailable: true`,
`ok: false`. The answer carries `pragmatics_backend` and `pragmatics_trace`;
rollback — `OZVERIN_DIALOGUE_BACKEND=legacy`.

Logical inference is controlled by `inference_backend` from the same JSON
(`legacy`, `shadow`, `soar`; `soar` in the distribution). Soar builds the direct
closure of `rules.json` in `inference.soar`; Python selects decisions
from it in legacy order, checks the shared variables of the rules and cuts off
cycles, so `Solution`/`ProofStep` match `InferenceEngine`. The engine remains an
explicit deep fallback (`LEGACY_ROLE = "deep-fallback"`) for `legacy`,
platforms without `soar-sml` and the parity reference.
In `shadow` the answers and proofs remain legacy, discrepancies
are written to `InferenceBackend.report()` (`queries`, `agreements`,
`disagreements`, `errors`, `elapsed_ms`); in `soar` errors are not
masked; without `soar-sml` — degradation to `legacy` with
`unavailable: true`, `ok: false`. Rollback —
`OZVERIN_INFERENCE_BACKEND=legacy`. `CounterfactualEngine` still
remains on legacy.

Relations are a directed campaign matrix: `relation_model` in
`automata_defaults.json` sets the axes, the limit and the form weights, while
`effects.relations`, `requires.relations` and conditions `kind: relation`
write and read it without editing Python. Character interactions and orders
extend the matrix with a "character ↔ faction" link.

Orders "faction → character" are described by the block
`automata_defaults.json::order_model` (or the campaign's `scenario.order_model`).
`interval`, `max_per_tick`, `cooldown` control the frequency,
`orders[]` — the orders themselves: `when`, `requires`, `recipient`
(`priority`, `leader`, `all`, `lowest_morale`, `highest_morale`),
`effects`, `relations` and `cost`. Effects address a character via
`character_id`, which the core substitutes; `recipient: all` applies
needs to all without duplicating assets. The AI issues orders on the
organizational tick only for non-player factions; the player can call
`issue_order(side, order_id, character_id=None)` by the same path. The schema —
`configs/schemas/order.schema.json`.

Production set: four faction automata, three subfaction automata
and nine organ archetypes. Adding a new file to a folder does not
change behavior until it is referenced; `*.default` remains a
compatible fallback.

## 4. Checking after editing

```bash
# all JSON in configs and test fixtures is readable
python3 -m pytest -q tests/test_content_pipeline.py

# contracts of BDI, divisions and runtime events
python3 -m pytest -q tests/test_bdi.py tests/test_divisions.py \
  tests/test_events_runtime.py

# roles are visible to the catalog (after adding configs/roles/*.json)
python3 -m campaign --list-roles

# campaign templates are visible and resolve by name
python3 -m campaign --list-templates
python3 -m campaign --generate --template <template_id> \
  --role <role_id> --out /tmp/preset.json

# presets in campaigns/
python3 -m campaign --list-presets
```

The checks in Python are performed for the data you added:

```python
from campaign.world import list_worlds, load_world
from campaign.roles import RoleCatalog
from character_traits import load_traits
from view.support.storyline import list_storylines, load_storyline

traits = load_traits()
assert len(traits.traits) == 12

worlds = list_worlds()
if worlds:
    assert load_world(worlds[0]["path"])["id"] == worlds[0]["world_id"]
roles = RoleCatalog.load()
assert roles.all_roles()
storylines = list_storylines()
if storylines:
    assert load_storyline(storylines[0]["storyline_id"]) is not None
```

`campaign/world.py` is a library module. Launch the game via
`venv/bin/python main.py --view`, not `python3 campaign/world.py`: when
launched as a file, Python does not see the `core41` package. From code use
`from campaign.world import WorldEngine, load_world`.

The `-m` flag takes a module name with a dot, not a path. Therefore
`python3 -m campaign/world` is an error (`No module named campaign/world`), and
`python3 -m campaign.world` is the correct form, but it only prints
a hint: this is a library, not a game. The same for `core41/arena.py`:
`python3 -m core41/arena` is wrong, `python3 -m core41.arena` prints
a hint: this is the duel library, there is no separate arena client anymore.
A brief reference and core demo: `python3 -m core41` and
`python3 -m core41 --demo`.

If some content is missing, the loaders behave predictably:
`list_worlds()`/`list_storylines()` return an empty list, and
`RoleCatalog` raises `RoleError`. The UI survives this: the menu opens,
the roles screen shows an empty state, and the quick campaign asks
to add a world.

### First launch with incomplete content

* `load_world()` without a path looks for `configs/worlds/agora_world.json`; if it
  is absent, the first valid `*.json` from `configs/worlds/` is taken. Therefore a new
  world can be named anything — there is no need to rename the file to match the code.
* The distribution has the production world `configs/worlds/agora_world.json`, so
  "Quick campaign" from the main menu starts without additional
  actions. The main path is "New game": four lore roles with automata
  campaigns or a free inhabitant with the `agora_campaign` storyline.
* If there are no roles, `App` catches `RoleError`, `RoleSelectScreen` shows
  an empty state, and `python3 -m campaign --list-roles` prints
  a message instead of a traceback.
* If there is no world, the quick campaign shows a hint to add a JSON to
  `configs/worlds/` and does not crash the application.
* `tests/fixtures/content/` is connected only by the test fixture
  `tests/conftest.py`; it is an isolated set for checking mechanics.

## 5. What to check when deleting

- A storyline, UI or save references the role id — remove/update the reference.
- The world still has nodes/offices/actions with references to each other —
  `validate_world()` will point to the exact id.
- An event still has a category without events — this is acceptable; an event without
  a category is an error.
- A storyline still has `*_char.json`/`*_scenes.json` without the main file —
  they are not shown in the list and are not loaded, but take up space.
- A name class still has `need_themes` on a removed theme — the loader will
  report an error.

## 6. Boundaries

- Extension priorities and open tasks are in [`TODO.md`](TODO.md).
- New **entries** of the listed types are added without code.
- New **fields** of old types can be saved in JSON, but the UI/formulas will see
  them only after they are read in code.
- New **types** of content (for example, a new action mechanic) require
  a loader/handler.
- There is no network loading, hot-reload or editor for all types; reloading the
  screen/object is sufficient.
