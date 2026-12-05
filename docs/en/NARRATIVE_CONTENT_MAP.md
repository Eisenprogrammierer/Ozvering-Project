# Narrative content map: events, reports, feed

> **Date:** 2026-12-01. A document for manual content editing. It answers three
> questions: which file is responsible for what, where a template gets its
> substitutions from, and what to check before committing. The canon and layer
> boundaries are in [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) and
> [`NARRATIVE_INVARIANT.md`](NARRATIVE_INVARIANT.md).

## 1. The path of text to the player

```
configs/systems/events.json
        │ EventCatalog.load()
        ▼
systems/events.py::EventEngine
        │ pick()/trigger() — условия, шанс, скорость, кулдаун
        ▼
systems/events.py::EventTextGenerator
        │ render() — подстановка {слотов}
        ▼
campaign/automata_reports.py::_advance_story_events
        │ _story_context() → context + render_context
        ▼
story_events[]  (без выбора, ничего не меняет)
        │
        ├── view/screens/automata_screen*.py — лента кампании
        └── campaign/chronicle.py — эпизоды и итоговая хроника
```

Reports go through a separate stream:

```
configs/campaigns/base/automata_defaults.json::dispatch
        │ ReportDispatcher (campaign/dispatch*.py)
        ▼
reports[] / intercepts[] / news[]
        │ выбор игрока → resolve() → BDI источника
        ├── view/screens/campaign_reports.py — окно решений
        └── campaign/chronicle.py — журнал и хроника
```

## 2. Files edited manually

### 2.1. Events

| File | What it contains | Who reads it | What to change |
|---|---|---|---|
| `configs/systems/events.json` | 97 events: categories, `templates`, `conditions`, `probability`, `speed`, `duration`, `cooldown`, `weight`, `tags`, `severity`, `stakes` | `EventCatalog.load()`, `EventEngine` | Texts, conditions, timing. **The main file to edit.** |
| `configs/schemas/event.schema.json` | Catalog schema | `campaign/content_lint.py` | Only when adding a new field. |
| `configs/schemas/event_item.schema.json` | Single-event schema | `campaign/content_lint.py` | Only when adding a new field. |
| `systems/events.py` | Runtime: conditions, selection, slot rendering | `EventEngine`, `EventTextGenerator` | Code, not content. Change only for a new condition/slot type. |
| `campaign/automata_reports.py` | `_story_context()`, `_advance_story_events()` | `AutomataCampaign` | Source of real slots. Add a new context field here. |
| `campaign/automata_core.py` | Campaign tick: `_advance_story_events()`, `dispatch.tick()` | `AutomataCampaign` | Code, not content. |
| `campaign/automata_snapshot.py` | Saving `story_events` and `SNAPSHOT_TAIL` | Snapshot | Feed tail after loading. |
| `campaign/audit.py` | Journal `report_issued`, `report_choice`, `news_issued` and others | Debugging and audit | Journal events only. |

### 2.2. Event emission settings

| File | What it contains | What to change |
|---|---|---|
| `configs/campaigns/base/automata_defaults.json` → `story` | `interval_seconds`, `side`, `render_context` | Emission step and the list of fields that get into the text. |
| `configs/schemas/automata_defaults.schema.json` → `$defs/story` | Schema of the `story` block | When adding a key to `story`. |

`story.render_context` is a **whitelist**. If a field is not in the list, the
template will not receive it from the simulation and `EventTextGenerator` will
substitute a random value. Currently the list contains:

`actor`, `target`, `rival`, `fallen`, `organization`,
`rival_organization`.

Conditions, however, see the whole `_story_context()`: assets, organs, flags,
roster, intentions, relations, gender, pair life. `render_context` is only for
text.

### 2.3. Reports, rumors, news, intercepts

| File | What it contains | Who reads it |
|---|---|---|
| `configs/campaigns/base/automata_defaults.json` → `dispatch` | Assets, sources, bands, tone, templates, choices, effects, memory, promises, briefing, AI, threats, news, intercepts, rumors, contradictions | `campaign/dispatch_core.py` |
| `configs/campaigns/base/lore_factions.json` | Posts (`posts`), organs, leaders | `dispatch.source_by_asset`, news |
| `campaign/dispatch_core.py` | Settings parsing, tick, bands | `ReportDispatcher` |
| `campaign/dispatch_reports.py` | Report emission, tone, confidence, distortion, contradiction | `ReportDispatcher` |
| `campaign/dispatch_resolve.py` | Reaction to choice, memory, promises, rumors, consequences | `ReportDispatcher` |
| `campaign/dispatch_intercepts.py` | Intercepts, countermeasures, retaliation | `ReportDispatcher` |
| `campaign/dispatch_news.py` | City news: summary, prices, streets | `ReportDispatcher` |
| `campaign/dispatch_briefing.py` | Staff briefing and trends | `ReportDispatcher` |
| `campaign/dispatch_effects.py` | Effects for the source's and leader's BDI | `ReportDispatcher` |
| `campaign/dispatch_queue.py` | Journal, trimming, snapshot | `ReportDispatcher` |
| `campaign/dispatch_support.py` | Default values, `_render`, `_number` | All mixins |

Report substitutions are assembled in `dispatch_reports.py` and
`dispatch_core.py`. Allowed slots:

`asset`, `asset_label`, `band`, `count`, `counter_band`,
`counter_source`, `distance`, `faction`, `index`, `label`,
`last_asset_label`, `motive`, `parts`, `player`, `source`, `steps`,
`strong_band`, `strong_label`, `target`, `threshold_band`,
`truth_band`, `weak_band`, `weak_label`.

If another slot appears in a template, this is a content error: the audit will
show it.

### 2.4. Chronicle and feed

| File | What it contains | What to change |
|---|---|---|
| `configs/campaigns/base/chronicle_phrases.json` | Language templates for episodes, headings, twists | Chronicle texts. |
| `campaign/chronicle.py` | Grouping the journal into episodes, heading, chronicle, finale | Code, not content. |
| `view/screens/campaign_reports.py` | Report and intercept window: buttons, labels | UI texts. |
| `view/screens/automata_screen.py` | Event feed, summary, scrolling | UI logic and labels. |
| `view/screens/automata_screen_draw.py` | Drawing the right panel and feed | Drawing only. |

## 3. Event slot contract

### 3.1. Real slots

Come from `_story_context()` through `story.render_context`:

| Slot | Source |
|---|---|
| `actor` | Living faction leader. |
| `target` | Living second character of the same faction, preferably of the opposite gender. |
| `rival` | Living rival leader. |
| `fallen` | Deceased character of the same faction, if any. |
| `organization` | Faction name. |
| `rival_organization` | Rival faction name. |

### 3.2. Random slots

`EventTextGenerator.default_context()` fills these slots itself if the runtime
did not pass a value:

`child`, `place`, `object`, `cause`, `amount`, `consequence`.

For the campaign this is a break from the simulation: a place, a thing or a
child do not exist in the data. Content must either not use such a slot or get
it from a new `_story_context()` field.

### 3.3. How to add a real slot

1. Add a field to the `_story_context()` dictionary in
   `campaign/automata_reports.py`.
2. Add the field name to `story.render_context` in
   `configs/campaigns/base/automata_defaults.json`.
3. Verify that the field is a string (dictionaries are not substituted into
   text).
4. Run `python -m campaign.narrative_audit`.
5. Add a check to `tests/test_story_context.py`.

## 4. Content state as of 2026-12-01

Command:

```bash
venv/bin/python -m campaign.narrative_audit
```

Summary:

| Indicator | Value |
|---|---|
| Events in the catalog | 97 |
| Without `conditions` | 80 |
| Without conditions, cooldown and chance (repeat at every step) | 80 |
| Templates with a random `{place}` | 44 events |
| Random `{object}` | 4 events |
| Random `{child}` | 2 events |
| Random `{cause}` / `{amount}` | 1 event each |
| `effects` set | 0 (by contract events change nothing) |
| Old `cooldown` field (seconds) | 9 events |

### 4.1. Events with `{place}`

The campaign world does not store geography, so `{place}` is currently a random
string from `systems/events.py::_PLACES`, unrelated to the faction.

`peace_treaty`, `rebellion`, `migration`, `famine`, `plague`,
`war_declared`, `siege`, `raid`, `truce`, `heroism`, `aftermath`,
`trade_route`, `shortage`, `market_crash`, `caravan`, `flood`, `fire`,
`earthquake`, `epidemic`, `landslide`, `shipwreck`, `wildfire_event`,
`smuggling`, `lost_relic`, `new_land`, `prophecy`, `disappearance`,
`curse`, `portal`, `elopement`, `old_flame`, `theater`, `legend`,
`ultimatum`, `diplomacy`, `hunger_riot`, `field_rumor`, `wound_fever`,
`mandate_crisis`, `empty_stores`, `broken_army`, `myth_crack`,
`street_panic`, `exposed_network`.

**Decision for each line:** either remove the place from the text and say "in
the faction's lands", or introduce real places in the campaign data and pass
them into `_story_context()`. While there is no geography, the second path
requires a new data model, not a one-line edit.

### 4.2. Events without conditions

`homecoming`, `vocation`, `study`, `friendship`, `betrayal`, `secret`,
`sacrifice`, `temptation`, `exile_choice`, `peace_treaty`, `rebellion`,
`law_code`, `trial`, `festival`, `migration`, `famine`, `plague`,
`war_declared`, `siege`, `raid`, `truce`, `desertion`, `heroism`,
`capture`, `aftermath`, `trade_route`, `harvest`, `shortage`, `debt`,
`inheritance`, `market_crash`, `caravan`, `mine`, `flood`, `fire`,
`earthquake`, `epidemic`, `landslide`, `shipwreck`, `wildfire_event`,
`theft`, `murder`, `fraud`, `punishment`, `exile`, `conspiracy`,
`corruption`, `smuggling`, `lost_relic`, `new_land`, `ancient_text`,
`invention`, `cure`, `hidden_truth`, `prophecy`, `vision`,
`disappearance`, `curse`, `portal`, `cult`, `revelation`, `first_love`,
`forbidden_love`, `courtship`, `jealousy`, `elopement`, `heartbreak`,
`old_flame`, `song`, `theater`, `archive`, `heresy`, `patronage`,
`legend`, `alliance`, `election`, `reform`, `ultimatum`, `coronation`,
`diplomacy`.

Without a condition, an event can occur in any scene. For story scenes this is
normal, for crises it is not: famine should not begin with full warehouses.
Priority — events with `severity`/`stakes` above 0.6.

### 4.3. Old `cooldown`

`hunger_riot` (12), `field_rumor` (8), `wound_fever` (10),
`mandate_crisis` (12), `empty_stores` (12), `broken_army` (12),
`myth_crack` (14), `street_panic` (10), `exposed_network` (12).

`cooldown` is read as **seconds**. With an emission step of 43200 seconds, such
a cooldown does not limit repetition. If days are intended, write
`cooldown_days`; if seconds — `cooldown_seconds`. The audit shows both cases.

## 5. Manual editing checklist

### Event

- [ ] The event has at least one condition, except for story scenes.
- [ ] Pair events (`birth_child`, `marriage`, `parenthood`) require
      `pair_alive`, `pair_same_faction`, and romantic ones additionally
      `opposite_gender`.
- [ ] Death/funeral/inheritance require `has_dead`/`fallen` and do not
      "resurrect" a character.
- [ ] The template has no `{place}`, `{object}`, `{child}`, `{cause}`,
      `{amount}` unless the source is added to `_story_context()`.
- [ ] The cooldown is set in explicit units: `cooldown_days` or
      `cooldown_seconds`.
- [ ] `effects` is empty: an event is a projection, not a cause.
- [ ] Text in the past tense describes what has already happened.
- [ ] `weight`/`probability` are not zero if the event should occur.

### Report

- [ ] `source_by_asset` references an existing post from
      `lore_factions.json`.
- [ ] Every asset has `asset_labels`.
- [ ] Templates contain only slots from §2.3.
- [ ] The tone corresponds to the source's BDI, not to the author's
      omniscience.
- [ ] The player's choice does not change assets directly: only the source's
      morale, needs, beliefs, relations and memory.

### News and chronicle

- [ ] News does not reveal hidden information more precisely than the source.
- [ ] A rumor differs from a report by channel and confidence.
- [ ] Chronicle phrases do not add facts that are not in the journal.

## 6. Check

```bash
venv/bin/python -m campaign.narrative_audit
venv/bin/python -m campaign.narrative_audit --strict
venv/bin/python -m campaign.content_lint
venv/bin/python -m campaign.dialogue.lint
venv/bin/python -m pytest -q tests/test_events_runtime.py \
    tests/test_story_context.py tests/test_narrative_audit.py \
    tests/test_campaign_dispatch.py
git diff --check
```

`--strict` returns code 1 only on errors (for example, an unknown slot).
Warnings are a manual-editing queue; they do not break the build.
