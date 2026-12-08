# Project overview

> **Role.** A compact entry point into the project and an index of the current
> documents. This is **not** a source of truth. The canon is
> [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md), the target model is
> [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md), the current day world is
> [`WORLD.md`](WORLD.md), the automata campaign is
> [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md). If they disagree, they are
> right.

## What this is

`Ozvering-Project` is a world simulation where all entities are described by a
single **4-2-1** ontology: inputs, outputs, handlers, states; force `F` and
energy `E`; work `W`. Characters additionally have BDI. Items have no
consciousness but can act through handlers.

Three layers coexist and do not mix:

| Layer | Role | Where |
|---|---|---|
| `core41/` + `agents/` | target 4-2-1 slice and trainable arena policies | `core41/`, `agents/` |
| Automata campaign | factions, organs, works, character BDI, real time | `campaign/automata.py`, `configs/campaigns/` |
| Day world (`free_citizen`/`world_actor`) | positions, free life, `Core41WorldEngine` | `campaign/core41_world.py`, `configs/worlds/` |

The main free mode runs on `Core41WorldEngine` on the basis of `core41`
automata 4-2-1; `WorldEngine` is not used there, but remains a compatibility
layer for `CampaignEnv` and parity tests, and `campaign/world_campaign.py` is
a data adapter. The quick campaign from the menu still goes through
`CampaignEnv`/`WorldEngine`. Coalitions are cancelled as a free-mode layer;
LOD is deferred indefinitely; storyline chapters and finale scenes are not
implemented (project invariant — no win/lose/neutral scenes).

The combat modules `warfare*.py` are removed; `campaign/lod.py` remains in the tree,
but in free mode LOD is deferred and the layer is not used. The full legacy engine is
archived in `experiments/simulation.py` and is not used by the active layers;
the campaign character lives in `campaign/agent_model.py`. The target model and
the current implementation differ deliberately; the differences are recorded
in [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) §4.

## Key invariants

1. Any state change goes through work: input, handler, recipient state.
2. One universal energy. The form of work (`force`/`info`) is a channel, not a
   separate currency.
3. BDI exists only in conscious entities; items are automata without BDI.
4. Time is physical: at `1×` one real second equals one game second.
   Acceleration is an explicit multiplier; pause/deceleration below `1×`/rewind
   are forbidden. A free day is `86400` seconds.
5. A character is a subject: personal goal, trust, grievance and memory of
   orders influence the choice and the effect of work
   (`ai_model.character_agency`).
6. Victory is not objective; there are scenario goals and defeat conditions.
7. The plot is a projection of the simulation: the chronicle, episodes and
   finale are assembled from state and journal (`campaign/chronicle.py`), not
   from authored arcs, choices and scenes. The free world does not set `days`
   and is not limited by a chapter.

## Running

```bash
python3 main.py              # view/ client
python3 main.py --automata   # automata editor
python3 main.py --log        # file log (rewritten on start)
venv/bin/python -m pytest -q  # tests
```

The full route through modes, environment and debugging is
[`ONBOARDING.md`](ONBOARDING.md). Commands and contributing are in
[`HOWTO.md`](HOWTO.md), `README.md`.

## Language

The interface switches between Russian and English. The main menu has two
flag buttons (RU and US) for this, and the settings screen has a "Language"
line. The choice is saved in `settings.json` and applied after the process
restarts, because content paths are computed at import.

| What | Where |
|---|---|
| Language layer, string catalog | `ozvering_i18n.py`, `configs/i18n/en.json` |
| English content | `configs/en/` (same path layout as `configs/`) |
| English documentation | `docs/en/` |
| Selector | `view/screens/main_menu.py`, `view/screens/settings_menu.py` |

Russian originals remain the source of truth. If an English copy of a file
is missing, the loader falls back to Russian. SWOT analyses are not part of
the public documentation: they are local files in the repository root.

## Documentation

- [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) — decisions, invariants, map.
- [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md) — target model of the world.
- [`FORMULAS.md`](FORMULAS.md) — formulas, units, constants.
- [`ALGORITHMS.md`](ALGORITHMS.md) — tick, features, training.
- [`COGNITION.md`](COGNITION.md) — Soar and RiveScript: flags, runtimes,
  compilers, snapshots, corpus.
- [`CONTENT.md`](CONTENT.md) — JSON content and loaders.
- [`CAMPAIGN_EVENTS_BDI.md`](CAMPAIGN_EVENTS_BDI.md) — reports, rumors,
  intercepts, countermeasures and the event feed.
- [`TODO.md`](TODO.md) — open tasks only.
- [`history/`](../history/) — the past; not canon and not rewritten.
