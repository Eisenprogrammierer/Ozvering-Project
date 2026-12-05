# Commonsense facts

A small base of flat "subject — relation — object" facts. It serves as a
hint for dialogue and the world: to recognize a speech act or conversation
mode, understand the cause of an emotion or the purpose of an object. This
is **not world canon** and not a replacement for the dialogue ontology,
`configs/dialogue/` and `campaign/dialogue/`.

## Provenance

`raw/` holds the source dumps distilled from
`mistralai/Mistral-7B-Instruct-v0.3` and accepted without manual review.
The loader does not read them; they are kept for provenance only.

The top-level `*.jsonl` files are the curated layer:

- English lines and junk taxonomies from the sources were discarded;
- duplicate and self-referential facts were removed;
- speech acts were reduced to the project vocabulary: `apology`,
  `beg_pardon`, `bless`, `command`, `confess`, `console`, `flirt`, `oath`,
  `offer`, `promise`, `propose`, `threat`, plus the general `request`,
  `question`, `statement`, `agreement`, `refusal`, `greeting`, `farewell`,
  `thanks`, `suggestion`, `warning`, `invitation`, `condolence`,
  `compliment`, `insult`, `denial`;
- conversation modes: `argument`, `consolation`, `flirtation`, `insult`,
  `poetry`, `quarrel`; the mapping from mode to response style is defined
  by `schema.json.style_hints` (`argument → official`,
  `consolation → friendly`, `flirtation/poetry → romantic`,
  `insult/quarrel → hostile`);
- `mode_markers.jsonl` was expanded with actual word forms, not just mode
  names — "flirting", "sympathizing", "fool", "quarreling", "arguments",
  "poem", and the like — so the hint fires on ordinary lines;
- facts were supplemented by hand: causal links between social actions,
  properties and purposes of world objects.

## Format

One line per fact:

```json
{"s": "sorry", "r": "IsA", "o": "apology", "weight": 0.9,
 "lang": "en", "origin": "curated", "source": "author"}
```

Fields:

| Field | Meaning |
|---|---|
| `s` | subject, phrase, cause |
| `r` | relation from `schema.json.relations` |
| `o` | object, act, mode or consequence |
| `weight` | confidence `0..1` |
| `lang` | language, currently `en` |
| `origin` | `curated` (reviewed) or `llm` (raw) |
| `source` | `author` or `seed` |

Files:

| File | Contents |
|---|---|
| `speech_acts.jsonl` | phrase → speech act (`IsA`) |
| `mode_markers.jsonl` | marker → conversation mode (`UsedIn`) |
| `social_causes.jsonl` | cause → emotion/result (`Causes`, `ResultsIn`, `Prevents`, `Reduces`, `Increases`, `UsedFor`) |
| `entities.jsonl` | object → class/property/purpose (`IsA`, `HasProperty`, `UsedFor`) |

Important: `schema.json` defines the allowed relations, acts, modes, style
hints and per-file rules. A new file, relation or "mode → style" pair is
added by editing the schema, not Python code.

## Checking and queries

```bash
python -m campaign.commonsense --check
python -m campaign.commonsense --stats
python -m campaign.commonsense "Forgive me, I was wrong"
```

`--check` validates JSON, weight, language, origin, relation, duplicates,
self-references, required files and `style_hints` references to known
modes. A data error is loud, as in `campaign.content_lint`.

`classify("…")` returns a `Reading` with acts, modes, styles and the
evidence behind them. In the D7.0 console the same hint is available via
`/смысл <phrase>` (or `/sense`): it changes nothing in the world and only
shows what the facts say about the phrase. The paraphrase corpus
`configs/dialogue/paraphrases.json` marks entries that grew out of this
base with the field `"source": "commonsense"`.

## Boundaries

- Matching is surface-level: a phrase is searched for as a separate word or
  expression. Word forms must be added to the data (`love`, `of love`,
  `with love`) rather than relying on a stemmer.
- Weights are not calibrated against the game: they are hint priority, not
  probability.
- The set is wired into dialogue as a hint, a source for the paraphrase
  corpus and a runtime style hook: `classify` does not participate in
  canonical parsing and does not override a character's reply.
  `style_hints` are applied to the line — including one that was not
  parsed: the tone of a clarification ("I didn't catch that") adapts to
  the mode, but the content and kind of reply do not change. The hint
  fires when the marker weight is at least `hint_min_weight` and
  `hint_priority` in `style_context.json` is higher than the priority of
  the matched rules; an explicit player style always wins.
