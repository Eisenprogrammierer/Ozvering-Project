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
| Широких `except Exception`/`BaseException`/`except:` | 181 |
| Из них в `game_engine.py` | 23 |
| `TODO`/`FIXME`/`XXX`/`HACK` в коде | 1 |
| Функция `automata_screen_draw.draw` | 590 строк |
| Функция `automata_snapshot.load_snapshot` | 506 строк |
| Функция `automata_actions._resolve_action` | 394 строки |
| Функция `automata_ai._ai_action_weight` | 265 строк |
| Неиспользуемых импортов в `campaign/automata.py` | 90 (почти все — реэкспорт) |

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

### 3.2. Фасад `campaign/automata.py`

`automata.py` — 387 строк, из них импортный блок тянет почти всё
ядро. 90 имён не используется внутри модуля. Почти все — намеренный
реэкспорт, но фактических внешних потребителей всего четыре:
`AutomataCampaign`, `AutomataCampaignError`, `ACTION_PROCESS_DEFAULTS`,
`PHYSICAL_SECONDS_PER_REAL_SECOND`. Остальные реэкспорты можно удалять.

**Риск.** Нельзя удалять вслепую: тесты и внешние модули могут
импортировать символы из `campaign.automata`. Сначала нужен список
фактических потребителей.

**Шаги.**

1. Оставить четыре реально используемых реэкспорта, остальные имена
   убрать из импортного блока.
2. Повторить для `campaign/dispatch.py` — это фасад из восьми
   миксинов; проверить, не импортирует ли кто-то миксин напрямую.
3. Критерий: `python -m compileall` и полный pytest без ошибок.

### 3.3. Широкие `except`

181 обработчик ловит всё. `campaign/dispatch_resolve.py` уже вычищен
(0 широких `except`); оставшиеся худшие точки:

| Файл | Широких `except` |
|---|---|
| `game_engine.py` | 23 |
| `view/screens/dialogue_chat.py` | 7 |
| `campaign/cognition/rive_runtime.py` | 6 |
| `campaign/dispatch_intercepts.py` | 5 |
| `view/app_support.py` | 5 |

Не все они плохи: слой снимка и UI обязаны не падать на битых данных.
Плохи те, что глотают ошибку и возвращают `None`/`{}` без лога.

**Шаги.**

1. Продолжить с `view/screens/dialogue_chat.py` и
   `campaign/dispatch_intercepts.py`: заменить `except Exception` на
   конкретные (`ValueError`, `KeyError`, `AttributeError`) там, где
   ошибка означает «нет данных», а не «сломан инвариант».
2. Оставить широкий `except` только на границе загрузки снимка и
   отрисовки, с `logger.exception`.
3. Критерий: число широких `except` падает, тесты не меняются.

### 3.4. Гигантские функции

| Функция | Строк | Что делает |
|---|---|---|
| `view/screens/automata_screen_draw.draw` | 590 | Шапка, сводка, лента и кнопки одним методом; карта и сведения уже вынесены. |
| `campaign/automata_snapshot.load_snapshot` | 506 | Восстановление всех сущностей. |
| `campaign/automata_actions._resolve_action` | 394 | Разбор и применение действия. |
| `campaign/automata_ai._ai_action_weight` | 265 | Вес действия по всем факторам. |

**Шаги.**

1. `draw`: вынести блоки «сводка», «лента», «кнопки», «подсказка» в
   частные методы того же класса. Поведение не менять.
2. `load_snapshot`: разбить по секциям снимка (фракции, персонажи,
   органы, отношения, доклады) и собирать результат из частей.
3. `_resolve_action`: отделить проверку от применения; вернуть
   промежуточный результат.
4. `_ai_action_weight`: разбить на «нужды», «отношения», «риск»,
   «история».
5. Критерий: каждая новая функция ≤ 120 строк, поведение и снимок
   не меняются (golden-тесты).

### 3.5. Смешение view и логики

`view/support/world.py` (1125 строк) держит `CampaignEngine` и
`CampaignState`. `game_engine.py` (2433 строки) — легаси-арена. Это
известный долг: экранный слой знает о состоянии больше, чем должен.

**Шаги.**

1. Не переписывать целиком. Выносить по одному чистому запросу
   (`briefing`, `pending`, `chronicle`) в `campaign/`.
2. Экран вызывает метод кампании, а не собирает данные сам.
3. Критерий: в экранных модулях не остаётся прямого чтения
   `faction.assets`/`character.bdi` для вычислений.

### 3.6. Значения по умолчанию размазаны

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

### 3.7. Слабая типизация

В кампании преобладают `Mapping`, `Dict[str, dict]`, `dict` без
схемы. Ошибки полей ловятся в рантайме и часто глотаются широким
`except`.

**Шаги.**

1. Ввести `TypedDict`/dataclass для доклада, события, снимка — без
   изменения JSON.
2. Начать с `story_events` и `reports`, где поля уже стабильны.
3. Критерий: новые поля не появляются без объявления в типе.

### 3.8. Расхождение документации и кода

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
| P1 | Разбить `automata_screen_draw.draw` | Самая большая функция, чистый UI-риск. |
| P2 | Фасад `automata.py`: удалить мёртвые импорты | Ускоряет чтение и снижает связность. |
| P2 | `load_snapshot` по секциям | Риск при добавлении поля снимка. |
| P2 | `_resolve_action` и `_ai_action_weight` | Сложно менять поведение без регрессий. |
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
