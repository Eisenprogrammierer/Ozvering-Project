# Технический долг: карта и порядок исправлений

> **Дата:** 2026-12-06. Документ фиксирует долг по коду, а не по
> замыслу. Он дополняет [`TODO.md`](TODO.md) (только открытые задачи) и
> [`NARRATIVE_CONTENT_MAP.md`](NARRATIVE_CONTENT_MAP.md) (ручная правка
> контента). Закрытые пункты удаляются отсюда и остаются в git.

## 1. Как измеряли

Без внешних линтеров, по AST и `grep`, чтобы цифры можно было
воспроизвести:

```bash
# крупные функции и широкие except
python3 - <<'PY'
import ast, pathlib
for p in pathlib.Path('campaign').rglob('*.py'):
    ...
PY
```

Границы замера: `campaign/`, `core41/`, `view/`, `systems/`, `agents/`,
`main.py`; `venv/` и `__pycache__/` исключены.

## 2. Сводка

| Показатель | Значение |
|---|---|
| Python-файлов в области замера | 261 |
| Широких `except Exception`/`BaseException`/`except:` | 106 |
| `TODO`/`FIXME`/`XXX`/`HACK` в коде | 1 |
| Функций от 180 строк в области замера | 20 |

## 3. Категории долга

### 3.1. Нарративный рантайм выдумывал факты

**Было.** `_advance_story_events()` передавал в `render_context` только
`actor/target/rival/fallen/organization/rival_organization`, а
`EventTextGenerator.default_context()` сам заполнял `place`, `object`,
`child`, `cause`, `amount`, `consequence`. В итоге текст события
описывал места и вещи, которых нет в кампании.

**Сделано в этом проходе.**

- Список полей вынесен в данные:
  `configs/campaigns/base/automata_defaults.json` → `story`.
- `story.interval_seconds` и `story.side` тоже стали данными, а не
  зашитыми константами.
- Схема `automata_defaults.schema.json` знает блок `story`.
- Добавлен аудит `campaign/narrative_audit.py`: находит случайные
  слоты, события без условий, повторяющиеся события, неоднозначный
  `cooldown`, неизвестные слоты докладов, неизвестные посты и активы.
- `systems/events.py` понимает `cooldown_days`/`cooldown_seconds`;
  старое `cooldown` остаётся секундами.
- Тесты: `tests/test_narrative_audit.py`.

**Осталось.** Ручная правка 44 шаблонов с `{place}` и 80 событий без
условий. Это контент, а не код; карта — в
[`NARRATIVE_CONTENT_MAP.md`](NARRATIVE_CONTENT_MAP.md).

### 3.2. Широкие `except`

Замер на 2026-12-06: 106 обработчиков ловит всё. Ядро кампании, работа,
обработчики работ, пресеты, хранилище, стратегия, восприятие и доклады
сужены до конкретных исключений (`KeyError`, `TypeError`, `ValueError`,
`OSError`, `ImportError` и т.п.); ошибки данных логируются на границе.
В этом проходе сужены `view/screens/dialogue_chat.py` (6 из 7),
`view/app_support.py` (2), `view/support/save_system.py` (7) и
`campaign/automata_snapshot.py` (4); молчаливые пропуски в хранилище и
снимке теперь пишут предупреждение. Широкий `except` в
`dialogue_chat.py` остался только на границе ответа диалога и уже
использует `logger.exception`.

Оставшиеся худшие точки:

| Файл | Широких `except` |
|---|---|
| `campaign/cognition/rive_runtime.py` | 6 |
| `campaign/dialogue/inference_backend.py` | 4 |
| `campaign/dialogue/pragmatics.py` | 4 |
| `view/screens/automata_screen_support.py` | 4 |
| `view/screens/campaign_codex.py` | 4 |
| `view/screens/world_screen_core.py` | 4 |

**Шаги.**

1. `campaign/cognition/rive_runtime.py` и
   `campaign/dialogue/inference_backend.py` — замороженная когниция,
   не трогать без отдельного решения.
2. В UI-экранах оставлять широкий `except` только на границе
   отрисовки/загрузки, с `logger.exception`.
3. Критерий: число широких `except` падает, тесты не меняются.

### 3.3. Оставшиеся крупные функции

Четыре крупнейшие функции ядра кампании уже разбиты: `draw` — 11
строк, `load_snapshot` — 11, `_resolve_action` — 64,
`_ai_action_weight` — 30. Самая большая новая часть —
`_apply_action_effect` — 115 строк. За пределами этого среза остаются
крупные функции:

| Функция | Строк | Что делает |
|---|---|---|
| `agents/train.py:main` | 362 | Обучение и оценка. |
| `campaign/dialogue/knowledge.py:build_knowledge` | 352 | Сборка знаний диалога. |
| `campaign/dialogue/lint_base.py:_synthesis_problems` | 300 | Проверка синтеза. |
| `campaign/world.py:__init__` | 290 | Инициализация мира. |
| `campaign/content_lint.py:check_faction` | 281 | Проверка фракции. |
| `campaign/geometry.py:from_record` | 268 | Разбор геометрии. |
| `campaign/dispatch_resolve.py:resolve` | 246 | Разрешение работ. |

`campaign/world_snapshot.load_snapshot` уже разбит по секциям снимка:
каждый загрузчик короче 120 строк, порядок применения полей сохранён.
`campaign/preset._generate_strategy` (201) и `_generate_automata` (169)
разбиты на `_strategy_characters`, `_strategy_factions`,
`_automata_characters` и общий `_preset_id_for`; родительские функции
стали короче 100 строк. `_generate` (97) и `_build_force` (118) уже
укладываются в критерий.

**Шаги.**

1. `agents/train.main` и `dialogue/knowledge.build_knowledge` — после
   стабилизации соответствующих тестов.
2. Дальше делить `content_lint.check_faction` и `geometry.from_record`
   по секциям данных.
3. Критерий: каждая новая функция ≤ 120 строк, поведение и снимок
   не меняются (golden-тесты).

### 3.4. Значения по умолчанию размазаны

`campaign/defaults.py` читает `automata_defaults.json`, но многие
модули держат собственные `*_DEFAULTS` в Python
(`campaign/dispatch_support.py`, `campaign/automata_support.py`).
Часть из них — резерв на случай отсутствия секции, часть — реальный
источник значений.

**Риск.** Два источника правды: правка JSON не всегда меняет
поведение, а правка Python-константы обходит схему.

**Шаги.**

1. Для каждой `*_DEFAULTS` ответить: это данные или код?
2. Данные перенести в `automata_defaults.json` и схему.
3. В Python оставить только «пустой» резерв (`{}`), чтобы отсутствие
   секции было явным.
4. Критерий: `content_lint` проверяет все реальные значения.

### 3.5. Слабая типизация

В кампании преобладают `Mapping`, `Dict[str, dict]`, `dict` без
схемы. Ошибки полей ловятся в рантайме и часто глотаются широким
`except`.

**Шаги.**

1. Ввести `TypedDict`/dataclass для доклада, события, снимка — без
   изменения JSON.
2. Начать с `story_events` и `reports`, где поля уже стабильны.
3. Критерий: новые поля не появляются без объявления в типе.

### 3.6. Расхождение документации и кода

Аудит документации уже прошёл отдельным коммитом. Остались
динамические числа (тесты, размеры), которые нельзя держать в тексте
вручную.

**Шаги.**

1. Не писать в документах число тестов и строк.
2. Ссылаться на команды проверки, а не на результат.
3. Критерий: `tests/test_docs_consistency.py` зелёный.

## 4. Порядок исправлений

| Приоритет | Задача | Причина |
|---|---|---|
| P1 | Ручная правка `events.json` по аудиту | Игрок видит несвязанные места и повторяющиеся кризисы. |
| P2 | Широкие `except` в UI и замороженной когниции | Ошибки отрисовки/решений исчезают молча. |
| P2 | Оставшиеся крупные функции (`train.main`, `build_knowledge`, `check_faction`) | Сложно менять поведение без регрессий. |
| P3 | Типы для `story_events`/`reports` | Меньше рантайм-ошибок. |
| P3 | Перенос значений по умолчанию в JSON | Один источник правды. |

## 5. Что не трогать

- `campaign/cognition/` и `configs/soar/` разморожены только для
  гибрида RL+Soar: онлайн-предпочтения `RlPreference` сдвигают оценку
  Soar. Остальные изменения ИИ — по отдельному решению.
- `campaign/npc_policy.py`, `campaign/dialogue/parser.py`,
  `campaign/dialogue/inference.py`, `configs/rive/` — ИИ заморожен:
  это легаси-откат и эталон паритета.
- `docs/history/` — историческая запись, не переписывать.
- Событийный слой не должен получить `effects`: это граница
  «сюжет — проекция симуляции».

## 6. Проверка после каждого шага

```bash
venv/bin/python -m campaign.narrative_audit
venv/bin/python -m campaign.content_lint
venv/bin/python -m campaign.dialogue.lint
venv/bin/python -m compileall -q campaign view systems agents core41
venv/bin/python -m pytest -q <целевые тесты>
git diff --check
```

Полный pytest — перед крупным коммитом, с
`SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`.
