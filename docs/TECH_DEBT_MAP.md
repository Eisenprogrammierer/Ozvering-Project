# Технический долг: карта и порядок исправлений

> **Дата:** 2026-12-01. Документ фиксирует долг по коду, а не по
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
`game_engine.py`, `warfare.py`, `main.py`; `venv/` и `__pycache__/`
исключены.

## 2. Сводка

| Показатель | Значение |
|---|---|
| Python-файлов в области замера | 282 |
| Строк Python (весь репозиторий) | ~194 000 |
| Широких `except Exception`/`BaseException`/`except:` | 176 |
| Из них в `game_engine.py` | 23 |
| `TODO`/`FIXME`/`XXX`/`HACK` в коде | 1 |
| Функций от 180 строк в области замера | 12 |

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

176 обработчиков ловит всё. `campaign/dispatch_resolve.py` и
`campaign/dispatch_intercepts.py` уже вычищены (по 0 широких
`except`); оставшиеся худшие точки:

| Файл | Широких `except` |
|---|---|
| `game_engine.py` | 23 |
| `view/screens/dialogue_chat.py` | 7 |
| `campaign/cognition/rive_runtime.py` | 6 |
| `view/app_support.py` | 5 |
| `campaign/automata_support.py` | 4 |
| `campaign/automata_snapshot.py` | 4 |

Не все они плохи: слой снимка и UI обязаны не падать на битых данных.
Плохи те, что глотают ошибку и возвращают `None`/`{}` без лога.

**Шаги.**

1. `campaign/cognition/rive_runtime.py` — замороженный ИИ, не трогать
   без отдельного решения.
2. В `view/screens/dialogue_chat.py` и `view/app_support.py` оставить
   широкий `except` только на границе отрисовки/загрузки, с
   `logger.exception`.
3. В `game_engine.py` заменять по одному обработчику, начиная с тех,
   что скрывают ошибки выбора игрока.
4. Критерий: число широких `except` падает, тесты не меняются.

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
| `campaign/preset.py:_generate` | 292 | Сборка пресета. |
| `campaign/world.py:__init__` | 290 | Инициализация мира. |
| `campaign/content_lint.py:check_faction` | 281 | Проверка фракции. |
| `campaign/geometry.py:from_record` | 268 | Разбор геометрии. |
| `game_engine.py:__init__` | 267 | Легаси-арена. |
| `campaign/preset.py:_generate_automata` | 265 | Автоматы пресета. |
| `campaign/world_snapshot.py:load_snapshot` | 260 | Снимок мира. |

**Шаги.**

1. Начать с `campaign/world_snapshot.load_snapshot`: он повторяет шов,
   уже сделанный в `automata_snapshot`.
2. `campaign/preset._generate` и `_generate_automata` делить по
   секциям данных, а не по типам сущностей.
3. `agents/train.main` и `dialogue/knowledge.build_knowledge` — после
   стабилизации соответствующих тестов.
4. Критерий: каждая новая функция ≤ 120 строк, поведение и снимок
   не меняются (golden-тесты).

### 3.4. Смешение view и логики

`view/support/world.py` (1125 строк) держит `CampaignEngine` и
`CampaignState`. `game_engine.py` (2433 строки) — легаси-арена. Это
известный долг: экранный слой знает о состоянии больше, чем должен.

**Шаги.**

1. Не переписывать целиком. Выносить по одному чистому запросу
   (`briefing`, `pending`, `chronicle`) в `campaign/`.
2. Экран вызывает метод кампании, а не собирает данные сам.
3. Критерий: в экранных модулях не остаётся прямого чтения
   `faction.assets`/`character.bdi` для вычислений.

### 3.5. Значения по умолчанию размазаны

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

### 3.6. Слабая типизация

В кампании преобладают `Mapping`, `Dict[str, dict]`, `dict` без
схемы. Ошибки полей ловятся в рантайме и часто глотаются широким
`except`.

**Шаги.**

1. Ввести `TypedDict`/dataclass для доклада, события, снимка — без
   изменения JSON.
2. Начать с `story_events` и `reports`, где поля уже стабильны.
3. Критерий: новые поля не появляются без объявления в типе.

### 3.7. Расхождение документации и кода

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
| P2 | Широкие `except` вне границ снимка и UI | Ошибки выбора игрока исчезают молча. |
| P2 | `world_snapshot.load_snapshot` по секциям | Повторяет уже сделанный шов, риск при добавлении поля. |
| P2 | Оставшиеся крупные функции (`train.main`, `build_knowledge`, `preset._generate`) | Сложно менять поведение без регрессий. |
| P3 | Типы для `story_events`/`reports` | Меньше рантайм-ошибок. |
| P3 | Перенос значений по умолчанию в JSON | Один источник правды. |
| P3 | `view/support/world.py` и `game_engine.py` | Большой, но не блокирующий рефакторинг. |

## 5. Что не трогать

- `campaign/cognition/`, `campaign/npc_policy.py`,
  `campaign/dialogue/parser.py`, `campaign/dialogue/inference.py`,
  `configs/soar/`, `configs/rive/` — ИИ заморожен.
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
