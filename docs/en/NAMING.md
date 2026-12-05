# NAMING.md — natural names of automata and character names

> **Status.** A pure Python layer without pygame. It reads declarative configs from
> [`configs/naming/`](../../configs/naming), builds names by Russian morphological
> rules, and also generates real and fantasy character names. In English mode the
> name pools and labels come from `configs/en/naming/`, but the morphological
> lexicon stays Russian. The schema of the `automata/` editor does not change.
> The [`naming/`](../../naming) package can be used separately from the UI and
> from the organization runtime.

## 1. Why a separate layer

Automaton names should be neither hardcoded strings nor a simple concatenation of
`<label> — <need>`. At the same time the automata editor stays structural: it is
not obliged to know about needs, themes and cases.

Therefore three independent levels were introduced:

1. **structure** — states, transitions, initial/final nodes (`automata/`);
2. **functional profile** — automaton class, need, level and thematic word pools
   (`configs/naming/classes/`);
3. **language** — morphology, agreement, length distribution and seed (`naming/`).

`organizations.generator` uses the naming layer by default, while
`build_automaton(analysis, name=...)` remains an explicit override.

## 2. Config structure

```text
configs/naming/
├── lexicon.json              # dictionary: nouns, adjectives, phrases
├── people.json               # real cultures and fantasy name themes
├── policies.json             # name rules per campaign faction
├── classes/
│   ├── order.json            # security, coercion, law
│   ├── meaning.json          # meaning, ritual, authority
│   ├── provision.json        # supply, production, logistics
│   ├── status.json           # ranks, prestige, access
│   ├── knowledge.json        # knowledge, training, mastery
│   ├── care.json             # care, healing, community
│   └── exchange.json         # exchange, market, contract
└── interactions/
    ├── coercion.json         # coercion
    ├── exchange.json         # exchange
    ├── instruction.json      # instruction
    ├── care.json             # care
    ├── ritual.json           # ritual
    ├── recruitment.json      # recruitment
    ├── reconnaissance.json   # reconnaissance
    └── negotiation.json      # negotiation
```

`configs/classes/*.json` are the old game classes; they are **not** reused as a
taxonomy of names. The new taxonomy lives only in `configs/naming/`.

## 3. Classes: function + need + level

An automaton class is not a rigid archetype but a **functional mode**:

| Class | What it produces | Theme examples |
|---|---|---|
| `order` | security, coercion, law | military, police, civil, elite, sanitary |
| `meaning` | meaning, ritual, authority | temple, mystery, charity, order |
| `provision` | food, supply, repair | harvest, logistics, production, trade |
| `status` | ranks, prestige, access | gang, noble, elite, court |
| `knowledge` | knowledge, training, mastery | academy, archive, craft, school |
| `care` | care, healing, shelter, community | heal, community, family, shelter |
| `exchange` | exchange, market, contract | market, guild, bank, logistics |

The class profile defines:

```json
{
  "class": "order",
  "default_theme": "civil",
  "need_themes": {"fear": "military", "health": "sanitary"},
  "base": {"heads": [], "adjectives": [], "dependents": [],
           "dependent_adjectives": [], "extensions": []},
  "themes": {"military": {"heads": [], "...": []}},
  "levels": {"1": {"heads": [], "adjectives": []}},
  "ontology": {"inputs": [], "outputs": [], "states": [],
               "handlers": [], "surrounding": []}
}
```

The core of the name is **theme + level**. The theme is selected by
`need_themes[need]` (or `default_theme`), the level is limited to the range
`1..3+`. The head is taken from the thematic pool so that the need is not diluted by
a broad base; the level adds adjectives, dependent groups and phrases. That is why
fear in `order` yields military/police vocabulary, while hunger in `provision`
yields harvest, warehouse and convoy. `base` remains a shared layer for extensions
and rare fallback words.

### 3.1 Class ontology

The ontology describes not only the name but the internal structure of the
automaton:

* `inputs` — what the automaton accepts (raw material, signal, request, question);
* `outputs` — what it gives (good, service, report, order);
* `states` — typical phases (procurement, alarm, training, recovery);
* `handlers` — handlers: `nested_automaton` (a nested automaton) or `scheme` (a
  non-automaton scheme: regulation, route, recipe, triage);
* `surrounding` — surrounding automata and the environment that influence
  behaviour.

Each element contains `label`, `kind` and `keywords`. This is a declarative ontology
for future content, not an extension of the editor schema.

## 4. Name grammar

The base formula:

```text
[adjectives] head noun [genitive groups] [ready phrase]
```

Examples:

```text
Карательный военный секретариат
Бригада столичного периметра
Госпиталь старческого здоровья
Союз услуги и сделки
Библиотека памяти в поисках истины
```

Constraints:

* no more than **two** adjectives before the head;
* no more than **two** genitive groups joined by `и`;
* one ready extension phrase;
* a hard ceiling of **10 words**;
* tautologies with a shared root are forbidden (`резервный резерв`, `складской
  склад`);
* adjectives agree with the head in gender, number and animacy;
* case forms are built for all six cases.

### 4.1 Length distribution

The length is chosen from a truncated discrete logistic distribution
(`naming/distribution.py`):

* `MIN_WORDS = 1`, `MAX_WORDS = 10`;
* the mode is **2 words**;
* `P(≥ 6 words) ≈ 0.0062`, so long names are rare but possible;
* anything that would exceed 10 words is redistributed within the allowed range.

The distribution does not "fit" the grammar: the generator first picks the exact
number of words, then selects a recipe with the same number of slots. If there are
not enough slots for a rare length, the nearest allowed recipe is taken.

### 4.2 Morphology

`naming/morphology.py` supports:

* nouns of masculine, feminine, neuter gender and pluralia tantum;
* animacy (the accusative case coincides with the genitive);
* adjectives with a hard, soft, stressed, velar and sibilant stem;
* explicit exceptions via `forms`;
* ready phrases with their own case forms.

The lexicon stores only reference forms. For example:

```json
"blagoy": {"kind": "adj", "nom": "благой"},
"gruppa": {"kind": "noun", "nom": "группа", "gen": "группы",
           "gender": "f"},
"po_pravu_silnogo": {"kind": "phrase", "nom": "по праву сильного",
                     "forms": {"gen": "по праву сильного"}}
```

## 5. Interaction types: the quintuple

An interaction type is a semantic template, not a pair of classes. Its config
contains a **quintuple**:

1. `recipient_input` — what the recipient perceives;
2. `sender_output` — what the sender transmits;
3. `handlers` — handlers of **both** sides;
4. `states` — states of **both** sides;
5. `surrounding_influence` — the influence of surrounding automata and the
   environment.

Schema:

```json
{
  "type": "coercion",
  "label": "Принуждение",
  "quintuple": {
    "recipient_input": {"label": "сигнал требования", "kind": "signal",
                        "keywords": ["приказ", "угроза", "..."]},
    "sender_output": {"label": "принуждающее воздействие", "kind": "action",
                      "keywords": ["давление", "арест", "..."]},
    "handlers": {
      "sender": [
        {"label": "отряд принуждения", "kind": "nested_automaton",
         "keywords": ["приказ", "сила", "..."]},
        {"label": "схема санкций", "kind": "scheme",
         "keywords": ["норма", "мера", "..."]}
      ],
      "recipient": [
        {"label": "узел сопротивления", "kind": "nested_automaton",
         "keywords": ["баррикада", "воля", "..."]},
        {"label": "схема подчинения", "kind": "scheme",
         "keywords": ["приказ", "покорность", "..."]}
      ]
    },
    "states": {
      "sender": [{"label": "готовность", "kind": "state",
                  "keywords": ["сила", "решение", "..."]}],
      "recipient": [{"label": "сопротивление", "kind": "state",
                     "keywords": ["воля", "страх", "..."]}]
    },
    "surrounding_influence": {
      "label": "влияние окружающих автоматов",
      "sources": [
        {"label": "власть", "kind": "actor",
         "keywords": ["закон", "приказ", "..."]}
      ]
    }
  },
  "naming": {
    "heads": ["prinuzhdenie", "davlenie", "ultimatum"],
    "adjectives": ["zhestkiy", "preventivnyy"],
    "dependents": ["soprotivlenie", "pokornost"],
    "dependent_adjectives": ["zhestkiy", "surovy"],
    "extensions": ["po_pravu_silnogo"]
  }
}
```

Eight ready types: `coercion`, `exchange`, `instruction`, `care`, `ritual`,
`recruitment`, `reconnaissance`, `negotiation`. The `naming` pool builds the name
of a type by the same grammar as the name of an automaton.

## 6. API

```python
from naming import NameGenerator, NamingCatalog

catalog = NamingCatalog.load()
generator = NameGenerator(catalog, seed=7)

result = generator.automaton_name("order", need="fear", level=3, seed=7)
print(result.text)          # name in the nominative case
print(result.gen)           # genitive case
print(result.render("dat")) # any case
print(result.words, result.theme, result.parts)

interaction = generator.interaction_name("coercion", seed=7)
print(interaction.text)
```

`NameResult` contains `text`, `forms`, `parts`, `seed`, `mode`, `need`, `level`,
`theme`. `parts` keeps the chosen `head`, adjectives, dependent groups and phrase —
this is convenient for debugging and tests.

Quick-access functions:

```python
from naming import automaton_name, interaction_name

automaton_name("care", need="health", level=2, seed=3)
interaction_name("ritual", seed=3)
```

### 6.1 Determinism

The same `(mode, need, level, theme, seed)` yield the same name.
`generate_many(..., count=N, seed=S)` uses a single RNG stream, so it produces a
reproducible sequence without repetitions.

`organizations.generator` by default computes the seed from the analysis itself
(`analysis.to_dict()` without `assessments`, SHA-256). This means:

* the same analysis always yields the same name;
* different organizations with different needs/scale get different names;
* an explicit `seed=` overrides the computed seed, and `name=` overrides the whole
  name.

### 6.2 Character names

People's names are moved into `naming/people.py`, and the data into
`configs/naming/people.json` and `configs/naming/policies.json`. This is a separate
layer: it does not change the seven automaton classes, the eight interaction types
or their ontologies. `people.json` contains 21 real cultures (Russian, Germanic,
Nordic, English, French, Italian, Iberian, Greek, Arabic, Persian, Turkic, Hebrew,
Indian, Chinese, Japanese, Korean, Mesoamerican, Swahili, Yoruba, Polynesian,
Celtic) and 19 fantasy themes (high and dark elves, dwarves, orcs, halflings, fae,
dragonkin, tieflings, undead, celestials, shadow folk, frost folk, sea folk, sand
nomads, rune folk, steampunk, cyberpunk, cosmic, wood elves).

Gender is chosen strictly: a male character is given a name only from the
`given.m` pool, a female one only from `given.f`. There is no shared fallback pool
anymore: if a culture has no names or family names for the requested gender,
`PersonCulture.given_for()` and `PersonCulture.family_for()` raise `PeopleError`.
If the gender is not set, the generator chooses `m` or `f` itself and records the
choice in `PersonName.gender`.

```python
from naming import PersonNameGenerator

generator = PersonNameGenerator(seed=7)

real = generator.real(culture="russian", gender="f", seed=11)
print(real.full)       # Евдокия Комарова (example for seed=11)
print(real.culture)    # russian
print(real.gender)     # f

fantasy = generator.fantasy(theme="cyberpunk", seed=11)
print(fantasy.full)    # a name from the cyberpunk pool
print(fantasy.theme)   # cyberpunk

mixed = generator.generate_many(count=12, seed=11)
```

`PersonName` contains `given`, `family`, `full`/`text`, `short`, `style`
(`real`/`fantasy`/`epithet`), `culture`, `theme`, `gender`, `epithet` and `seed`.
`PersonCatalog` provides `culture_ids()`, `theme_ids()`, `culture(id)` and
`theme(id)`. Real profiles may define different family-name forms for the genders
and the "family — given" order (Chinese, Japanese, Korean traditions). Fantasy
profiles use their own pools of names and nicknames, as well as `patterns`
templates.

#### Name policies per faction

`configs/naming/policies.json` ties a faction or storyline to generation rules. The
keys `faction_*` and `*_campaign` are resolved through `aliases`;
`PersonPolicyCatalog.resolve(key)` returns a `NamingPolicy` or `None`.

| Policy | Keys | Rules |
|---|---|---|
| `empire` | `faction_empire`, `empire_campaign` | European cultures only; Germanic has weight `8`, the others `0.8–1.2`; fantasy themes and epithets are forbidden |
| `republic` | `faction_republic`, `republic_campaign` | any real cultures; fantasy themes are kept but with a small weight (`0.2`), so most names are ordinary and fantasy is rare; templates with `{epithet}` are filtered out |
| `cult` | `faction_cult`, `cult_campaign` | `epithets` mode: no personal names, only neutral religious nicknames; `given` and `family` are empty, `style = "epithet"` |
| `corporation` | `faction_corporation`, `corporation_campaign` | like the republic in banning nicknames, but fantasy themes keep their full weight — the planet remains a place of mixed cultures |

```python
empire = generator.generate(policy="faction_empire", gender="m", seed=11)
cult = generator.generate_many(12, policy="cult_campaign", seed=11)
print(empire.full, empire.culture)
print([item.full for item in cult])
```

`generate()` and `generate_many()` accept `policy=` together with `gender=` and
`seed=`. An unknown policy raises `PeopleError` rather than silently falling back to
the mixed pool. `PersonNameGenerator.policy(key)` returns a policy without raising
if the key is not found; presets use this for templates without a policy.

`CampaignPresetGenerator` passes each faction's `faction_id` to the generator, so
leaders and all campaign participants receive names according to their faction's
rules. `IdentityEditorScreen` takes `faction_id` or `storyline_id`, the "Random
name" button accounts for the selected gender, and "Random identity" first chooses
the gender, then the name. `campaign.preset._make_character()` stores `gender` and
the full `name_data`, so the gender of the name is available to the codec and to
saves.

Names are returned as a ready string in the nominative case: the layer does not
perform Russian morphology on names and does not substitute cases. This is enough
for event texts; template authors choose neutral wording.

Quick-access function:

```python
from naming import person_name

person_name(culture="japanese", seed=3)
person_name(theme="undead", gender="f", seed=3)
person_name(policy="faction_empire", gender="m", seed=3)
```

## 7. CLI

```bash
python3 -m naming --list
python3 -m naming --mode order --need fear --level 3 --count 5 --seed 7
python3 -m naming --interaction coercion --count 5 --seed 7
python3 -m naming --mode order --ontology
python3 -m naming --mode care --need health --level 2 --json

python3 -m naming --person --count 5 --seed 7
python3 -m naming --person --culture russian --gender f --count 3 --seed 7
python3 -m naming --person --fantasy high_elf --count 3 --seed 7
python3 -m naming --list-people
```

`--list` shows the classes, interaction types, real cultures and fantasy themes.
`--list-people` prints only the list of cultures and themes. `--person` enables the
name generator; `--culture` and `--fantasy` are mutually exclusive. `--ontology`
prints the class ontology as JSON. `--json` prints an array of
`NameResult.as_dict()` or `PersonName.as_dict()`.

## 8. Integration with organizations

`organizations.generator.build_automaton(analysis, name=None, seed=None)`:

* if `name` is given — it is used as is;
* otherwise the name is built from `analysis.top_mode`, `analysis.priority_need`
  and `analysis.level`;
* if the naming config is unavailable or the class is not found, the old title
  `<Label> — <need>` is used as a safe fallback.

CLI:

```bash
python3 -m organizations
python3 -m organizations --name-seed 7
python3 -m organizations --write --name-seed 7
```

`--name-seed` fixes the names for reproducible output or tests.

## 9. How to extend

1. Add a word to `configs/naming/lexicon.json` with its reference forms.
2. Add the ID to the theme or level of the needed class (`base` — for shared
   extensions and fallback words).
3. For a new class, create `configs/naming/classes/<id>.json` with `base`,
   `themes`, `levels` and a full `ontology`.
4. For a new interaction type, create
   `configs/naming/interactions/<id>.json` with a full quintuple and `naming`.
5. For a new culture, add a profile to `people.json.cultures`; for a new fantasy
   theme — to `people.json.fantasy_themes`. The profile needs `given` for both
   genders, `patterns` with `{given}` and, if a template uses `{family}`, a `family`
   pool for both genders.
6. For a new faction, add a policy to `policies.json.policies` and the
   `faction_*`/`*_campaign` aliases to `policies.json.aliases`. The `cultures` mode
   uses the weights of cultures and themes, the `epithets` mode — only the
   `epithets` list and templates with `{epithet}`.
7. Run `python3 -m naming --list` and
   `pytest -q tests/test_naming.py tests/test_people.py
   tests/test_lore_characters.py`.

The catalog validates references to the lexicon, word types, required levels, the
completeness of the ontology and the quintuple. A configuration error is a
`NamingError` indicating the key and the word.

## 10. Boundaries

* This is a generator of **names**, not a simulation of meaning. It does not check
  how appropriate the chosen adjective is for a particular head; thematic pools
  reduce but do not eliminate strange combinations.
* The lexicon is limited and manually verified. Exotic words and irregular forms
  must be added via `forms`.
* Names are not translated automatically: the morphological lexicon and
  keywords stay Russian. English mode localizes character name pools
  (`configs/en/naming/people.json`) and labels, but does not translate automaton
  names built from the lexicon.
* Character names are not declined by case; text templates must use neutral
  constructions. Cultures define pools, not ethnographically strict rules.
* The layer does not import pygame and does not change `configs/classes/*.json`.

## 11. Tests

```bash
pytest -q tests/test_naming.py
pytest -q tests/test_people.py
pytest -q tests/test_organizations.py
pytest -q
```

`tests/test_naming.py` checks the length distribution, the completeness of classes
and quintuples, morphology, determinism, case forms, the CLI and the absence of a
pygame import. `tests/test_people.py` checks cultures, fantasy themes, gender, name
order, determinism, the uniqueness of `generate_many`, faction policies, the cult's
epithet mode, strict gender pools, the CLI and the absence of pygame.
`tests/test_lore_characters.py` checks that the names of all participants of the
four lore campaigns match the policy of their faction. `tests/test_organizations.py`
checks that the organization generator uses natural names by default, supports
`name=`/`seed=` and preserves the validity of the automata.
