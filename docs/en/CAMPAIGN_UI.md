# CAMPAIGN_UI.md — the campaign interface `view/`

This document describes the flows of the campaign UI:

* **`free_citizen` → daily world** — the main `WorldScreen` flow: the role of a
  free citizen, the `agora_campaign` storyline, and the archetype sets the
  starting post in `agora_world.json`; without an archetype the player chooses
  the post themselves. The detailed specification is in [`WORLD.md`](WORLD.md).
* **`world_actor` → the same world in test fixtures** — a full biography,
  choice of automaton and post; the engine and screen are the same.
* **`automata` → campaigns of four factions** — Empire, Republic, Cult of
  Earth and Trade Planet. The unit of simulation is a faction-automaton that
  acts on other automata through works, not through companies. The detailed
  specification is in [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md).
* **`faction_leader` → "Charter of Agora"** — a legacy civil grand strategy
  about a character who leads a coalition and negotiates the city Charter.
  The role is tagged `legacy` and is not shown in the regular list.
  Specification — [`../history/STRATEGY.md`](../history/STRATEGY.md).
* **`mvp_demo` and old scenarios** — a removed legacy flow with an isometric
  RTS map. Its storylines, fixtures and code are no longer shipped: the
  `rts_scene`/`hq_scene` scenes and `gameplay` without automata/strategy mode
  are skipped with a warning in the log.

The campaign character lives in
[`campaign/agent_model.py`](../../campaign/agent_model.py); the world flow and
the strategy flow do not use combat squads. The historical warfare core is
preserved only in [`../history/WARFARE.md`](../history/WARFARE.md).

## Launch

```bash
python3 main.py --view             # campaign interface (also the default)
python3 main.py --view -f          # the same in fullscreen mode
python3 -m view                    # alternative entry point
```

There is no separate legacy `ui/` client any more. There is also no separate
arena client: the game_engine.py file and the arena flag have been removed,
and the duel remains a library mode of `core41` (tests and training).

## Player role, faction and storyline

The role catalog is `configs/roles/`. In the current distribution `roles.json`
contains four lore roles (Emperor, Speaker of Parliament, High Priest,
Director General) and the free citizen `free_citizen`. Lore roles reference
their own automata storylines, `free_citizen` references `agora_campaign` and
the daily world. The launch mode is taken from the role's `story_mode`, then
from the storyline's `mode`: `free` opens `Core41WorldEngine`, `chapter` opens
the automata campaign. Roles are added by separate `configs/roles/*.json` files
(a single object or `{"roles": [...]}`).

**New game** in the current distribution follows the chain
**role → hero identity → automata campaign** for lore roles and
**role → hero identity → daily world** for `free_citizen`. Choosing the role,
faction and storyline takes two steps: first the entry is highlighted and
shows the full description in the right panel, then a separate "Continue"
button confirms the choice. For storylines with `identity_editor: true`,
`IdentityEditorScreen` opens: name, gender, origin, calling, value, weakness
and main trait. Only "Start campaign" passes the profile to
`App.start_storyline()`.

Gender affects more than the biography: the preset selects
`role_title_base`/`role_title_female` and `leader_title_base`/
`leader_title_female`, so in scenes and on the automata screen a woman sees
"empress", "speaker of parliament", "high priestess" or "director general".
The scene placeholder is `{player_role_title}`; the legacy scene with hands
and reading a task from lore campaigns has been removed — only the novella
and `gameplay` remain.

`AutomataScreen` is the main campaign screen: on the left the map of the known
world and information about the selected faction, in the center the list of
works, below it the "Selected work" block with description, organ and target,
on the right the event feed. The map is a projection of a metric graph: nodes
are connected by edges with lengths, and there are no world coordinates in the
data. It reveals a faction only when news about it has arrived, and not before
that news's `release_at`. The "INTEL" panel always shows the selected
faction's assets. The player knows their own faction's starting values
immediately; afterwards a metric changes only after they have read a report,
and only for the asset that report is about. If the budget was not reported,
the budget on screen does not change. Clicking a map node selects a faction
for the intel panel. The mouse wheel over the map changes the zoom with the
anchor under the cursor, dragging with the left button pans the graph; the
percentages in the corner of the map show the current zoom, and panning is
limited to the visible area. Bottom panel buttons:
"Start · 1 slot", "Speed up · xN", "Slower · xN", "Network", "Codex";
top right — "COMMS", "IN PROGRESS", "REPORTS" and "EMULATION".
On the right, instead of the former "WORK LOG", there is now "EVENTS": it
carries storyline news and dispatches that the player simply takes note of,
as well as a short summary of the last work. For such informational events
there is no separate window — they always appear on the main screen. The feed
keeps the entire available log and scrolls with the mouse wheel: the header
"FEED · N/M" shows how many entries remain before your eyes out of the total,
and the wheel up opens older news. News about other factions' decisions
appears here with a delivery delay; here too the city sends a summary (where
things are thin and where they are solid), market prices and street rumors
about faction moods. These news items do not change assets and never stop the
emulation. Above the feed, the chief of staff's summary gives a qualitative
tone: where things are thin, what awaits a decision, which promises are
unfulfilled, whether there are ready interceptions, and which assets have been
rising or sagging in recent days.
The campaign runs in real time: `1x` equals one physical second, the speed-up
button raises the multiplier to the next level from the config (by default up
to `x32`), and "Slower" cancels one speed-up and never goes below `1x`.
There is no pause and no rewind. The header shows game time, speed, cycle
number and occupied slots (`slots 1/2`), and on the right — the goal, the
course of the ruling subfaction, defeat thresholds, the player's and the
opponent's progress, how many cycles the advantage must be held, a risk
warning and the balance bar. There are no storyline beat scenes or choices in
the automata campaign: the feed shows the chronicle from `campaign.narrative`,
assembled by `campaign/chronicle.py`, together with background news without
duplicates.
The free `agora_campaign` mode does not start with an authored slide but with
the `world_briefing` scene: `campaign/world_briefing.py` assembles a summary
from the world config, profile and state, and the epilogue shows the state,
day, mode (free world; the story is not limited) and reputation.
There is no action reserve any more: slots belong to characters
(`action_process.character_slots`, a post may have more), and each work
occupies the performer's personal slot for the duration. The cost is charged
at launch, and the effect is applied on process completion; while suitable
characters have no free slot, a new work cannot be started. The automata
response, organization tick and outcome check run continuously at their own
intervals from `campaigns/base/automata_defaults.json`: cycle `86400` s,
automata response `43200` s, organization tick `86400` s. Thanks to slots and
speed-up, the campaign does not require frequent reaction.
The "IN PROGRESS" button opens a separate `ProcessesOverlay` window: at the
top are slot cards (`slot_cards()`) with time remaining and a progress bar,
below them all active processes and unfolding effects with target, time
remaining and progress bar. An active row has a "CANCEL" button:
`cancel_action(side, process_id)` frees the slot, returns the price with a
retention share of `action_process.cancel.penalty` (by default `0.5`) and
writes the reason to the log. Long captions are no longer rendered into the
bottom panel and do not creep under the control buttons.
The "REPORTS · N" button opens `ReportsOverlay` — a window for events that
require a player decision and for intercepted foreign dispatches. The number
on the button sums pending reports and interceptions ready to be opened.
Regular `story_events` do not go here: they live in the right feed of the main
screen. The reports window shows the source and their post, the channel, a
verbal confidence and a qualitative asset band, as well as three decisions:
"Trust", "Verify", "Ignore". The failure threshold, the margin to it and the
trend from the previous report are not shown: that is campaign knowledge, not
the source's, and the hint would bypass partial observability. Verification is
free: it does not spend actions and does not require a budget, the report is
simply refined.
A report is considered read when the card is shown to the player; that is
exactly when the corresponding metric on the main screen is updated, and only
it.
Text wraps inside the card, the buttons sit below and are not overlapped. If
the report text is longer than the card, it scrolls with the mouse wheel and a
scrollbar appears on the right: the wheel controls only the text, while reports
are switched with the ‹ › arrows. A short report still pages with the wheel or
arrows; switching reports resets the scroll.
Interceptions stand in the same queue after reports. While the cipher is "in
transit", the card shows only the faction and waits for delivery; a ready
interception hides the source, text and decision until the player presses
"Open". Opening is free and shows the source's dispatch, their band,
confidence and the decision the foreign leader made. After opening, countermeasure
buttons appear below: "Warn your leader" and "Undermine trust in the source".
Above the buttons the card lists the countermeasures and their benefit: whom
exactly is warned or whose trust is undermined, and what it gives the player.
The second countermeasure is available only when the motive for the forgery is
revealed; an unavailable button is dimmed and explains the reason. An accepted
countermeasure is shown in the card and is not repeated.
If the opponent noticed the
interference, a response line appears in the card, and in the right "EVENTS"
feed — an entry "Opponent's response". An interception does not stop the
emulation: it is information, not a mandatory decision.
Verifying a formal report shows the true band, while verifying a rumor gives
no truth: a new claim appears with a more insistent wording. If sources
disagree, the card shows the second claim as a "Earlier …" line, and one choice
closes both reports. The lines "last time you…" and "you promised…" stand in
the body of the card above the buttons; verifying a forgery can reveal the
motive. The consequences of decisions remain in the BDI, relations and morale
of the source, and assets do not change directly.
The "EMULATION" button opens `TimeEmulationOverlay`. The player chooses a step
(hour, day, week, month, year) and starts the simulation: time moves forward
without a speed multiplier, and work, AI, storyline events, processes and
outcomes are computed over the whole interval. The "PAUSE" button stops the
simulation at an arbitrary moment and preserves the elapsed part of the step;
"RESUME" returns to the same place, "Close" ends the window. The
organizational tick and full character autonomy are enabled several times
during a long step, otherwise a month would have to be computed for tens of
seconds; the remaining subsystems run over the whole interval. Pausing the
emulation does not change the physical invariant `1x = 1:1`: it is a skip
through time, not an acceleration of the pace.
If during emulation an event appears that requires a player decision, the
simulation is **emergency-stopped**: the current slice finishes, the "Resume"
button is blocked, and the window shows exactly who is waiting for an answer.
A "GO TO REPORTS" button appears next to it, which immediately opens the
decision window; after answering, you can return and continue the remaining
part of the step. You can neither continue the step nor open a new emulation
until the decision is made. This is not a deferred notification: the event
cannot be lost or ignored by scrolling time further.
The same stop triggers on a critical need of the hero or the leader of their
faction: the window explains whom and which need must be addressed, and offers
"Ignore" with a hysteresis pause. Other NPCs do not block time: their hunger
and fatigue are visible in the feed and reduce health.
Needs on the screens are shown as band icons
`calm/strained/urgent/critical`, without numerical scales. The main screen does
not duplicate the whole list: the intel panel at the bottom shows only icons of
those hero needs that have left the calm band. The "NEEDS" button (or `N`)
opens a separate `NeedsOverlay` tab: there all needs are listed with an icon
and a verbal band, and on the right — personal care `feed`/`rest`/`treat` with
a cost in resources. These works are marked `self_only` and are available only
to the hero. Caring for other people is not part of the player's management:
their needs are covered by daily routine at the expense of `supply` and faction
willingness, and the player manages exactly the resources.
Interactions also live in time: reinforcing an organ — a day, reforming an
organ — two weeks, promoting a person — a week, support — hours. The duration
policy is set in `action_process.interaction_durations` and can be overridden
by the scenario; an explicit call duration still takes priority. For works
with procedures the card shows an estimate of the full route and the detour,
and the `R` key switches the route before launch.
Detailed campaign statistics are written not to the console but to the file
`campaign_stats.log` (JSON Lines). It contains daily asset slices with
breakdown by formulas, the BDI life of each character, work chance formulas,
effect impulses and outcome checks; the format and parsing examples are
described in [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md), section "File
audit of statistics".
Faction, people and organ cards show verbal levels ("legitimacy: high",
"integrity: damaged"), not exact shares: the decision is made by meaning, while
the numbers remain in the campaign log and debug log. Global shortcuts do not
intercept regular input: `Ctrl+L` opens the turn log, `F5` performs a quick
save; `Ctrl+T` belongs to the arena tick and does not end the campaign cycle.
Single letters in the comms chat remain text.
Unavailable works remain in the list with a reason: cooldown, lack of assets,
"already done", "exhausted (N of N)" or an unmet `requires` condition. After
completion a work shows not only the outcome text but also qualitative deltas:
which of your assets rose or sagged and how the opponent's goal changed
(`asset_deltas` + `delta_phrase`). Exact numbers still remain in the log, while
the screen shows verbal steps. "Network" opens
`AutomataNetworkScreen` — a grid of equal organs of the faction connected by the
`links` field (not `parent_id`). Nodes are laid out in a grid, edges are drawn
along the links, and the selected organ highlights itself and its neighbors and
shows integrity, state, works and interactions. The "AUTOMATA" tab lets the
selected organ give a command to another automaton of its network
(coordination, reserve transfer, directive to a neighbor, support request),
after which the target is chosen by clicking a graph node. The "INFLUENCE" tab
contains `reinforce`, `reform`, `purge`, `resupply`, the "PERSONNEL" tab —
the faction's people and the actions `promote`, `reward`, `reassure`,
`interrogate`, `transfer`. For a transfer, first select the action, then the
target organ by clicking a graph node: available targets are highlighted,
unavailable ones report the reason. Clicking an organ from "PERSONNEL" without
a selected transfer switches the screen back to "INFLUENCE", so reinforcing an
organ does not throw the player into the personnel list. The bottom panel shows
the number of vacancies — posts freed after transfers.
Only your own faction is available in the network: foreign organs and
characters cannot be selected or reinforced. Each interaction or command
occupies the performer's personal slot for the duration of the process and does
not end the cycle; the effect appears on completion. While there is no free
slot, the button reports this and does not start the action. There is no hard
turn limit — the campaign runs until an outcome takes shape.

The campaign codex (`view/screens/campaign_codex.py`) also works with the live
campaign: an entry of your own faction gets action buttons at the bottom of the
card. For a character these are `promote`, `reward`, `reassure`,
`interrogate`, for an organ — `reinforce`, `reform`, `purge`, `resupply`.
The action occupies the performer's personal slot, is applied on process
completion and does not require switching to the network; entries of foreign
factions remain view-only.
Political actions on oneself are forbidden: interactions with
`allow_self: false` (the default) show the reason "cannot be applied to
oneself". The exception is personal care `feed`/`rest`/`treat`.

In test fixtures the `world_actor` role takes a different entrance into the
same world: **role → biography → automaton and post → world**. The player
creates a specific person and then enters a state, church, enterprise,
community or other structure at the chosen level. Authority is limited by the
post; the automaton keeps its own interests and resources. `WorldScreen` has
four tabs — "Characters", "Organizations", "Norms", "Personality"; characters
and organizations have three sub-tabs each, norms — one, personality — three.
Success and consequence forecasts are given in words, without exact
percentages. A character, item and norm are chosen as `entity_ref` targets, so
the interface offers declared actions with a form (hug, gift, cite a norm, use
an item), not only legacy actions.

If the `faction_leader` role is added to JSON, it remains for old tests and
saves. The role has the `legacy` tag, so `RoleSelectScreen` does not show it.
Direct role selection through `RoleCatalog` and the old "Charter of Agora"
storyline continue to work.

The screen `view/screens/faction_select.py` shows two civil coalitions of the
legacy flow:

* **Northern Union** — an assembly of districts, cooperatives and craft
  guilds;
* **Agoran Consortium** — trade chambers, the port and the technical
  directorate.

The choice changes the side, the roster of available characters, the
organization, the mandate text and the starting resources. Instead of a number
of companies the screen shows the number of support groups and civil support.

The legacy "Charter of Agora" storyline is added by JSON files and does not use
character creation. The main storyline file binds the civil template
`configs/campaigns/<name>.json` and the strategy `configs/strategy/<name>.json`.
Scenes: novella, mandate document and the `strategy` scene. These files are not
in the distribution; the test set is in `tests/fixtures/content/`.

When a storyline launches, `App.start_storyline()` generates a deterministic
preset (`campaign/preset.py`). The seed is taken from the storyline's
`campaign_seed`; for lore automata campaigns it matches the `default_seed` of
the corresponding template. For the civil template the preset contains:

* two civil coalitions with goals, resources and non-military posts;
* named characters: groups of four people per side;
* organizations such as `Council of the North` and `Directory of Agora`;
* urban environment features, hook events and dramatist actors;
* `scenario.mode = "strategy"`, an empty `units` list and the path to the
  strategy.

The military template is a legacy testbed for checking brigade geometry and
save compatibility. It is not used by lore campaigns and does not set the
narrative frame: in the distribution "16 companies against 32" remains only a
test fixture. The current conflict model is the interaction of
faction-automata.

CLI of the campaign layer:

```bash
python3 -m campaign --list-roles
python3 -m campaign --list-presets
python3 -m campaign --generate --seed 7 --out campaigns/test_campaign_seed7.json
python3 -m campaign --show campaigns/test_campaign_seed7.json
```

The role and preset are saved together with the campaign in the user data-dir
(`OZVERING_DATA_DIR`, otherwise `~/.local/share/ozvering/saves/campaign/*.json`).
The world snapshot is stored in `storyline_snapshot["state"]["world"]` and
restored in `WorldScreen`; the legacy strategy snapshot — in
`storyline_snapshot["state"]["strategy"]` and restored in `StrategyScreen`; the
automata snapshot — in `campaign["automata"]` and restored in `AutomataScreen`.
"Continue" selects only such compatible saves: a legacy military snapshot
without these branches does not open and does not lead to the "Valley-1" map.

## What was moved

| Block | Modules | Purpose |
|------|--------|-----------|
| Application | `view/app.py` — facade; implementation — `app_core.py`, `app_storyline.py`, `app_scenes.py`, `app_flow.py`, `app_dialogue.py`, `app_saves.py`, `app_menu.py`, `app_support.py` | window, fonts, music, screen stack, storyline |
| Screens | `view/screens/` | menu, settings, saves, role selection, identity editor, biography, automaton and post selection, world `world_screen.py` (+ `world_screen_*.py`), faction selection, novella, documents, campaign codex, automata network `automata_network.py` (+ `automata_network_*.py`), civil strategy `strategy_screen.py` |
| Widgets | `view/ui/` | `ScreenManager`, buttons/panels, asset loader, music, overlays, automatic text fitting |
| World | `campaign/world.py`, `view/screens/world_screen.py`, `view/support/world_text.py`, `view/ui/world_art.py`, `configs/worlds/` | seven domains, polities, nodes, posts, actions, characters, items, skills, qualitative forecast, tabs and world snapshots |
| Strategy | `campaign/strategy.py`, `view/screens/strategy_screen.py`, `configs/strategy/` | legacy: entities, actions, consequences, resources and "Charter of Agora" snapshots |
| Content | `configs/` | orders, documents, notebook, dialogues, storylines |
| Maps | `scenarios/` | `.npz` maps of elevations/biomes |
| Assets | `assets/` | fonts; old images are preserved only as an archive |
| Placeholders | `view/ui/placeholders.py` | procedural campaign images |
| Music | `music/` | background tracks |

The campaign `AssetLoader` by default does not read old JPG/PNG:
`use_placeholders` defaults to `true` (there is no
`configs/view/presentation.json` file in the distribution), and the regular
`AssetLoader.load()` returns a deterministic procedural placeholder named
after the asset. This behavior is preserved for old screens. For codex and
network buttons, automaton cards and metric rows there are separate quiet
`backdrop_surface`/`icon_surface` methods: they provide a procedural
background and icon without covering interface labels.

The new `WorldScreen` uses a separate `AssetLoader.load_asset()`: it first looks
for a real file and only creates a placeholder if it is missing. Thus the world
gets a tileset background, portraits, coats of arms and icons without changing
the global switch and without breaking tests of old screens. File names and
fallback variants are described in [`../../assets/README.md`](../../assets/README.md).
Music tracks are still hooked up as before.

## Adapter architecture

```
campaign/                # roles, presets, generator, strategy, storage, CLI
  strategy.py            # pure "Charter of Agora" model: entities/actions/outcomes
view/
  app.py                 # App: window, music, routing, storyline scenes
  screens/               # screens: strategy, novella, documents, world, automata
  ui/                    # screen manager, widgets, assets, overlays
    text_layout.py       # text wrapping and auto-fitting to the window
  support/
    save_system.py       # slots <data-dir>/saves/campaign/*.json
    content.py           # JSON content loader; production ships payload_kinds.json
    storyline.py         # declarative storylines and mode conditions
    effects.py           # effect → segment/tension (if state exists)
    log_journal.py       # unified log setup (--log)
```

### Strategic state

`StrategyEngine` (`campaign/strategy.py`) does not depend on pygame or the
library arena `core41`. It builds available entities from the civil preset and
static JSON, checks action compatibility, computes price and requirements,
performs a deterministic roll, applies effects, stores obligations and deferred
traces, ends the day and checks victory or defeat. `StrategyScreen` shows three
fields: who is available, what can be done and what the possible consequences
are. The state snapshot is part of the storyline snapshot; on load,
`StrategyScreen` opens.

### Legacy RTS removed

The military RTS campaign (RTSScreen, CampaignEngine, CampaignState,
CampaignTimeSystem, assembly scenario, front geometry, logistics, needs,
commander traits and their overlays) has been removed. The active modes are the
automata campaign, civil strategy and the world; each has its own state and its
own snapshot. Old military saves do not open:
`save_is_compatible()` passes only automata, strategy and world.

### Saves

Slots live in `<data-dir>/saves/campaign/` (`OZVERING_DATA_DIR`, otherwise
`~/.local/share/ozvering`). The common snapshot shell is unified, and the mode
state lives in its own branch:

```json
{
  "version": 4,
  "updated": "2026-12-02 12:00:00",
  "campaign": {"mode": "automata", "automata": {}},
  "storyline": {"state": {"world": {}}},
  "campaign_role": {},
  "campaign_preset": {},
  "dialogue": {},
  "soar": {}
}
```

* automata write the snapshot to `campaign["automata"]`;
* strategy and the world live in `storyline["state"]["strategy"]` and
  `storyline["state"]["world"]`; for strategy `campaign` contains only the
  marker `{"mode": "strategy"}`;
* storyline variables and the scene position are restored through
  `StorylineInterpreter.load_from_snapshot()`;
* `save_is_compatible()` passes only these three modes, so old military
  snapshots do not open;
* 1→4 migrations preserve unknown fields and do not break reading a file
  written by a newer build.

## Music and attribution

Tracks are taken from `music/{overture,ambient,victorious,tragic}`. In the
bottom right corner of the main menu, in a small dimmed font, is displayed
**Music by Kevin MacLeod**.

## Porting limitations

* This is a UI skeleton: the complex campaign economy, metamorphoses and the
  legacy `TickEngine` were not ported.
* Legacy RTS is removed entirely: the screen, military state, campaign clock
  and assembly scenario. The `rts_scene`/`hq_scene` scenes and `gameplay`
  without automata/strategy mode are skipped.
* Legacy combat, blocking detachments and reinforcement calculations were
  removed together with `warfare*.py`; the UI does not draw them. Morale and
  panic of the campaign character are computed in `campaign/agent_model.py`.
* Long text on the novella, character creation, dialogue, interruption and camp
  screens is automatically reduced and wrapped within its rectangle
  (`view/ui/text_layout.py`).
* Roles and presets: `tests/test_campaign.py` (role catalog, determinism,
  structure of characters/factions/organizations, environment, events,
  dramatist, company roster, snapshot and save/load, CLI; without pygame).
* Legacy RTS no longer has separate tests: its screen, state and overlays are
  removed. Campaign characters are covered by
  `tests/test_lore_characters.py`, `tests/test_archetypes.py` and
  `tests/test_bdi.py`.
* Graphics checks run headless:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python3 -m view
```
