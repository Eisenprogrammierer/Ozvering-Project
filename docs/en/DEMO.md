# Demo: launch and readiness

> **Check date:** 2026-12-08.
> The project canon is [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md), open tasks
> are in [`TODO.md`](TODO.md).

## 1. Quick launch

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt -r requirements-dev.txt
venv/bin/python main.py
```

Without a flag, the modern `view/` client opens: main menu → "New Game" → role
→ story → campaign/day world. The shortest path to the game is "Quick
Campaign" in the main menu.

| Command | What it opens |
| --- | --- |
| `venv/bin/python main.py` | `view/` main menu (default mode) |
| `venv/bin/python main.py --campaign` | same, explicit flag |
| `venv/bin/python main.py --automata` | automata editor |
| `venv/bin/python main.py --list-checkpoints` | checkpoint list without a window |
| `venv/bin/python -m campaign.dialogue.lint` | dialogue data check |
| `venv/bin/python -m campaign.content_lint` | content check |

The journal is written only with `--log`/`--log-file`; every launch overwrites
the file.

## 2. Verified demo path

| What was checked | How | Result |
| --- | --- | --- |
| Main menu and live loop | `tests/test_gui_smoke.py` | frames are drawn, the menu is alive |
| "Quick Campaign" | `tests/test_demo_path.py`, manual run | a turn ends the day; manual run — 229 actions over 8 turns up to day 9 |
| "New Game" → role → story | `tests/test_campaign.py`, `tests/test_view_world.py` | reaches position and world selection |
| Free life (`free_citizen`) | manual headless run, `tests/test_free_mode.py` | the world opens, 65 actions, the day advances, the save is written |
| Lore campaign (`empire_leader`) | manual headless run | briefing → automata campaign → work in a personal slot |
| Day world and action | `tests/test_view_world.py`, `tests/test_world*.py` | the action executes, the day moves |
| Automata campaign | `tests/test_automata_campaign.py`, `tests/test_gui_smoke.py` | turns, processes, chronicle |
| "LINK" chat | `tests/test_view_dialogue_chat.py` | agent reply, tone is computed |
| Automata editor | `main.py --automata` | opens, the loop works |
| Saves and settings | `tests/test_save_system.py`, `tests/test_view_settings.py` | save/load, settings survive a restart |
| Headless smoke | `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy venv/bin/python -m pytest -q tests/test_gui_smoke.py` | green |

## 3. Demo limitations

These are not blockers, but they are listed honestly:

- graphics are procedural placeholders (by default `use_placeholders=true`;
  the file `configs/view/presentation.json` is not in the distribution); there
  are no real character portraits;
- music is 19 Kevin MacLeod tracks without per-track license files;
- `pip install .` does not install `assets/`, `configs/`, `music/`; the demo
  runs from the repository tree or a PyInstaller build;
- saves, settings and journals are written to the user data-dir
  (`OZVERING_DATA_DIR`, otherwise XDG `~/.local/share/ozvering`), not into the
  project tree; the save schema is `SAVE_VERSION = 4` with migrations 1→4;
- the legacy client `ui/` is removed: its UI kit moved to `automata/kit/`, and
  the full legacy duel engine is archived in `experiments/simulation.py`;
  there is no separate arena client anymore, the duel remains the `core41`
  library.

## 4. What to finish after the demo

Priorities and details are in [`TODO.md`](TODO.md). In short:

### 4.1. Legacy layer (done)

The legacy client `ui/` is removed, the UI kit is moved to `automata/kit/`; the
full legacy engine is archived in `experiments/simulation.py`, the combat
modules `warfare*.py` are removed, and `campaign/lod.py` remains in the tree but is
unused in free mode until LOD is implemented; the legacy client flags are gone;
`scenarios/maps/` is no longer needed by `view/`, and `campaigns/` remains the
output directory for `save_preset()` presets. The free mode is reduced to the
specifics of the campaign story: `agora_campaign` declares `mode: free`, and
the role's `story_mode` selects `free` or `chapter`; there is no separate
`free_life` story in the data.

### 4.2. Playability and content (P1)

- real portraits and music licenses.

### 4.3. Infrastructure (P2)

- move logs, saves and settings to the XDG data-dir — done
  (`view/support/paths.py`, `OZVERING_DATA_DIR`);
- maintain save-schema migrations for future changes (currently the 1→4 path
  is covered);
- Windows/macOS build and CI artifact;
- the former dependency `campaign → organizations.runtime → warfare_support`
  is eliminated: the organizations runtime no longer inherits the legacy
  environment, and a normal launch does not load the arena.

### 4.4. AI (P1, separate track)

- W2a: eval matrix and self-play for the NPC policy;
- language coverage and dialogue parity, then removal of shadow;
- full dismantling of legacy AI modules — only after these checks.
