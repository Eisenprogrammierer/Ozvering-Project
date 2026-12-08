# Operation Ozverin

**A single-player strategy game where the whole world is built from finite automata.**
You play a faction leader or a free citizen: negotiate, build a career, spend
influence and resources, and watch other automata act on their own interests.
Five roles, a living LINK chat, an automaton editor and full Russian and
English localisation — in one local client, with no server and no network.

> **Русский:** [README](../../README.md) · [индекс документации](../SUMMARY.md)
>
> **Where to start:** [`DEMO.md`](DEMO.md) — a short launch and a verified path;
> [`ONBOARDING.md`](ONBOARDING.md) — a map of the project by need;
> [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) — canon, decisions and the boundaries
> of the current implementation.

<table>
  <tr>
    <td width="50%"><img src="../images/readme/main_menu_en.jpg" alt="Main menu with the RU and US flags"></td>
    <td width="50%"><img src="../images/readme/role_select_en.png" alt="Role selection"></td>
  </tr>
  <tr>
    <td><img src="../images/readme/automata_campaign_en.png" alt="Automaton campaign: works, reports and events"></td>
    <td><img src="../images/readme/dialogue_chat_en.png" alt="LINK chat: free text and a character reply"></td>
  </tr>
  <tr>
    <td><sub>Main menu: the language switches with the RU/US flags.</sub></td>
    <td><sub>Role selection: campaign leaders and a free citizen.</sub></td>
  </tr>
  <tr>
    <td><sub>Automaton campaign: works, organs and source reports.</sub></td>
    <td><sub>LINK chat: tone is computed from relations and beliefs.</sub></td>
  </tr>
</table>

The frames were captured headless from the real game screens, not assembled as
mockups. They can be reproduced in any environment with `pygame-ce` and dummy
SDL drivers.

## What is inside

* **Five roles.** Four leaders of lore campaigns — `empire_leader`,
  `republic_leader`, `cult_leader`, `corporation_leader` — and a free citizen,
  `free_citizen`. Leaders go through the personality editor and enter the
  automaton campaign; the free citizen starts in the day-based world in an
  office set by the archetype.
* **Automaton campaign.** A faction-automaton acts on other automata through
  works: organs, sub-factions, source reports, BDI characters and a structured
  chronicle. A work has a price and a duration, and an unavailable action has a
  refusal reason.
* **Day-based world.** An infinite sandbox of an officeholder on
  `Core41WorldEngine` (`campaign/core41_world.py`) based on `core41`
  automata 4-2-1: seven domains — order, meaning, provision, status,
  knowledge, care and exchange. Time moves on its own, the career includes
  promotion, transfer and dismissal, and unavailable actions are labelled
  with their reason. The main free mode no longer uses `WorldEngine`; the
  quick campaign from the menu remains on `CampaignEnv`/`WorldEngine`. The
  transitional facades have been removed, and the compatibility layer is
  needed for training and parity tests.
  **Project invariant: there are no finale scenes (win/lose/neutral)
  — no victory or defeat scenes at all.** The game stops only on character
  death or organization collapse.
* **LINK chat.** Free text is parsed locally, with no cloud and no external
  models. The interlocutor answers using relations, beliefs, conversation
  memory and their own position; key phrases are translated into English.
* **Automaton editor.** A separate graph editor for states and transitions with
  JSON storage, an inspector, undo history and structure validation.
* **One client, two languages.** The RU/US flags in the main menu switch the
  interface and content. The choice is saved and applied after a restart;
  documentation is mirrored in `docs/en/`.
* **Single-player.** No accounts, cloud saves, network authority or background
  server. Saves, settings and journals live in the user data directory.

## Quick start

Python 3.10+ is required; CI runs 3.12 and 3.13, and the graphical client uses
`pygame-ce`.

```bash
git clone https://github.com/Eisenprogrammierer/Ozvering-Project.git
cd Ozvering-Project

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

python3 main.py
```

`python3 main.py` opens the main menu. From there:

```bash
python3 main.py --view          # campaign client (same as no flag)
python3 main.py --automata      # graph automaton editor
python3 main.py --fullscreen    # fullscreen
python3 main.py --list-checkpoints   # discovered checkpoints without a window
```

Separate entry points are also preserved: `python3 -m view` and
`python3 -m automata`.

## Game modes

| Mode | What happens | How to enter |
|---|---|---|
| New game | Role selection, personality editor, story and campaign | `python3 main.py` → "New game" |
| Quick campaign | A world without the long introduction | "Quick campaign" in the menu |
| Automaton campaign | Works, organs, reports and faction reactions | after choosing a leader |
| Day-based world | Career, relations, actions and time | the `free_citizen` role |
| LINK chat | Free dialogue with a character | the "LINK" button in a campaign |
| Automaton editor | States, transitions and JSON | `python3 main.py --automata` |

Saves are versioned and migrate additively; settings and journals never enter
the repository tree. The data directory can be set with `OZVERING_DATA_DIR`;
otherwise the XDG directory `~/.local/share/ozvering` is used.

## How it is built

| Layer | Purpose |
|---|---|
| `view/` | Screens, input, rendering, menus, saves and HUD |
| `campaign/` | World, automaton campaign, BDI, dialogue, economy, events |
| `core41/` | The 4-2-1 duel slice, arena, clock and shared agent contracts |
| `agents/` | `BDI`/`QTable`/`MLP` policies, training and checkpoints |
| `automata/` | Model, storage and UI kit of the automaton editor |
| `configs/` | JSON content: roles, worlds, storylines, campaigns, localisation |
| `docs/` | Active documentation; history and plans live in `docs/history/` |

Game content is separated from code: worlds, storylines, roles, campaign
templates, names and translations live in `configs/`. Active documents describe
the current implementation; historical specifications and GAP analyses are in
[`history/`](../history/).

## Localisation

* The Russian original lives in `configs/`; the English copy is in `configs/en/`
  with the same key structure.
* English documentation lives in this directory (`docs/en/`); active Russian
  documentation is in [`docs/`](../).
* The RU/US flags in the main menu write the choice to settings; the interface
  and content switch after a restart.
* The chat NLU surface and key phrases are translated: the English campaign does
  not require Russian input.

## Documentation

| Document | About |
|---|---|
| [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) | Canon, adopted decisions, code boundaries |
| [`SUMMARY.md`](SUMMARY.md) | A compact overview of the ontology and layers |
| [`DEMO.md`](DEMO.md) | Short launch and honest limitations |
| [`ONBOARDING.md`](ONBOARDING.md) | A five-minute route through the project |
| [`WORLD.md`](WORLD.md) | The day-based world and seven domains |
| [`CAMPAIGN_UI.md`](CAMPAIGN_UI.md) | Screens and campaign flows |
| [`AUTOMATA.md`](AUTOMATA.md) | The editor and the automaton model |
| [`CONTENT.md`](CONTENT.md) | JSON content without code changes |
| [`DIALOGUE_NLG.md`](DIALOGUE_NLG.md) | Chat, NLU and answer synthesis |
| [`HOWTO.md`](HOWTO.md) | How to play, train and contribute |
| [`TODO.md`](TODO.md) | Open tasks only |
| [`RELEASE.md`](RELEASE.md) | Release format and readiness checklist |

## Checks

```bash
venv/bin/python -m pytest -q                    # the whole test suite
python3 -m pycodestyle                          # style, line length 79
python3 -m campaign.content_lint                # JSON content
python3 -m campaign.dialogue.lint               # dialogue data
python3 -m campaign.cognition.rive_compiler --check
python3 -m campaign.cognition.soar_compiler --check
```

CI is [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml): build and
tests on Python 3.12/3.13, content and cognition linters, `pycodestyle`,
documentation consistency and a clean wheel build.

## License

MIT. Details are in [`LICENSE`](../../LICENSE).
