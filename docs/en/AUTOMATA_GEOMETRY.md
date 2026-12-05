# Semantic geometry of automata

> **Status:** the first stage of the hybrid is implemented (`campaign/geometry.py`,
> tests `tests/test_geometry.py`). Stages C/D and relative time are deliberately
> postponed.
>
> **Purpose.** This document records what the geometry of the world is in the
> Data-Driven core, why it does not reduce to global coordinates, and how content
> defines distances, angles and orientation with JSON data alone.

---

## 1. The task

The automata campaign must be able to answer the questions:

* how far one organ is from another;
* at what angle to its neighbours it is located;
* how the direction to a distant target unfolds;
* how much time a path across the network takes.

At the same time, the world is not obliged to have a single absolute coordinate
system. Moreover, a global grid contradicts the lore and the target model: space
is relative, different nodes have their own local neighbourhoods, and the
"distant" direction depends on the chosen path.

## 2. Why not global coordinates

Global `x/y` are convenient for the editor and rendering, but dangerous as a
source of truth:

* they impose a flat Euclidean metric where a network metric is needed;
* they make distances and angles a function of the position in the editor rather
  than of the world's connections;
* on the transition to local bases (stage C) the global axes have to be thrown
  away, and with them all the content that relied on them.

Therefore the core follows the rule:

> **`layout.x/y` is only a projection for the editor and rendering.**
> Game calculations read edge lengths, the order of neighbours, turn angles and
> durations, but never coordinates.

`MetricGraph` ignores the `layout` key entirely. The test
`test_layout_is_not_part_of_semantics` pins this down.

## 3. Stages of the hybrid

| Stage | What appears | Status |
|---|---|---|
| **A** | Coordinates + Euclidean distances | not used as semantics |
| **B** | 2D metric graph: edge lengths, cyclic order of neighbours, turn angles | **implemented** |
| **C** | Local bases, transports along paths, holonomy | postponed |
| **D** | Local clocks, causality, radar distance | postponed |
| **E** | Scale/Weyl relativity | optionally later |

Stage B already gives a meaningful game: distances are not stored but summed
along the shortest path; angles are local; distant directions unfold along the
geodesic. Stage C will replace the averaged flat composition with honest basis
transports without changing the data format: lengths, order and turns stay the
same.

## 4. Stage B model: metric graph

### 4.1. Nodes

A node is an automaton: an organ, a subfaction or another named state. A node has
**no coordinates**. There is only:

* `id`;
* a set of incident edges;
* the cyclic order of half-edges;
* the turn angle from each half-edge to the next one.

### 4.2. Edges

An edge is undirected. It stores:

| Field | Meaning |
|---|---|
| `from`, `to` | the ends of the edge |
| `length` | local length, `> 0` |
| `duration` | optional duration, `>= 0` |
| `kind` | link type, `spatial` by default |

The internal edge key is canonical: `edge_key(a, b) == "a|b"` with the ends sorted.
This makes the data and snapshots stable regardless of declaration order.

### 4.3. Orientation

A node's orientation is the list of neighbours in traversal order and the angles
between adjacent half-edges:

```json
"orientation": {
  "imperial_staff": [
    {"to": "abwehr",        "turn": 1.2},
    {"to": "cathedral",     "turn": 0.8},
    {"to": "guard",         "turn": 1.4},
    {"to": "justice",       "turn": 0.9},
    {"to": "propaganda",    "turn": 1.3},
    {"to": "wehrmacht",     "turn": 1.6}
  ]
}
```

Properties:

* `turn` is the angle **from the current neighbour to the next one in the list**,
  not an absolute bearing;
* the sum of turns around a flat node equals `2π`;
* if `turn` is not given for any neighbour, the angles are distributed evenly;
* if `turn` is given, it must be given for all neighbours;
* a node of degree 1 gets a single turn of `2π`;
* a node of degree 2 with two turns of `π` means "a straight passage".

It is precisely cyclicity that matters: without it, one cannot distinguish a node
where the path goes straight from a node where it turns.

### 4.4. Angle units

A block may set `"angle_unit": "radian"` (the default) or `"degree"`. Inside the
core angles are always radians. Changing the unit does not change the semantics of
the data, only how it is written.

### 4.5. Schema

```json
{
  "schema": 1,
  "model": "metric_graph",
  "dimension": 2,
  "composition": "shortest_path",
  "angle_unit": "radian",
  "default_length": 1.0,
  "default_duration": 0.0,
  "edges": [
    {"from": "staff", "to": "field", "length": 2.0, "duration": 4.0}
  ],
  "orientation": {
    "staff": [{"to": "field", "turn": 6.283185307}]
  }
}
```

Two mutually exclusive ways of defining edges are supported:

* `edges` — an explicit list with lengths;
* `lengths` / `durations` — maps `"a|b" -> number` over the connections taken from
  the organs' `links`.

`edges` and `lengths` cannot be given at the same time: that is a data error.
Unknown keys, including `layout`, are ignored.

## 5. Queries

`MetricGraph` is the single source of truth. Public API:

| Method | Result |
|---|---|
| `length(source, target)` | length of the nearest edge or `None` |
| `duration(source, target)` | duration of the nearest edge or `None` |
| `neighbors(node)` | neighbours in cyclic order |
| `edge(source, target)` | the edge object or `None` |
| `degree(node)` | number of neighbours |
| `angle(node, source, target)` | the smaller local angle, `[0, π]` |
| `signed_angle(node, source, target)` | signed turn, `(-π, π]` |
| `turn(node, incoming, outgoing)` | the turn of the path; straight passage = `0` |
| `curvature(node)` | angle deficit `2π − Σturn`; `0` for a flat node |
| `nearest(node)` | neighbours with length, duration and type |
| `path(source, target)` | the canonical shortest path |
| `distance(source, target)` | length of the shortest path or `inf` |
| `travel_time(source, target)` | sum of the path's durations or `inf` |
| `angle_between_targets(observer, a, b)` | angle between the directions to two targets |
| `validate()` | list of problems; empty for a well-formed graph |
| `to_dict()` | normalized representation |

### 5.1. Local angle

`angle(node, source, target)` sums `turn` along the shortest arc of the cyclic
order and returns the smaller angle. `signed_angle` keeps the direction of
traversal. This is a purely local quantity: it does not depend on global axes or
on where the node is drawn.

`turn` is convenient for movement: it answers not "at what angle two neighbours
stand" but "how much the path turned when entering from `incoming` and leaving to
`outgoing`". A straight passage is `0`, a 90° turn is `±π/2`.

### 5.2. Distant distance

The distant distance is **not stored**. It equals the sum of the edge lengths of
the shortest path. The search is a deterministic Dijkstra; when path lengths are
equal, they are compared lexicographically by the sequence of nodes, then by edge
keys. The result therefore does not depend on dictionary order, platform or seed.

If there is no path, `distance` returns `math.inf` and `path` returns `None`.

### 5.3. Distant direction

The distant bearing unfolds along the canonical path as a sequence of local turns:

```text
bearing = Σ turn(node, previous, next)
```

For a path of a single edge the bearing is `0`. This is the **flat composition**
of stage B: it averages the transports and does not distinguish holonomy. In a
graph with cycles different geodesics can give different angles; the core fixes a
single canonical path, `shortest_path`, and thereby stays deterministic. This is
documented behaviour, not a bug: honest basis transports are the task of stage C.

`angle_between_targets(observer, first, second)` takes the first steps of the
canonical paths and adds the local angle to the difference of their bearings. If
at least one path is missing, `None` is returned.

### 5.4. Duration

An edge's `duration` is accepted and summed into `travel_time`, but **is not yet
physical time**. It is metadata for future local clocks. The campaign's global
`turn` is a scheduler outside the world, not absolute time.

## 6. Assembling from data

### 6.1. Explicit geometry

If a faction has a `geometry` block, it is read via
`MetricGraph.from_record(..., source="declared")` and validated in full. Any error
is an `AutomataCampaignError` at campaign creation, not a silent fallback.

Nodes must correspond to the faction's organs. An edge to an unknown node, a
self-loop, a duplicate edge, a zero/negative length, a mismatch between
`orientation` and the links, a sum of turns other than `2π` — all of these are
loud errors.

### 6.2. Compatible mode

If there is no `geometry` block, the graph is assembled from the organs' `links()`
(`MetricGraph.from_links`, `source="derived"`):

* topology — the organs' connections;
* the length of each edge — `default_length`;
* orientation — equal angles in the order of neighbours.

This is how old presets and test fixtures work. The mode does not describe real
distances, but it keeps the campaign functional.

### 6.3. Where production geometry lives

For lore factions the geometry lives **at the top level** of
`configs/campaigns/base/lore_factions.json` in the `geometry` key, per side:

```json
"geometry": {
  "red": {"schema": 1, "model": "metric_graph", ...},
  "blue": {...},
  "green": {...},
  "amber": {...}
}
```

When loading a template, `campaign/preset.py` copies the block of the needed side
into the faction record (`setdefault`, so a local block of the template takes
precedence). Then `_build_geometry()` in `campaign/automata_support.py` builds a
`MetricGraph` and puts it into `FactionRuntime.geometry`.

The separation of levels is intentional: the topology of organs and their
connections stays in `factions.<side>.organs`, while geometric invariants are a
separate layer that can be edited without touching works and posts.

### 6.4. World map

The same `MetricGraph` also describes the world of factions. The `map` block sits
next to `geometry` at the top level of `lore_factions.json`; the nodes are the
sides (`red`, `blue`, ...) and the edges are adjacency with lengths:

```json
"map": {
  "schema": 1,
  "model": "metric_graph",
  "edges": [
    {"from": "red", "to": "blue", "length": 2.0}
  ]
}
```

`load_template()` copies `map` into the preset, `_build_world_map()` builds
`AutomataCampaign.world_map`, and `campaign/intel.py` stores only the part known to
the player. The on-screen position of nodes is a projection along rings from the
player: there is no `x/y` in the data or in the campaign.

## 7. Campaign and conditions

`AutomataCampaign` provides:

| Method | Meaning |
|---|---|
| `geometry(side)` | the side's `MetricGraph` or `None` |
| `geometry_distance(side, a, b)` | shortest distance |
| `geometry_path(side, a, b)` | canonical path |
| `geometry_angle(side, node, a, b)` | local angle |
| `geometry_bearing(side, observer, a, b)` | angle between targets |

The condition engine understands two new kinds of clauses:

```json
{"kind": "distance", "from": "staff", "to": "field", "op": "<=", "value": 2.0}
{"kind": "angle", "node": "staff", "from": "field", "to": "rear", "op": ">", "value": 0.5}
```

`distance` reads the shortest path, `angle` the local angle. Both kinds require the
corresponding fields: the linter checks `from`/`to` for `distance` and
`node`/`from`/`to` for `angle`.

## 8. Linter and diagnostics

`campaign/content_lint.py`:

* checks `factions.<side>.geometry` if the block is nested inside a faction;
* checks the top-level `geometry.<side>` against the organs of that side;
* accepts the organs of subfactions as nodes;
* reports errors in the schema, model, dimension, composition, lengths,
  orientation and references.

Run:

```bash
venv/bin/python -m campaign.content_lint
```

## 9. Determinism

The stage B contract:

* nodes and edges are traversed in sorted order;
* ties of shortest paths are resolved lexicographically;
* orientation is stored as tuples;
* `to_dict()` rounds values to 9 digits and sorts the edges;
* `curvature` damps numerical noise within `1e-6`.

The same JSON data yields the same distances, paths and bearings on any platform.

## 10. What is postponed and why

### 10.1. Stage C: local bases

Currently the distant bearing is the sum of turns in one averaged plane. Stage C
will add:

* a basis at each node;
* basis transport along an edge;
* holonomy around cycles;
* a distinction between "path A" and "path B" not only by length but also by
  transport.

The data format will not have to change: lengths, order and turns are already
sufficient. Optional transport fields will be added.

### 10.2. Stage D: clocks and causality

`duration` will become the local time of an edge, and there will appear:

* the nodes' own clocks;
* causal cones;
* radar distance (round-trip time);
* coordination of events without a global "now".

Until then `travel_time` is only the sum of metadata.

### 10.3. Scale relativity

Scale/Weyl relativity (stage E) is an optional extension: local units of length
may depend on the node. It is not needed for the current game and must not
complicate the format ahead of time.

## 11. How to add a faction's geometry

1. List the organs and their `links` — the topology already exists.
2. Assemble `edges` with meaningful lengths. You do not have to draw coordinates:
   length is the cost/distance of a connection, not meters on the screen.
3. For each node set `orientation`: the order of neighbours and the `turn` between
   adjacent half-edges. The sum of turns is `2π`.
4. Make sure every neighbour from `links` is present in the orientation.
5. Run the linter; data errors must be fixed, not worked around.
6. If needed, add `duration` for future time, but do not use it as physical time
   in the rules.

## 12. Tests

`tests/test_geometry.py` pins down:

* local distances and angles;
* the sign of a turn and a straight passage;
* the shortest path and canonical ties;
* the composition of the distant direction;
* independence from `layout`;
* loud schema and data errors;
* the round-trip re-export of `to_dict()`;
* degrees and radians;
* the assembly of `declared` geometry in the campaign and its reading by
  conditions;
* the campaign's refusal on broken geometry;
* linter checks for the nested and top-level block.

Quick run:

```bash
venv/bin/python -m pytest -q tests/test_geometry.py
```

## 13. Related documents

* [`AUTOMATA_CAMPAIGN.md`](AUTOMATA_CAMPAIGN.md) — campaign, organs, works and
  automata.
* [`DATA_DRIVEN_CORE_PLAN.md`](../history/DATA_DRIVEN_CORE_PLAN.md) — the overall
  plan of the Data-Driven core.
* [`DATA_DRIVEN_CORE_GAPS.md`](../history/DATA_DRIVEN_CORE_GAPS.md) — gap audit.
* [`CONTENT.md`](CONTENT.md) — map of the JSON content.
* [`ONBOARDING.md`](ONBOARDING.md) — project navigation.
