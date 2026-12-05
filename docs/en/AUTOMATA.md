# AUTOMATA.md — graphical automata editor

> Content tool of Ozvering-Project. Lives in the [`automata/`](../../automata)
> package, does not import `pygame` in the pure model and does not depend on the
> legacy combat layer.

## 1. What this is and what it is not

The editor works with **finite automata as graphs**: states (nodes),
transitions (edges), labels and layout coordinates. It does not define a domain
specification — there is no "weapon", "equipment", "resource" or "dialogue" as
content types here. Any such semantics can be added later as a separate layer,
but the editor itself remains structural.

The former "Throne" game loop from this branch is removed. The new game loop
will be different and will appear later; the editor is a standalone tool, not
part of it.

## 2. Launch

```bash
python3 main.py --automata              # редактор
python3 -m automata                     # альтернативная точка входа
python3 main.py --automata --open example  # сразу открыть пример
python3 main.py --automata --new        # новый автомат
python3 main.py --automata -f           # полный экран
```

Window settings (`fullscreen`) are stored in the user data-dir:
`<OZVERING_DATA_DIR or ~/.local/share/ozvering>/automata/settings.json`.
Content is in `configs/automata/*.json` and is versioned together with the
repository.

## 3. Library screen

The library shows all `*.json` from `configs/automata/`:

* automaton name, number of states/transitions, modification date and file
  slug;
* "Open", "Copy", "Delete" for each row;
* "+ New automaton" — creates a document with one initial state;
* "Help" — controls and file format;
* corrupted JSON is shown as a separate row with the error; "Open" and "Copy"
  are disabled for it, "Delete" is available;
* the list scrolls with the wheel if there are more files than fit.

Deletion is confirmed by a modal window. A copy gets the name
"Copy — <original name>" and a new free slug.

## 4. Editor screen

```
+--------------------------------------------------------------+
| Библиотека | + Состояние | Связь | Удалить | ... | Сохранить  |
+---------------------------------------------+----------------+
|                                             |  ИНСПЕКТОР     |
|                  ХОЛСТ                      |  документ      |
|         узлы, рёбра и подписи               |  выбранный     |
|                                             |  элемент       |
+---------------------------------------------+----------------+
| статус                 подсказка                 счётчики/zoom |
+--------------------------------------------------------------+
```

### Controls

| Action | How |
|---|---|
| Select a node/edge | LMB |
| Drag a state | LMB on a node and move |
| Pan | RMB or middle button |
| Zoom | mouse wheel (around the cursor), `+`/`-` |
| Add a state | "+ State" or double-click on empty space |
| Create a transition | "Link" → click the source, then the target |
| Delete the selection | `Delete` / `Backspace` or the "Delete" button |
| Move a state | arrow keys; `Shift` — 10 px step |
| Fit everything | `F` or "Fit" |
| Grid | `G` |
| Undo / redo | `Ctrl+Z` / `Ctrl+Y` (or `Ctrl+Shift+Z`) |
| Save | `Ctrl+S` or "Save" |
| Clear selection / turn off "Link" | `Esc` |
| Return to the library | "Library"; with unsaved changes — a prompt |

Transitions can be created between any two states, including a state and
itself (a loop). Several transitions between one pair of nodes are drawn with
an offset so that labels do not merge. The editor does not forbid duplicates
and loops: these are structural decisions of the content author, the check only
warns.

### Inspector

Always shows the document name and description and counters. For a state:

* `ID` — Latin letters/digits, first character is a letter or `_`; when
  renaming, references in transitions are updated automatically; a taken id is
  rejected;
* `Name` — an arbitrary string;
* flags "Initial state" (exactly one; choosing a new one clears the old) and
  "Final state" (there can be several);
* incoming/outgoing transitions and a delete button.

For a transition: source/target (read only), "Event / label" and "Condition"
(both free text), a delete button.

At the bottom of the inspector there is a "CHECK" block: errors (red) and
warnings (orange). The check does not block saving: the file can be saved and
fixed later.

## 5. Model and JSON

One file — one automaton. Schema (`version = 1`):

```json
{
  "version": 1,
  "name": "Простой цикл",
  "description": "Необязательное описание",
  "states": [
    {
      "id": "s1",
      "name": "Ожидание",
      "x": 120,
      "y": 160,
      "initial": true,
      "final": false
    }
  ],
  "transitions": [
    {
      "id": "t1",
      "source": "s1",
      "target": "s2",
      "event": "старт",
      "guard": ""
    }
  ]
}
```

* the `id` of a state/transition is a unique string; auto-identifiers `s1`,
  `s2`, `t1`, `t2` are issued by the first free number.
* `x`, `y` — the upper-left corner of the node in world pixels; the node size
  on the canvas is fixed (172×72), zoom changes only the display.
* `initial` — the initial state. The model supports exactly one; a file with
  several `initial` loads, but the check shows an error.
* `final` — there can be several final states.
* `event`, `guard` — arbitrary strings, the editor does not interpret them.
* Unknown fields are ignored on read; missing `name`, `description`, `event`,
  `guard` are replaced with empty strings.

Writing is atomic: a temporary file + `os.replace`, UTF-8, 2-space indent. The
file name (slug) is formed from the name by transliterating Cyrillic and
replacing non-Latin characters with `_`; on a collision `_2`, `_3`, etc. are
added. The slug is fixed to the document on the first save and does not change
on subsequent renaming (the file can be renamed in the library via "Copy" +
delete).

## 6. Structural check

`Automaton.validate()` returns `Issue(code, level, message)`. Codes:

| Code | Level | Meaning |
|---|---|---|
| `empty` | error | no states at all |
| `duplicate_state` | error | duplicate state ids |
| `duplicate_transition` | error | duplicate transition ids |
| `multiple_initial` | error | more than one initial state |
| `missing_state` | error | a transition references a missing state |
| `no_initial` | warning | no initial state selected |
| `unreachable` | warning | state is unreachable from the initial one |
| `dead_end` | warning | a non-final state has no outgoing transitions |
| `duplicate_edge` | warning | identical source/target/event |
| `no_final` | warning | no final states |

The check is not a "compiler": it helps to see the structure, but does not
forbid saving a draft.

## 7. Architecture

```
automata/
  model.py        # чистая модель: State, Transition, Automaton, Issue, History
  storage.py      # configs/automata/*.json: list/load/save/duplicate/delete
  canvas.py       # холст: камера, узлы, рёбра, попадания, ввод
  ui.py           # TextInput, ToolButton, ListRow, палитра холста
  app.py          # окно, шрифты, сцены, главный цикл
  scenes/
    library.py    # список файлов и действия
    editor.py     # холст + панель инструментов + инспектор
    confirm.py    # модальное подтверждение
    help.py       # справка
```

Boundaries:

* `model.py` does not import `pygame` — this is checked by a test in a separate
  process;
* `canvas.py` changes only the passed model and reports actions to the scene
  through callbacks; history and saving live in the scene;
* `storage.py` knows nothing about the UI;
* `scenes/` reuse the shared `ui.scene`/`ui.theme`/`ui.widgets` framework, but
  do not depend on `ui.app` or the game saves.

History is snapshots of `Automaton.to_dict()` (up to 100 steps). Dragging a node
creates one step on mouse release, not on every frame. Input in a text field is
committed on `Enter`/leaving; `Esc` cancels the field edit.

## 8. Tests

```bash
python3 -m pytest -q tests/test_automata.py tests/test_automata_ui.py
python3 -m compileall -q automata main.py
```

* `tests/test_automata.py` — model without pygame: id, operations, validation,
  serialization, history, slug, storage CRUD, validity of the example;
* `tests/test_automata_ui.py` — headless pygame: library, new document,
  add/link/save, inspector, exit confirmation, help.

## 9. What can be added later

The editor deliberately does not solve the following tasks:

* several automata in one file and references between them;
* highlighting reachability/cycles on the canvas;
* copy/paste of a selected group of nodes;
* alignment and auto-layout;
* import/export of other formats;
* domain schemes (weapons, equipment, dialogues) — these are separate layers
  on top of the structural core.

These items do not block current work: the base JSON format and model already
allow storing and editing the structure of an automaton.

A separate [`organizations/`](../../organizations) layer generates automata of
social organizations analytically (priority need + scale + participation
economy). Ready JSONs are in `configs/automata/`, for example `state_fear.json`,
`church_spirituality.json`, `gang_status.json`, `trade_artel_hunger.json`;
launch — `python3 -m organizations --write`. Specification —
[`ORGANIZATIONS.md`](ORGANIZATIONS.md).
