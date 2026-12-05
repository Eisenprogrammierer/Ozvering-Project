# Campaign events through the source's BDI

> **Role.** A design document for the role-playing event layer. It describes
> how a message reaches the player through a source, what the source knows and
> how their BDI changes the delivery. Reports, rumors, verifications, foreign
> factions, source memory, promises, deliberate lies, third-party news, city
> news and the staff summary are already implemented.
>
> Invariant: an event **produces nothing**. It does not change assets
> directly. The source only reports, and the consequences of a choice live in
> their beliefs, relations, needs and memory.

## 1. Why this is needed

The player should not see an exact table of assets. They need an answer to the
question "am I winning or losing?", but not a ready-made formula. Therefore
external information comes not from an omniscient narrator but from people: the
quartermaster, the propagandist, the scout, the priest, the commander.

The same fact can look different:

- quartermaster: "the warehouses are almost empty, we need a requisition";
- propagandist: "the disruptions are temporary, the army holds";
- intelligence: "the quartermaster is hiding part of the stores";
- silence: "the quartermaster has not sent reports for three days".

This is not decoration. It is a way to make the state of the world readable
while preserving uncertainty and the possibility of being wrong.

## 2. What the 14-day run showed

A run without player actions, `empire_campaign`, seed 11, AI only.
Red:

| Asset | Start | After 14 days | Δ |
|---|---:|---:|---:|
| legitimacy | 0.701 | 0.676 | −0.026 |
| cohesion | 0.659 | 0.635 | −0.024 |
| supply | 0.826 | 0.796 | −0.030 |
| morale | 0.628 | 0.445 | **−0.183** |
| energy | 0.652 | 0.540 | **−0.112** |
| influence | 0.721 | 0.701 | −0.021 |
| fear | 0.696 | 0.652 | −0.044 |
| myth | 0.555 | 0.532 | −0.023 |

### 2.1. Morale

> Historical diagnostics before the implementation of §2.5. After the daily
> routine and `stress_floor`, character morale holds at about `65–66` points.

The last daily `morale` slice:

| Metric | Weight | Value | Contribution |
|---|---:|---:|---:|
| `characters.mean:morale` | 0.35 | 0.454 | 0.159 |
| `characters.mean:satisfaction.health` | 0.15 | 0.461 | 0.069 |
| `characters.mean:satisfaction.fatigue` | 0.15 | 0.694 | 0.104 |
| `characters.mean:satisfaction.boredom` | 0.10 | 0.451 | 0.045 |
| `organs.mean` | 0.15 | 0.609 | 0.091 |
| `context.morale` | 0.10 | −0.239 | −0.024 |

Character morale falls by **1.2–2.0 points** per tick. In
`Character.tick_needs()` it is moved by:

- `drift = 0.03 * (baseline - morale)` — at morale 73 and a base near 50 it
  pulls down;
- `stress_scale = 4.0` multiplies stress from needs: fear 0.3, anxiety 0.22,
  fatigue 0.2, health 0.18, loneliness 0.1;
- `support_bonus = 0.2 * support` — too weak a counterweight.

This is not a bug but a setting: morale converges to the baseline, and
accumulated needs accelerate the movement.

### 2.2. Energy

> Historical diagnostics before the implementation of §2.5. Now the day is
> lived through in full, so point 1 below no longer applies.

The last `energy` slice:

| Metric | Weight | Value | Contribution |
|---|---:|---:|---:|
| `characters.mean:energy` | 0.35 | 0.884 | 0.309 |
| `characters.mean:satisfaction.fatigue` | 0.20 | 0.694 | 0.139 |
| `characters.mean:satisfaction.health` | 0.15 | 0.461 | 0.069 |
| `organs.mean` | 0.20 | 0.609 | 0.122 |
| `context.energy` | 0.10 | −0.996 | −0.100 |

Reasons:

1. Per day the BDI lives only `bdi_horizon_seconds = 1800` seconds in steps of
   900. Characters do not sleep, eat or rest fully, so `fatigue`, `health` and
   `boredom` accumulate.
2. `context.energy` is not "faction energy" but a calibration impulse.
   `set_asset()` selects the context so that the starting asset matches the
   preset. Then `relax_context()` pulls it toward the same baseline.
3. Upkeep `upkeep.energy = 0.003` per tick at `asset_relax = 0.03` adds a bias
   of about `−0.1`.

### 2.3. Other assets

- `supply`: `upkeep 0.004` + `organization_supply_drain 0.006` per day.
- `legitimacy`, `cohesion`: the organization gives small impulses
  `0.035 * (active_share - 0.5)` and `0.05 * (willing_share - 0.5)`.
- `fear`: there are almost no threats, fear relaxes to baseline.
- `influence`: after the metric fix, force is no longer always `1.0`.
  The leader starts with force 26 from content, not 10.

### 2.4. What follows from this

1. A daily routine is needed: sleep, food, rest, medical care.
2. The calibration context should be separated from runtime impulses.
3. Morale must either be supported or honestly acknowledged as converging to
   the baseline, and the player must be given tools to influence it.

Events do not replace these fixes. They give the player a language in which the
problem can be noticed before it becomes a verdict.

### 2.5. Implemented daily routine

Items 2.4 are closed by the `campaign/routine.py` module and the `bdi_routine`
section in `configs/campaigns/base/automata_defaults.json`. The organizational
tick is still one day, but a character lives through it in full, not just a
half-hour slice.

**Time scale.** Tactical BDI is designed for `1800` seconds:
`seconds_per_unit = 1800`. In the campaign, needs grow in units of
`needs_unit_seconds = 21600` — four BDI ticks per day. Morale and orders are
computed once a day (`morale_seconds_per_unit = 86400`), so stress is not
multiplied by 48 half-hour slices. The parameters are passed to
`Character.tick_needs()` and further to `BDIState.tick()`; combat behavior
remains the same because both scales default to `1800`.

**Service.** How well the daily norm is covered is decided by people's
willingness and derived supply:

```text
supply_factor  = supply_floor  + (1 - supply_floor)  * supply
support_factor = support_floor + (1 - support_floor) * support
service        = support_factor * supply_factor
coverage       = service / coverage_reference * coverage_buffer
```

`support` is the organization's `willing_share`, `supply` is the faction's
derived asset. The floors (`supply_floor = 0.25`, `support_floor = 0.4`) leave a
minimum everyday baseline: people do not disappear even with empty warehouses,
but life becomes noticeably worse.

**What closes the day.** The routine satisfies basic needs —
`hunger`, `thirst`, `fatigue`, `health`, `fear`, `anxiety`, `loneliness`,
`boredom` — up to the everyday norm `targets`. Higher desires (status,
knowledge, creativity, mastery, love) are not provided by the ration: they
remain motivators for actions and organization. For each need:

```text
excess = max(0, need - target)
restore = excess * rate * coverage * share_of_day
```

`rate = 0.35`, so about a third of the excess above the norm is closed per day.
The last `sleep_share = 0.34` of the day is marked as rest: sleep accelerates
recovery of fatigue and boredom, as well as healing of conditions.

**Force and energy.** After each segment force is pulled toward the maximum:

```text
force += force_recovery * service * (max_force - force) * share_of_day
```

`force_recovery = 0.8`; energy is restored only during sleep with
`energy_recovery = 0.9`, while waking spends `work_energy = 0.04` per day. With
poor supply service falls, and the gap to the maximum does not close: people
weaken, although they do not die from a single hungry day.

**Morale.** `configs/characters/traits.json` now includes `stress_floor =
0.5`: chronic fear or anxiety below the threshold is not considered a
disaster. Stress grows only above the threshold, and the campaign routine
weakens it with the multiplier `morale_stress_scale = 0.6` and holds the drift
to the baseline with the multiplier `morale_drift_scale = 0.5`. Morale still
converges to the personal base but does not collapse within a week.

**Audit.** The `bdi` record in `campaign_stats.log` now contains
`simulated_seconds = 86400` and a `routine` block: `service`, `support`,
`supply`, `rate`, `effects`, `rested_seconds`, `before` and `after`. It shows
what share of needs was covered and how long the character rested.

**Check over 40 days without player actions** (seed 11, `empire_campaign`):

| Day | `morale` | `energy` | `supply` | `legitimacy` | `cohesion` | `willing_share` | Alive |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.63 | 0.65 | 0.81 | 0.70 | 0.64 | 0.42 | 12 |
| 14 | 0.61 | 0.66 | 0.76 | 0.61 | 0.60 | 0.67 | 12 |
| 28 | 0.60 | 0.66 | 0.75 | 0.58 | 0.64 | 0.75 | 12 |
| 40 | 0.64 | 0.70 | 0.77 | 0.57 | 0.71 | 0.92 | 12 |

Character morale holds at about `65–66` points, force does not fall below
`0.7` of maximum, and there are no deaths. Supply remains a constraint: with a
fixed `supply = 0.12` over 40 days hunger and thirst grow more noticeably, some
people weaken, and with almost zero supply (`0.02`) seven out of twelve die.
The routine makes no direct writes to assets — they remain derived from BDI and
context.

## 3. Event model

### 3.1. Main principle

An event is a **message from the source to the player**, not a message from the
world.

The world knows the truth. The source knows only their beliefs. The player gets
what the source could, wanted and managed to convey. Therefore the same state
of the world can produce different events.

### 3.2. Layers

1. **Source selection.** Who can know at all? Role, organ, network, relations,
   competence, access. If nobody knows — there is no event.
2. **Knowledge collection.** The source takes only their beliefs:
   `subject / predicate / object / value / confidence / time`. If there is no
   data — they guess with low confidence or stay silent.
3. **Framing.** Tone and goal depend on the source's BDI:
   - loyal and frightened — softens bad news;
   - ambitious and disloyal — manipulates, asks for a resource, leaks
     compromising material;
   - competent and calm — speaks to the point, but may be blunt;
   - incompetent — confuses facts, believes rumors.
4. **Channel.** Report, news, personal message, conversation, silence.
   Each has its own speed, reliability and ability to ask a clarifying
   question. A conversation occupies a participant's personal slot.
5. **Claims.** An event carries not "the truth" but a set of claims with
   confidence. The player sees wording, not a number: "almost empty",
   "holding", "on the edge".
6. **Player reaction.** Trust, verify, ignore, punish, reward, ask for details.
   Consequences go into the source's beliefs, relations, needs and intentions.
7. **Memory.** The source remembers what they said and how they were treated.
   Promises, threats and verifications return in later events.

### 3.3. Three layers of truth for the player

- **claim** — what the source said;
- **evidence** — what the player can verify through an organ, action or another
  source;
- **state** — what is actually happening.

The player should not see exact assets. Instead — a qualitative summary from
the chief of staff: "holding", "sagged", "on the edge", with confidence and a
hint of trend. Victory and defeat are read from the tone of reports, the
frequency of alarming messages and contradictions, not from a number on the
HUD.

### 3.4. Examples

**Supply.** The quartermaster reports a shortage. If the player ignores it —
`supply` falls, the quartermaster's loyalty decreases. If they verify and the
quartermaster is right — trust grows. If they verify and it turns out they were
hiding stores — one can punish, replace or use it as leverage.

**Propaganda victory.** The propagandist sends a victory summary, intelligence —
the opposite. The player can believe, verify or demand explanations. If the
propagandist was sincerely mistaken — that is one outcome; if they lied —
another.

**Conspiracy.** The justiciar warns of a brewing coup. Their fear and attitude
to the player determine whether they dare to name a name. The player can
protect them, use them or silence them. Then follows a chain of events where
the source remembers the choice.

## 4. Implemented first stage: reports

The first stage is deliberately narrow: a **formal subordinate's report** about
the state of one asset. This is enough to test the source model, claim, frames
and choices.

### 4.1. What happens

1. Once per `dispatch.interval_seconds` the campaign chooses the report topic.
2. The source is selected by `source_by_asset`: for example, `supply` — the
   quartermaster, `legitimacy` — the minister of justice or the propagandist.
3. The source "sees" the asset with an error depending on discipline,
   curiosity and fear. The lower the accuracy, the wider the error.
4. The tone is chosen by loyalty, ambition and fear.
5. The text is assembled from the tone template and the qualitative band: "on
   the edge", "sagged", "holding", "solid". The report adds no explanations
   about the band position, failure threshold, margin to it or trend: the
   source does not observe this, and the hint would bypass partial
   observability.
6. The report enters the queue. The player can trust, verify or ignore.
7. The choice changes the source's morale, the `player ↔ source` relations and
   their beliefs. There are no direct writes to assets. Derived assets may
   shift slightly because character morale and needs enter the formulas; this is
   a consequence of BDI, not a separate report effect.
8. Everything is written to `campaign_stats.log` with the events
   `report_issued` and `report_choice`.

### 4.2. Report schema

```json
{
  "id": "report-3",
  "source_id": "char_red_008_1",
  "source_name": "Aidan McCormack",
  "source_post": "Quartermaster",
  "channel": "report",
  "asset": "supply",
  "title": "Report: supply",
  "text": "Reporting: supply — \"sagged\".",
  "band": "low",
  "band_label": "sagged",
  "true_band": "low",
  "perceived": 0.31,
  "true_value": 0.34,
  "confidence": 0.72,
  "tone": "loyal",
  "status": "pending",
  "created": 172800.0,
  "turn": 2,
  "choices": [
    {"id": "trust", "label": "Trust"},
    {"id": "verify", "label": "Verify"},
    {"id": "ignore", "label": "Ignore"}
  ]
}
```

`true_value` and `perceived` are needed for verification and audit. The
interface shows only `band_label` and verbal confidence.

### 4.3. Frames

The frame is chosen by the source's BDI:

- `loyal` — softens a low band;
- `loyal_fearful` — heightens alarm but preserves loyalty;
- `ambitious` — dramatizes in order to ask for authority;
- `hostile` — speaks bluntly and does not try to reassure;
- `neutral` — relays as is.

This is not random text: the same source, when morale or fear changes, will
start speaking differently.

### 4.4. Verification

`verify` compares the perceived value with the true one. If the error is within
`verify_tolerance`, the source is considered right:

- the player's trust in the source grows;
- the source receives the belief "the ruler checked and confirmed";
- the source's morale rises slightly.

If the error is greater than the tolerance:

- trust falls;
- the source receives the belief "the ruler doubts";
- the source's morale falls.

The player sees the true band but not the exact number. This preserves
uncertainty and leaves room for the next report.

Verification is free: there is no action budget any more, and the report can be
refined immediately. The limitation remains qualitative — verification does not
always give the truth (rumor, forgery, disagreement), so the player still
chooses what exactly is worth refining.

### 4.5. Rumors

Some messages come not as a report but as a rumor (`channel = "rumor"`).
A rumor:

- is anonymous: the interface has no name and post, only "Rumor";
- is less confident and distorts the band more;
- does not give the truth on verification — instead a new claim appears with a
  more insistent wording and a `derived_from` reference;
- changes only morale and needs, not beliefs about a specific source.

The rumor chain is limited by `max_pending`: verification does not create a
second rumor if the queue is already full. This is the first step toward
contradictions, but for now two sources do not argue with each other
explicitly.

### 4.6. Contradictions

Sometimes a second source sends a band that does not match an already pending
report on the same asset. If `contradiction.chance` triggers, the new report is
marked as a dispute:

- `contradicts` — the id of the first report;
- `counter_source`, `counter_band` — what the other source claimed;
- `counter_line` — a short line for the card;
- the first report gets `contradicted_by`.

The player resolves the dispute with one choice. "Trust" closes both reports in
favor of the new source, "Verify" free of charge shows the true band for both,
"Ignore" closes both without truth.
The losing source receives a separate BDI effect: lower morale, lower trust and
rising fear. Assets still do not change directly.

While the dispute is open, one card remains in the decision queue — the new
report; the first is hidden so the pair cannot be closed around it. In history
both are visible: the first has a "Later …" line, the second "Earlier …". If the
pair is nevertheless resolved by the id of the first report, the second is
closed by the same choice.
When the pair is displaced from the queue by `max_pending`, both reports go to
history as outdated, so as not to leave a hidden tail.

So that a dispute is possible with a fixed post map, the source for an asset
alternates between suitable posts rather than always taking the first. Thus the
same asset can be covered by the quartermaster and the chief of staff, and their
estimates can diverge.

A dispute arises only between formal reports and only when the bands really
differ. Two identical messages are not a contradiction but a coincidence.

### 4.7. Trust and ignoring

- `trust` raises trust in both directions and the source's morale.
- `ignore` lowers trust, raises fear and lowers morale.
- Neither option writes to assets directly. Derived values may change slightly
  through character morale and needs. Consequences manifest in later reports
  and in relations.

### 4.8. Summary of the current stage

The report layer is no longer limited to the player:

- leaders of **all living factions** receive reports; a decision on a foreign
  report is made by the leader according to their own BDI, without spending the
  player's actions;
- the consequences of a foreign decision are written into the leader's BDI,
  morale, needs and relations, and `ai_model.beliefs.rules` already changes the
  faction's work weights;
- the source remembers past reports (`trusted`, `ignored`, `verified_right`,
  `verified_wrong`, `lied`, `expired`) separately for each recipient and refers
  to them in a new line;
- trust in the source's request creates a promise in `ObligationLedger`; the
  next message reminds about it, and an overdue promise lowers trust;
- an overdue promise leaves `has_broken_word` in the leader's BDI and, through
  a separate rule, raises the weight of works that restore support; closing the
  last debt removes the belief;
- an honest mistake and deliberate distortion are distinguished by the fields
  `intent`, `motive` and `distortion`; verification of manipulation reveals the
  motive;
- decisions of foreign factions become news with a delivery delay and go to the
  information feed, not the decision window;
- besides news about foreign decisions, the city sends summaries, prices and
  street rumors: without a choice, with a delay and without changing assets;
- intercepted foreign dispatches can be opened to see exactly what was reported
  to the opponent and how they decided;
- the chief of staff gives a qualitative summary: where things are thin, what
  requires a decision, what weighs on the leader and which promises are
  unfulfilled;
- the summary compares resolved reports over a window and gives a short picture
  of several assets: what is rising and what is sagging, without exact numbers.

Source memory is keyed by the pair "recipient + source", not by source alone.
The player and a foreign leader can evaluate the same person differently: one
person's trust does not raise another's. Old snapshots with shared memory are
read as a fallback, so saves do not break.

The outcome of a report can spread as a rumor to foreign leaders. With the
chance `dispatch.memory.spread.chance` (it grows if the leader is connected to
the recipient or the source through relations) a foreign leader receives a
weakened record `dispatch.memory.spread.weight` in their memory of the source.
A rumor does not set `last_outcome`, so it is not passed off as a personal
report: it affects only the future evaluation of the source by history. The
player by default does not receive rumors (`include_player: false`).

Along the way a rumor can be distorted. With the chance
`spread.distortion.chance` the outcome is flipped according to the `outcomes`
table, and the weight is multiplied by `weight_scale`; with the chance
`source_chance` the rumor is attributed to another person of the same side. The
distortion is visible in the audit (`distorted`, `true_outcome`,
`true_source_id`), but it does not turn the rumor into a personal report and
does not set `last_outcome`.

### 4.9. Interception of foreign reports

The player does not receive foreign reports automatically. When a faction
leader processes a message from their source, the dispatcher with the chance
`dispatch.interception.chance` saves a copy of the transmission. The chance
grows with the player's `influence` asset, but the asset itself is not spent:
it is the probability of hitting the channel, not a purchase.

An interception arrives with a delay `delay_seconds`: first it is "in transit",
then it is available for opening. Opening costs nothing: there is no action
budget any more. Before opening only the sending faction and the fact of
transmission are visible. After — the source's text, their name and post, the
perceived band, confidence and the decision the leader made, including the
revealed motive for forgery.

An interception is information, not a decision: it does not stop the emulation
and does not enter `pending_decisions()`. Overdue interceptions are closed
(`expire_seconds`), the queue is limited by `max_pending`, and the records are
part of the campaign snapshot.

### 4.10. Countermeasures on an interception

An opened dispatch can be spent: a countermeasure is free and does not touch
assets. The list of countermeasures is set in
`dispatch.interception.countermeasures`:

- "Warn your leader" writes the belief `sees_as_threat` about the sending
  faction into your leader's BDI and slightly raises their morale;
- "Undermine trust in the source" is available only when the motive for the
  forgery is revealed: it instills `feels_betrayed_by` toward their source in
  the opponent's leader and lowers trust in relations.

Each countermeasure has a `benefit` field: the reports window shows not only
whom the consequence is addressed to but also what it gives the player. This is
a social layer, not a direct write to assets.

The chosen countermeasure is fixed in the interception record (`counter`,
`counter_label`, `counter_text`) and survives the snapshot. A repeated
countermeasure on the same dispatch is rejected.

The opponent may notice the interference. The chance is set in
`dispatch.interception.retaliation` separately for each countermeasure
(`chances.warn`, `chances.expose`) and grows with the sending faction's
influence, but decreases with the player's influence. When it triggers, the
sender's leader receives `sees_as_threat` toward the player's faction, relations
between the factions sag, and a response line appears in the "EVENTS" feed.
Assets do not change: further faction actions are already changed by
`ai_model.beliefs.rules`, which raises the weight of forceful works under
threat. The response (`retaliation`), together with the text, enters the
interception record and the snapshot; it is not played out again.

### 4.11. Where a message goes

Two types of events go to different places, and it is important not to mix
them:

- **An informational event** (`story_events` without a choice) stays on the
  main screen. The right panel is called "EVENTS" and shows the news and
  dispatch feed instead of the former work log. The feed scrolls with the wheel,
  and the header "FEED · N/M" shows how many entries remain before your eyes.
  There is no separate window for such events: the player simply takes note of
  them.
- **A decision event** (a report with a choice) opens in the separate window
  `ReportsOverlay`. Only there are the buttons "Trust", "Verify" and "Ignore".

Time emulation obeys the same rule. After each slice it checks
`AutomataCampaign.decision_pending()`. If an event requiring a decision has
appeared, the step is **emergency-stopped**: the "Resume" button is blocked,
the message names the source, and a new emulation is not started until an
answer. The event cannot be ignored or deferred by scrolling a month or a year.

### 4.12. City news

Besides news about foreign decisions, once per `news.interval_seconds` the
dispatcher collects city news. The type is chosen in rotation from three blocks:

- `news.city` — city summary: where things are thin and where they are solid;
- `news.prices` — market: getting more expensive, cheaper or holding;
- `news.street` — a rumor about a strong belief of a random faction: threat,
  grievance, trust or a broken word.

Each type has its own chance, title and texts. News does not change assets,
does not require a choice and arrives with `news.delay_seconds`; it goes only to
the right "EVENTS" feed. The internal state of news (`news_progress`, record
number and random generator) is part of the snapshot, so after loading the city
continues from the same point.

## 5. Integration

- `campaign/dispatch.py` (facade) and `campaign/dispatch_*.py` — the source
  model, claim, frames, choices, report queue, recipient memory, promises,
  automatic decisions of foreign factions, interception of foreign dispatches
  and the staff summary.
- `campaign/automata.py` — campaign facade; the dispatcher tick and the public
  methods `pending_reports()`, `pending_decisions()`, `decision_pending()`,
  `report(id)`, `resolve_report(id, choice)`, `interceptions()`,
  `available_interceptions()`, `intercept(id)`, `open_intercept(id)`,
  `intercept_counters(id)`, `use_intercept(id, counter)`,
  `staff_briefing()`, snapshot and load (implementation — in
  `automata_reports.py`/`automata_snapshot.py`); third-party news and city news
  with `release_at` are there too.
- `configs/campaigns/base/automata_defaults.json` — the `dispatch` section with
  interval, topics, sources, templates, effects, verification cost, the blocks
  `rumor`, `contradiction`, `distortion`, `memory` (including `spread` of
  rumors and its `distortion`), `promise` (including the `belief` about a
  broken word), `briefing` (window, step and asset summary), `ai`, `threat`,
  `news` (summaries, prices and street rumors) and `interception` (including
  `countermeasures` and `retaliation`); the weight rules for `has_broken_word`
  and retaliatory threat live in `ai_model.beliefs.rules`, and the predicates
  are declared in `configs/characters/bdi.json`.
- `view/screens/campaign_reports.py` — the window of reports, choices and
  interceptions, free verify and open buttons, countermeasure buttons,
  memory/promise lines, the motive of a revealed forgery and the second claim
  line in a dispute.
- `view/screens/automata_screen.py` — the "REPORTS · N" button taking ready
  interceptions into account, the staff summary and the "EVENTS" feed with a
  news delivery delay.
- `view/screens/campaign_overlays.py` — emergency stop of emulation when a
  decision appears and the "GO TO REPORTS" button.
- `campaign/obligations.py`, `campaign/world_relations.py` — the obligation
  ledger, `breached_day`, the cost of overdue in relations, negotiations and
  coalitions of the daily world (public entry — `campaign.world.WorldEngine`).
- `campaign/audit.py` — the events `report_issued`, `report_choice`,
  `memory_spread`, `news_issued`, `promise_made`, `promise_fulfilled`,
  `promise_overdue`, `promise_atoned`, `intercept_available`,
  `intercept_opened`, `intercept_used`, `intercept_retaliated` and
  `intercept_expired`.

## 6. Next stages

The next stage is chosen after checking the current layer: the completed
mechanics of reports, promises, rumors, interceptions and retaliatory
countermeasures are closed.

Manual editing of event, report and feed texts follows the map
[`NARRATIVE_CONTENT_MAP.md`](NARRATIVE_CONTENT_MAP.md). Content state is shown
by `python -m campaign.narrative_audit`; technical debt is in
[`TECH_DEBT_MAP.md`](TECH_DEBT_MAP.md).

## 7. Checks

- source selection by topic and gender;
- the text contains the source's name/post and the qualitative band;
- `confidence` is in `0..1`, `perceived` and `true_value` are reasonable;
- `trust/verify/ignore` change BDI and relations but not assets;
- verification distinguishes being right, an honest mistake and deliberate
  forgery;
- verification of a rumor produces a new claim, not the truth;
- the source for an asset alternates between posts;
- a contradiction links two reports and closes both with one decision;
- displacement of a dispute from the queue closes both reports;
- a foreign faction's report is decided by its leader according to BDI and
  changes work weights;
- a foreign report with a configured chance becomes an interception, not a
  second player decision;
- before opening an interception, the text, source and faction decision are
  hidden;
- opening costs nothing, does not write to assets and does not reveal the truth
  beyond the dispatch itself;
- an opened interception allows a countermeasure: warn the leader or undermine
  the opponent's trust in the source;
- a countermeasure changes only beliefs, relations and morale, not assets;
- the opponent may notice a countermeasure: the leader receives a belief about
  a threat, relations sag, and the response line goes to the feed;
- the opponent's response survives the snapshot and is not played out again;
- an interception does not stop emulation and does not enter
  `pending_decisions()`;
- an overdue interception is closed, and the queue does not grow without limit;
- snapshot and load preserve interceptions and the accepted countermeasure;
- a countermeasure requires opening, is free and is not repeated;
- source memory carries over to the next report and to the snapshot;
- the player and a foreign leader have different memory records about the same
  source;
- the outcome of a report spreads as a rumor to foreign leaders through mutual
  acquaintances, but weaker and without the "last time you…" line;
- a rumor can flip the outcome, strengthen it or attribute it to another
  source;
- old shared memory from a previous snapshot remains a fallback;
- a promise enters the ledger, is reminded about and is penalized when overdue;
- overdue raises the leader's work weight for support and repair, and
  fulfillment restores the previous weights;
- in the daily world the first day of overdue lowers the creditor's trust,
  reduces the chance of negotiations and the strength of a coalition pair, but
  not assets;
- the staff summary shows the direction of several assets over a window but
  stays silent on a short or old sample;
- third-party news appears only after `release_at`;
- city news (summary, prices, street rumors) arrive with a delay, do not change
  assets and do not require a decision;
- the staff summary remains qualitative, without exact numbers;
- snapshot and load preserve the queue, memory and news;
- the audit writes `report_issued`, `report_choice`, `promise_overdue`,
  `promise_atoned` and other promise events;
- the reports window does not render text over the buttons;
- the main feed shows `story_events` without decisions and does not occupy a
  separate window;
- emulation emergency-stops on `decision_pending()` and does not start until
  the decision is made.
