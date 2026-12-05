# Invariant: the plot is a projection of the simulation

> **Date:** 2026-11-24.
> **Status:** mandatory architectural invariant.
> **Related documents:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md),
> [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md), [`TODO.md`](TODO.md).

## 1. Statement

**The plot is not written into either code or data. The plot is the result of
the simulation: a chronicle of causally connected state changes and a finale
computed from the final state.**

An authored sequence of scenes is a script, even if it lives in JSON. Moving a
script from Python into `configs/` does not make it a simulation. Both variants
are forbidden: an `if` for the campaign in code, and an "arc" of pre-written
beat scenes in data.

## 2. What is forbidden

- A list of scenes with a display order and thresholds like "show on cycle 5".
- Pre-written choices and their consequences.
- Pre-written finales and `variant_by` variables selected by a scene.
- Scene texts tied to a specific campaign, faction or character.
- Any table of "if campaign X, then plot Y" — in code or in JSON.

## 3. What is allowed

- **Mechanics:** assets, organs, works, processes, BDI, sub-factions,
  relations, victory and defeat thresholds. These are causes, not plot.
- **Language resources:** vocabulary, morphology, syntactic constructions,
  agreement rules. This is language, not a sequence of events.
- **Procedural ambience:** templates for reports, news and rumors
  (`configs/systems/events.json`, `dispatch`). This is atmosphere that does not
  set the plot and does not select the finale.
- **Exposition from state:** the starting briefing assembled from the faction
  name, role, score weights and defeat thresholds.

The boundary is simple: if the text specifies **what will happen next**, it is
plot and it is forbidden. If the text describes **an already computed state**,
it is a projection.

## 4. How the plot is built

1. **The simulation** changes state: works, processes, interactions, decisions
   on reports, automaton transitions.
2. **The structured journal** (`AutomataCampaign.narrative`) records every
   fact: who, to whom, by which mechanism, success/failure, deltas of assets,
   integrity, morale.
3. **The chronicle** (`campaign/chronicle.py`) groups facts into episodes,
   computes significance from the magnitude of state change and generates text
   from the record fields. There are no plot strings in the module — only
   language constructions.
4. **The finale** is computed from the final state: score, thresholds, turn,
   dominant sub-factions, decisive episodes. `win_scene`/`lose_scene` are not
   needed in data.
5. **The starting briefing** is assembled from the same data as the campaign
   screen.

## 5. Acceptance criteria

- In `configs/storylines/*_campaign.json` and `*_campaign_scenes.json` there is
  no `arc`, `win_scene`, `lose_scene`, `variants`, `variant_by`, `choices`.
- `automata` stories contain no slide with plot text; the sequence of scenes is
  `gameplay` only.
- `pytest tests/test_narrative_emergence.py` proves:
  - the chronicle is generated only from the simulation journal;
  - its text is absent from the configs verbatim;
  - different runs produce different episodes;
  - the chronicle survives save and load;
  - the finale contains the score and thresholds from state, not from a scene;
  - the effect of a process is causally linked to a decision, and the course of
    a sub-faction changes works and score weights;
  - the literary layer and marker phrases remain language, not plot.
- `campaign.content_lint` checks `chronicle_phrases.json`: significance
  categories match `openings`, placeholders are limited to
  `{decision}`/`{body}`/`{cause}`/`{label}`, unknown fields are forbidden.
- The production free-life world does not set `days` and `storyline`: the
  number of days is not the horizon of a chapter.
- Deleting any `configs/storylines/*` file neither adds nor removes a single
  chronicle episode: the chronicle depends only on the simulation.

## 6. What is considered open

There are no open architectural items. The causal link of episodes, the course
of the ruling sub-faction, the free-life "Agora" and the literary layer are
closed:

- journal records carry `id`/`cause_id`; a process links the effect to the
  launch decision, a report — to the original report, and the chronicle
  assembles the consequence into the episode of the cause;
- the course of the ruling sub-faction influences the price and strength of the
  works of its organs and the score weights, not just the caption in the
  header;
- free-life "Agora" starts the `world_briefing` scene from the world config and
  state, and the epilogue shows the state, day, mode (free world; the story is
  not limited) and reputation;
- `configs/campaigns/base/chronicle_phrases.json` defines the language
  templates of the chronicle, and `configs/dialogue/actions.json` defines the
  marker phrases of orders, threats and promises. The templates are checked by
  `campaign.content_lint`, and the file journal is enabled only with the
  `--log` flag.

What comes next is filling the vocabulary and templates, not a return to
authored scenes. Procedural ambience (`configs/systems/events.json`,
`dispatch`) remains authored in language, but not in plot.
