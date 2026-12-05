# Dialogue in natural language: a deterministic white box

> **Status:** design document. Captures the deep need, the architecture, the
> actual progress D0–D5.4, D3.2, D6.2a–d, D6.3, D6.1, D6.4 and D7.0–D7.4,
> and the staged plan up to D7.
>
> **Related documents:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md),
> [`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md),
> [`DATA_DRIVEN_CORE_PLAN.md`](../history/DATA_DRIVEN_CORE_PLAN.md),
> [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md),
> [`CONTENT_BDI_DIVISIONS_EVENTS.md`](CONTENT_BDI_DIVISIONS_EVENTS.md),
> [`DATA_DRIVEN_CORE_GAPS.md`](../history/DATA_DRIVEN_CORE_GAPS.md),
> [`CHAT_STYLES_PLAN.md`](../history/CHAT_STYLES_PLAN.md).
>
> **Date:** 2026-11-14.
>
> **Transition:** the target language surface is RiveScript, the cognitive
> core is Soar. The `campaign/cognition/` facade already provides read-only
> `understand()`/`decide()`, `UtteranceFrame` and a shadow
> `nlu_backend=shadow`; JSON is compiled into `configs/rive/`. Plan and
> metrics — [`SOAR_RIVESCRIPT_MIGRATION.md`](../history/SOAR_RIVESCRIPT_MIGRATION.md).
> Since Phase 3a the answer plan and the D6.3 disclosure are computed by Soar
> in `dialogue_backend=shadow` mode; since Phase 3b logical inference and
> proof tracing are built there as well (`inference_backend=soar`).
> Phase 4: live parsing honors `nlu_backend` (`NluBackend`); in the `rive`
> delivery RiveScript selects the trigger and captures `<star>`, the frame
> is assembled from the manifest and the lexicon, `ChartParser` parses nested
> `S` slots and serves as a fallback; `fallback_rate`, `semantic_fallback`
> and discrepancies are visible in `session.nlu.report.to_dict()`.
> Phase 4 is closed: `ConversationState.to_dict()`/`restore()` and
> `DialogueStateStore` preserve the QUD, referents, obligations and the last
> meaning per interlocutor (`dialogue.states`); Soar working memory is
> `soar_snapshots.v1` under the `soar` key (a `soar_snapshot.v1` snapshot
> per named agent). The WM snapshot is loaded into a clean agent, and an
> incompatible version is explicitly rejected in both cases.
>
> **Layer boundary (adopted 2026-11-27):** RiveScript matches the phrase
> and returns a candidate frame (`frame`, `rule`, `evidence`); Soar chooses
> the meaning, resolves ambiguity and builds the plan; Python normalizes,
> links entities, stores state and executes commands. More details in
> §4.8 of [`SOAR_RIVESCRIPT_MIGRATION.md`](../history/SOAR_RIVESCRIPT_MIGRATION.md).

---

## 0. The deep need

The player must **talk to the world's intelligent agents in natural
language**, not choose lines from a pre-written tree of options.

Five constraints are fundamental here:

1. **A fully data-driven architecture.** Dialogue, like the rest of the core,
   must be extended by editing JSON, not Python. The ontology, lexicon,
   grammar, inference rules, answer policies and synthesis constructions are
   data. Python knows only the contracts and the interpretation algorithms.
   Any extension that requires a Python edit is an architectural break,
   recorded in [`DATA_DRIVEN_CORE_GAPS.md`](../history/DATA_DRIVEN_CORE_GAPS.md)
   rather than silently worked around.
2. **No LLM and no neural networks.** No language models, embeddings,
   trained rankers or external APIs.
3. **White box.** Any answer can be decomposed into steps: phrase parsing,
   logical form, facts, inference, speech-act selection, text synthesis.
4. **Determinism.** With one world state, one dialogue state and one input,
   the answer matches bit for bit. Debugging is reproducible.
5. **Fully natural language.** The player does not write DSL queries, does
   not fill in forms and does not pick menu items. They write or speak an
   ordinary Russian sentence.

NLG (natural language generation) is not an end in itself. The deep need is
higher: **a meaningful answer to an arbitrary question within the world**.
If an answer can be assembled without "real" grammar yet remains natural,
coherent and logically grounded, that is enough. However, the "one phrase
per question" template runs into combinatorics: there are too many
contexts, goals and formulations. Therefore the target architecture still
includes compositional synthesis; it simply starts with a simplified core.

### 0.1. What exactly is forbidden and what is allowed

| Forbidden | Allowed |
|---|---|
| LLMs, transformers, embeddings | Dictionaries, morphology, grammars, unification |
| Training on a dialogue corpus | Author-written rules and lexicon in JSON |
| A "black box" with probabilities | Deterministic search with a fixed order |
| Statistical ranking of answers | Logical inference and proof tracing |
| Hidden heuristics without explanation | Explicit priority rules visible in debugging |
| Showing a formal language to the player | Free-form Russian input |

The probabilities of the game model (chance of work, strength of persuasion)
are **world data**, not language statistics. They do not govern parsing and
inference and are not spoken to the player as exact numbers: synthesis
translates metrics into a verbal level via `campaign/qualitative.py` (shared
with the interface). The exact value remains in `Answer.data`, the snapshot
and debug logs, while the text says "legitimacy is high", "integrity is low".
For collections and synthesis fields this is set by the `quality: true` flag
and the `quality` format.

### 0.2. Data-Driven as the first requirement

Dialogue mode is no exception to the rule "content is data, code is an
interpreter". Moreover, dialogue is exactly what most often tempts one to
hide content in Python: word lists, "if they asked about X" branches,
hardcoded answers. This is forbidden.

| Dialogue layer | Where it lives | What Python does |
|---|---|---|
| Ontology: types, relations, allowed links | `configs/dialogue/ontology.json` | Loads and validates |
| Lexicon: lemmas, forms, synonyms, roles | `configs/dialogue/lexicon.json` | Matches tokens |
| Grammar: constructions, features, semantics | `configs/dialogue/grammar.json` | Unifies and builds the parse |
| Inference rules: premises, heads, explanations | `configs/dialogue/rules.json` | Proves by the rules |
| Answer policies: honesty, taboos, register | `configs/dialogue/personas.json` | Selects the speech act |
| Synthesis constructions: meaning → phrase | `configs/dialogue/synthesis.json` | Assembles the surface |
| Answer plans: logical form → answer type | `configs/dialogue/plans.json` | Matches and proves the goal |
| Fallback synthesis constructions | `configs/dialogue/realization.json` | Substitutes when a plan fails |
| Styles: register profile | `configs/dialogue/styles.json` | Coordinates constructions |
| Style dimension schema | `configs/dialogue/features.json` | Validates values |
| Automatic register selection by context | `configs/dialogue/style_context.json` | Applies the rules |
| Discourse moves, connectives, anaphora | `configs/dialogue/discourse.json` | Glues moves together |
| Comparison of numeric and ordinal relations | `configs/dialogue/comparison.json` | Selects the outcome |
| Counterfactuals: whitelist, steps, constructions | `configs/dialogue/counterfactual.json` | Substitutes facts and compares inference |
| Speech acts and reactions | `configs/dialogue/social.json` | Selects the reaction |
| Dialogue state: QUD, referents, memory | `configs/dialogue/state.json` | Applies the policy |
| Bridge to the campaign and BDI | `configs/dialogue/world.json` | Takes a read-only snapshot |

Acceptance criterion for each stage:

1. A new entity type, rule, synonym, construction or style is added via JSON.
2. The dialogue linter checks links, lexicon coverage and unknown keys.
3. If a Python edit is still needed for an extension, it is formalized as an
   architectural break with an analysis and a remediation plan.
4. The "JSON-only" test: a fixture adds a new fact/rule/word/style and gets a
   working answer without changing any `.py` file.

---

## 1. The key difference: dialogue vs "choosing from options"

An FSM dialogue picks the next line from an array. Our target dialogue
**computes the content of the answer**:

```
world + agent BDI + dialogue history + player question
        │
        ▼
   phrase parsing  ──►  logical form
        │
        ▼
   check/inference in the agent's knowledge base
        │
        ▼
   answer plan (what to say, what to hide, how to explain)
        │
        ▼
   synthesis of a Russian sentence
        │
        ▼
   answer + trace
```

An FSM may remain as **bookkeeping of conversation phases** (greeting,
exchange of lines, farewell), but not as a source of content. This matters:
having a finite dialogue state does not make the system an "FSM dialogue"
if the answer is generated from facts.

---

## 2. Brainstorming: the space of paths

### 2.1. Path A. Author templates with substitution

**Idea.** For each player intent, a set of phrases with slots.

**Pros.** Cheap, predictable, easy to verify.

**Cons.** Combinatorics: the question "why does the Empire consider the
Republic outlawed if its legitimacy fell after the edict?" requires a
separate template. Suitable as a first layer and as a fallback, but not as
an architecture.

### 2.2. Path B. Semantic grammar + unification

**Idea.** A small typed grammar of Russian (chart parser) with feature
unification. The rules build the logical form directly.

**Pros.** Compositionality, parsing of new phrases, white box, determinism.

**Cons.** Morphology is needed; authoring a grammar is labor.

**Conclusion.** The main path for understanding. Start with a narrow but
extensible core of constructions.

### 2.3. Path C. Controlled natural language (CNL)

**Idea.** Allow a subset of Russian: questions, imperatives, short
statements. Everything else — a polite request to clarify.

**Conclusion.** A reasonable launch strategy: a broad lexicon but moderate
grammar with gradual expansion. A clarifying question is not a failure but
standard behavior.

### 2.4. Path D. Extraction by keywords / slots

**Pros.** Simple, fast.

**Cons.** Does not distinguish "the Empire attacks the Republic" from "the
Republic attacks the Empire". Useful as a **fallback** after a failed parse.

### 2.5. Path E. Formal dialogue with the player in a DSL

**Rejected:** violates "fully in natural language".

### 2.6. Path F. Neural or statistical parsing

**Rejected:** LLM/black box, nondeterminism.

### 2.7. Path G. Hybrid: grammar + templates + inference

**Idea.** Grammatical parsing for input, logical inference for content,
compositional synthesis for output; templates only as optimization and
fallback.

**Conclusion.** The target architecture.

---

## 3. Target architecture

### 3.1. Layers

```
┌──────────────────────────────────────────────────────────────┐
│ 1. Input: text (later — speech via external STT, not LLM)    │
├──────────────────────────────────────────────────────────────┤
│ 2. Normalization: Unicode, case, ё/е, punctuation, typos     │
├──────────────────────────────────────────────────────────────┤
│ 3. Morphology: lemma, case, number, gender, aspect, tense    │
├──────────────────────────────────────────────────────────────┤
│ 4. Syntax: chart parser over a typed grammar                 │
├──────────────────────────────────────────────────────────────┤
│ 5. Semantics: logical form + discourse referents             │
├──────────────────────────────────────────────────────────────┤
│ 6. Dialogue: state, QUD, common ground, obligations          │
├──────────────────────────────────────────────────────────────┤
│ 7. Epistemic base: world facts as seen by the agent          │
├──────────────────────────────────────────────────────────────┤
│ 8. Inference: proof / countermodel / absence of knowledge    │
├──────────────────────────────────────────────────────────────┤
│ 9. Answer planning: speech act, content, honesty             │
├──────────────────────────────────────────────────────────────┤
│ 10. Discourse: 1–3 moves, 4+ via `topics`; theme-rheme       │
├──────────────────────────────────────────────────────────────┤
│ 11. Synthesis: deep structure → surface → morphology         │
├──────────────────────────────────────────────────────────────┤
│ 12. Anaphora inside the answer: replacing repeated names     │
├──────────────────────────────────────────────────────────────┤
│ 13. Tracing: parse tree, logical form, inference             │
└──────────────────────────────────────────────────────────────┘
```

### 3.2. Knowledge representation

Two kinds of knowledge:

1. **World ontology** — types and relations.
2. **Inference rules** — explicit logical links. The format is a typed
   Datalog/Prolog-like one. The reference is **backward chaining with
   tabling** (`InferenceEngine`), with a fixed rule order. Since Phase 3b
   Soar builds the same closure with forward productions (`inference.soar`),
   while Python selects solutions in legacy order, checks shared rule
   variables and cuts cycles; `ProofStep` and `Solution` remain the same.

### 3.3. Epistemic model

The agent answers **not from the global game state but from its own model
of the world**. This is fundamental: a character may not know a fact, may
know an outdated version, may believe a falsehood, may deliberately conceal
something. Therefore the query does not go to `AutomataCampaign` directly
but to the `AgentKnowledge` adapter.

This is a special case of the invariant in `SOURCE_OF_TRUTH.md` §5 No. 15:
the objective world is not directly accessible to a character, knowledge
exists only as beliefs, and information enters them through an individual
prism of perception. `campaign/perception.py` implements this prism
(`Signal`/`Perception`/`WorldView`), and `build_knowledge(..., view=...)`
is an opt-in path in which facts are filtered by visibility and receive
provenance. Without `view` the adapter keeps the previous compatible
snapshot; F-23 was closed by the first slice in P5.

### 3.4. Logical form

Example: "Why does the Empire consider the Republic outlawed?"

```
question(
  wh = why,
  body = belief(
    subject = faction:red,
    predicate = is_outlaw,
    object = faction:blue,
    value = ?v
  )
)
```

The form is typed: `faction`, `organ`, `character`, `node`, `work`,
`asset`, `need`, `predicate`, `essence`.

### 3.5. Speech acts

Input: yes/no question, wh-question, request, order, promise, threat,
statement, complaint, greeting, farewell. Output: direct answer, partial
answer, "I don't know", clarification, refusal, evasion, lie, promise,
threat, explanation, small talk.

### 3.6. Answer planning

The planner receives the logical form, inference, epistemic status,
disclosure policy, relations with the player and politeness constraints.
And it returns a **content plan**: `answer_kernel`, `supporting_facts`,
`withheld_facts`, `stance`, `hedges`. Only after that comes synthesis.

### 3.7. Text synthesis

Three levels, each deterministic:

1. **Deep structure.** Propositions, roles, links, theme-rheme.
2. **Syntactic realization.** Russian constructions.
3. **Morphology and orthography.** Agreement, cases, forms.

Variability without nondeterminism: several constructions per meaning,
selected by a deterministic key.

### 3.8. Closed loop

```
player → parsing → dialogue state update
      → inference in the agent's model → answer plan → synthesis
      → answer to the player → (player again) ...
```

The loop **does not create world events** and does not change the campaign:
dialogue is strictly read-only. Actions only through intents, as before.

---

## 4. Morphology and lexicon

The `Morphology` interface with two implementations:

* `DictionaryMorphology` — curated lemmas and form tables
  (`configs/dialogue/synthesis.word_forms`).
* `ExternalMorphology` — an optional adapter to a dictionary analyzer
  (pymorphy3), explicitly non-neural.

The lexicon is data: `configs/dialogue/lexicon.json`. Rule: **a new name in
content must have a lexicon**, otherwise the agent can only speak about it
descriptively. The linter checks coverage.

---

## 5. Parsing: the concrete plan

### 5.1. Normalization

Unicode NFC, `ё → е` for lookup, lower case for lemmatization, tokenization,
sentence boundary detection, typo correction by dictionary.

### 5.2. Grammar

A typed grammar with features. Rules are stored in JSON and compiled into a
production system. The parser is chart/Earley with unification. Traversal
order is fixed, the result is deterministic.

### 5.3. Ambiguity

All parses are kept; one is chosen by explicit preference rules:

1. more linked entities from the current dialogue;
2. a more specific construction;
3. a shorter tree;
4. lexicographic order of rules (the last criterion).

### 5.4. Unknown input

If parsing fails: partial parse, entity extraction, clarification, and after
two failures — a hint with examples of valid questions. A natural question
without a parse (there is a question word or `?`) immediately gets a hint
from `fallback.json.texts.help`; "I don't know" remains reserved for an
honest absence of data, not for an incomprehensible phrase.

### 5.5. Ellipsis and the topic of conversation

`state.json.focus` sets which entity becomes the topic of an incomplete
line: allowed types, excluded nodes (`concept:answer`), the salience
threshold and the lifetime of a mention. Referents with higher weight win;
on a tie, more recent ones. A fallback rule can enable `use_focus` so that
"And who is the leader?" takes the faction from the previous move, or set
`default_target` for a question without a topic. Fragments of `state.json`
still govern the logical form of the QUD; new types of ellipsis are added
by a data rule, not by a Python branch.

---

## 6. Inference and explanations

### 6.1. Answer types

| Type | Mechanism |
|---|---|
| Yes/no | proof or countermodel |
| Fact | a direct fact from BDI/assets |
| List | a query with projection |
| Cause | proof tracing |
| Comparison | `comparison.json` |
| Counterfactual | `counterfactual.json` + `CounterfactualEngine` |
| Ignorance | absence of the fact in the agent's model |
| Evasion | disclosure policy |

### 6.2. "Why" without magic

The answer to "why" is a **path in the proof graph**. The planner selects
the 1–3 closest and most relevant premises (`max_premises` in the plan,
default 1). Relevance is a deterministic function: directness of the link,
freshness, mention in the question, source rank.

For a question about war, priority goes to the inferred `war_reason`: the
rule `war_reason_legitimacy` gives the cause "dispute over legality" with
the trace `at_war_with`. Only if inference produced no cause does the answer
list the speaker's beliefs and intentions. A free formulation ("What is the
war about?") goes through `war_reason_fallback` but uses the same inference,
not a separate list of guesses.

### 6.3. Comparisons (D3.1, closed)

Comparison of two values of one relation — numeric or ordinal. Data in
`configs/dialogue/comparison.json`:

- `relation` — which relation to compare (`asset`);
- `subject_arg`/`key_arg`/`value_arg` — which argument positions;
- `key_prefix` — prefix of the key lexeme stripped before unification;
- `scale` — an optional ordered scale from a low value to a high one
  (`["низкая", "средняя", "высокая"]`); case does not matter, a value
  outside the scale is considered unknown;
- `greater`/`less`/`equal`/`unknown_left`/`unknown_right`/
  `both_unknown` — synthesis constructions for the outcome.

No `if a > b` in the code: the `_answer_comparison` handler reads values via
`InferenceEngine.first`, converts them to numbers or to `scale` ranks and
passes the construction to the realizer. Comparison is numeric inside, but
the answer phrases the relation in words. This covers non-numeric
assessments such as persuasion strength or reputation without new code.

### 6.4. Counterfactuals (D3.2, mechanism and end-to-end scenario closed)

"What if …?" / "What if … would …?" / "What would have happened if …?" —
not a full simulation but a **countermodel**: temporarily remove a fact,
recompute inference, compare.

- **Input.** `s_counterfactual`, `s_counterfactual_short`,
  `s_counterfactual_neg`, `s_counterfactual_consequent[_would]` and
  `s_counterfactual_past[_consequent]` in `grammar.json`; the lexemes
  `concept:if` (`COND`), `part:would` (`PART`), `concept:then` (`TO`).
  Semantics — `kind: counterfactual`, `antecedent` (the body) and, if there
  is "…, then …", `consequent`.
- **Engine.** `CounterfactualEngine.with_facts(remove, add)` builds a new
  `AgentKnowledge` without mutations. The relation whitelist is
  `counterfactual.json: relations`. Inference rules are not substituted.
  If the session has an `InferenceBackend`, the base and the countermodel
  are computed in the same mode (`legacy|shadow|soar`) via `for_knowledge`;
  without a backend — by `InferenceEngine` directly.
- **Comparison.** `compare(relation, args, remove, add)` proves the goal in
  the base and in the countermodel. The outcome: `changed` / `unchanged` /
  `unknown`. `_differences` walks the base top-down and returns the **first
  diverging step**; if one side is not proved — the head of the proved
  branch. The limit is `max_steps`.
- **Synthesis.** Constructions `cf_changed` / `cf_unchanged` /
  `cf_unknown` in `synthesis.json`. Outcome → construction — from
  `counterfactual.json: outcomes`. For `changed` there is
  `outcomes_with_reasons` → `cf_changed_reason`: the cause is assembled
  from `differences` by the same synthesis rules as a regular answer, so
  separate templates per relation are not needed. If the cause cannot be
  named, the previous `cf_changed` remains.
- **Plans.** `cf_explain` (direct NP object), `cf_explain_with`
  (PP object: "is at war with …") and `cf_explain_yesno` (`have → has_organ`).
- **D6.2c.** `world.predicate_relations` resolves the parse predicate into a
  world relation; for derived relations (`believe → considers_outlaw`)
  `remove` points to the original `belief` fact.
- **D6.2b.** `consequent` becomes the comparison goal; the antecedent
  remains the fact substitution.

**Boundaries of D3.2.** Recompute 1–2 steps, facts only, no side effects,
no campaign changes. End-to-end scenarios are reachable: `believe`, `have`
and `fight` give `changed`. Causes in the text ("would have changed
because …") are implemented via `differences` and `cf_changed_reason`; only
whitelist expansion under P8/P9 is open. Tests —
`tests/test_d3_counterfactual.py`.

---

## 7. Personality, honesty, relations

The agent is not an information desk. Personality data set: register,
disclosure policy, taboo topics, attitude to the player, the goal of the
conversation.

Example:

```json
{
  "id": "abwehr_chief",
  "register": "military",
  "disclosure": {
    "default": "partial",
    "on_topic": {
      "military_plans": "withhold",
      "enemy_losses": "evasive"
    }
  },
  "taboo": ["personal_orders"],
  "address": "ваше величество"
}
```

`lie_probability` is not language statistics but a character parameter. A
lie is deterministic: given a seed and a policy, a specific false
proposition is chosen from the allowed ones, and the trace shows that it is
a lie. Policies and their outcomes are defined in
`configs/dialogue/disclosure.json`; the persona selects a policy via
`disclosure.default` and `disclosure.on_topic`, and the lie probability via
`lie_probability`.

---

### 7.1. Relation to RL and the symbolic model

| Layer | What it does | What it does not do |
|---|---|---|
| RL / policy | Chooses the social strategy | Does not choose facts and does not write text |
| Symbolic model | Stores ontology, beliefs, rules, history | Does not "learn" from dialogues |
| Dialogue planner | Builds the content plan | Does not add facts |
| Discourse layer | Assembles 1–3 moves (4+ via `topics`) and connectives | Does not add facts |
| Realizer | Synthesizes a Russian sentence | Does not change the logical form |

The policy may be tabular (Q-table) or a deterministic utility function
over symbolic features. There is no hidden neural network at runtime.

---

## 8. Determinism and debugging

### 8.1. Determinism rules

1. No `set` in traversal order; only sorted lists.
2. No timestamps or `id()` in the result.
3. One seed per campaign; dialogue uses a separate `dialogue_rng` stream.
4. A fixed order of rules, facts and constructions.
5. Inference depth and chart size limits are constants in JSON.
6. On timeout/limit — not a random answer but a clarification.

### 8.2. Dialogue debugging tool

There is no separate `--debug-dialogue` flag. Dialogue is launched by the
`campaign.dialogue.repl` REPL; the `--debug` flag prints the source, plan,
frame and proof lines:

```bash
venv/bin/python -m campaign.dialogue.repl --debug \
  --ask "Почему Империя считает Республику незаконной?"
```

For each line, the answer is printed, then service lines:

```
Причина: Лидер фракции считает цель незаконной, друг.
[источник] parser
[план] belief_why
[форма] {"body": {...}, "kind": "question", "wh": "why"}
[вывод] considers_outlaw(faction:red, faction:blue) [belief_outlaw]
[вывод]   speaks_for(char_red_001, faction:red) [факт]
```

The `--json` flag instead prints a machine-readable object (`input`,
`kind`, `text`, `plan`, `source`, `proof`, `sem`). Any step can be run
separately: `parse("...")`, `infer(form, agent)`,
`plan(form, proof, persona)`, `render_moves(moves)`.

---

## 9. Testing

| Test | What it checks |
|---|---|
| Golden parse | Phrase → expected tree and logical form |
| Paraphrase set | 5–10 formulations of one question give one form |
| Round-trip | Synthesis → re-parsing gives the same proposition |
| Truthfulness | The answer does not contradict the agent's BDI |
| Non-hallucination | Every name/number in the answer is in the KB or the lexicon |
| Determinism | Two runs with one seed give an identical transcript |
| Unknown input | Garbage → clarification, without an exception |
| Coverage | Every work/organ/predicate has a lexicon |
| Performance | An answer within the time budget on weak hardware |
| Read-only | Dialogue does not change the campaign snapshot |
| Anaphora | The name is not repeated in the glued answer |
| Ellipsis / focus | "And who is the leader?" and "And why?" take the topic from `state.focus` and the QUD, not from their own faction |
| Unknown input | Garbage → clarification, without an exception; a natural question without a parse → a hint, not "I don't know" |
| Paragraph order | `topics: [...]` sets the order of 4+ moves; a partial list falls back to `moves` |
| Style context | Automatic register selection by context |
| Comparison | Outcomes greater/less/equal/unknown |
| Counterfactual | Outcomes changed/unchanged/unknown, whitelist, read-only; `tests/test_d3_counterfactual.py` |
| Negation (D6.2a) | `negated: true`, swap of `remove`/`add`; tests in `test_d3_counterfactual.py` |
| Consequent (D6.2b) | "…, then …" sets the comparison goal; the antecedent is the fact substitution |
| Predicate map (D6.2c) | `world.predicate_relations`; derived relations change through the original fact |

Separately — the **no-DSL invariant**: the UI has no "predicate",
"subject", "object" fields; only a text line.

---

## 10. Current status

All phases D0–D7 are closed: contracts and lexicon, read-only questions,
compositional synthesis, QUD and memory, explanations and counterfactuals,
speech acts, styles and discourse, disclosure and lies, goals and the
bridge to actions, text RPG D7.0–D7.4. The detailed history of the steps
and the old formulations are in
[`history/DIALOGUE_NLG_PHASES.md`](../history/DIALOGUE_NLG_PHASES.md).

Only coverage and quality tasks remain open, not new architecture phases:
a paraphrase corpus, parse completeness, counterfactual text with
`differences`. The ellipsis topic, `war_reason` from inference and an honest
hint instead of "I don't know" for an unparsed natural question are already
closed. Open items are tracked in [`TODO.md`](TODO.md).

## 11. Style layer (registers)

Style is the register profile of the realizer, not string post-processing.
Data: `configs/dialogue/styles.json` (schema 4, 8 styles),
`configs/dialogue/features.json` (dimensions),
`configs/dialogue/style_context.json` (automatic selection).

Architecture details, the diagnosis of the rejected first approach and the
progress of D5.1–D5.4 and D3.2 are in
[`CHAT_STYLES_PLAN.md`](../history/CHAT_STYLES_PLAN.md).

---

## 12. Risks and measures

| Risk | Measure |
|---|---|
| The grammar grows and becomes unmaintainable | Typed rules, modularity, paraphrase tests |
| Combinatorial explosion of parsing | Chart limits, beam by rules, timeout → clarification |
| Morphology does not cover names | `pymorphy3` + `synthesis.word_forms`, link linter |
| Answers sound templated | Register realizer + discourse layer (D5.1–D5.4) |
| `mode: clause` produces a grammatical mismatch if `because` is a standalone sentence | `lowercase_glue` and `reason_in_text`: the cause is either in the answer text or in a separate move with a lowercase connective |
| Connective anti-repetition may pick an unexpected register | `avoid_recent` is limited to N moves, the linter checks |
| Anaphora replaces the name in an unexpected place | Case-insensitive comparison, only in move 2+, only in `kinds`, only `types` |
| A new domain requires a Python edit | `world.adapter`, constructions and fields in JSON, a test for the new domain |
| The agent "knows" more than it should | epistemic adapter, ignorance tests |
| A lie looks like an error | the trace marks a lie, policy tests (D6.3) |
| Dialogue changes the world unnoticed | read-only by default, a separate bridge for actions |
| Nondeterminism due to dictionary order | sorting, golden snapshot tests |
| The player writes outside the domain | clarification + hint, without a crash |
| Style degenerates into a template | ban on `frames`/`prefix`/`suffix`, register profile, `coverage.py` |
| A counterfactual substitutes inference rules, not just facts | relation whitelist in `counterfactual.json`, `with_facts` filters by it, rules are untouched |
| A counterfactual changes the campaign | `AgentKnowledge` is immutable; `with_facts` creates a copy, the campaign is unaffected; read-only test |
| A counterfactual explains noisily | `_differences` returns the first diverging step top-down, limited by `max_steps` |

---

## 13. What counts as success

1. The player asks a question in their own words, without choosing an option.
2. The answer follows from facts and rules.
3. A "why" question has an explainable chain.
4. Different agents answer differently due to their knowledge and personality.
5. Everything is reproducible and debuggable without neural networks.
6. A new fact/work/organ/style in JSON extends the vocabulary and the
   answers without rewriting the dialogue engine.

---

## 14. Open questions

1. **Domain boundaries.** A broad lexicon, but substantive answers — only
   about the game world.
2. **Morphological analyzer.** `pymorphy3` as a deterministic dictionary of
   forms.
3. **Relation to RL.** The policy chooses a social strategy via a
   deterministic utility function over symbolic features.
4. **Actions through dialogue.** Only an intent; the effect goes through the
   regular work pipeline.
5. **Dialogue memory.** A bounded window + a summary in the BDI, schema
   migration.
6. **Naturalness assessment.** Subjective but checkable: a paraphrase
   corpus, blind comparison with templates, absence of repetitions.
7. **D5.4 (a paragraph of 4+ moves).** Closed: `topics: [...]` is
   implemented and covered by tests; the production pattern
   `explanation_detailed` is enabled by the request "More details" or the
   clarification "Why?" (`detail: true`) and does not intercept a regular
   explanation.
8. **D6.2d (grammar).** D6.2a–c are closed: negation, the "then" clause
   and `predicate_relations`. D6.2d is closed: `conditional`,
   `concessive` ("although", "despite"), `report` (indirect and direct
   speech), a deterministic beam via `parsing.json` and a starting
   paraphrase corpus.
9. **D6.3 (disclosure policy and lies).** Closed: policies in
   `disclosure.json`, `lie_probability` on the persona, a deterministic
   SHA-256 roll and truth tracing in `Answer.data`. Since Phase 3a the
   answer plan and the disclosure outcome are chosen by Soar
   (`configs/soar/pragmatics.soar`) in `dialogue_backend=shadow` mode: the
   answer remains legacy, discrepancies are written to the
   `DialoguePragmatics` report, texts and synthesis remain in Python.
   Since Phase 3b logical inference and proof tracing are built by forward
   chaining in Soar (`configs/soar/inference.soar`, `SoarInference`); the
   delivery enables `inference_backend=soar`, and answers, decision order
   and `ProofStep` match `InferenceEngine`.
10. **D3.2 in the answer text.** Closed: `cf_changed_reason` assembles the
    cause from `differences` via `outcomes_with_reasons`, and if no cause
    exists `cf_changed` remains. End-to-end counterfactuals after D6.2c are
    reachable and give `changed`; only the relation whitelist is open.

---

## 15. Final recommendation

Take the hybrid path **G**:

* parsing — a typed grammar with unification;
* content — logical inference over the agent's epistemic model;
* explanations — proof tracing;
* synthesis — compositional constructions with morphology and a register
  profile; `realization.json` — fallback only;
* discourse layer — 1–3 moves, 4+ via `topics`, connectives, theme-rheme,
  anaphora;
* counterfactuals — `CounterfactualEngine` on a copy of `AgentKnowledge`,
  a relation whitelist, no campaign changes;
* determinism and debugging — mandatory contracts.

D0–D5.4, D6.1, D3.2, D6.2d, D6.3, D6.4 and D7.0–D7.4 are closed; the text
RPG has received speech actions, movement, time and scene description
through the bridge. Next — further expansion of the paraphrase corpus and
domain aliases with data.
