# Карта нарративного контента: события, доклады, лента

> **Дата:** 2026-12-01. Документ для ручной правки контента. Он отвечает
> на три вопроса: какой файл за что отвечает, откуда шаблон берёт
> подстановки и что проверить перед коммитом. Канон и границы слоёв —
> в [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md) и
> [`NARRATIVE_INVARIANT.md`](NARRATIVE_INVARIANT.md).

## 1. Путь текста до игрока

```
configs/systems/events.json
        │ EventCatalog.load()
        ▼
systems/events.py::EventEngine
        │ pick()/trigger() — условия, шанс, скорость, кулдаун
        ▼
systems/events.py::EventTextGenerator
        │ render() — подстановка {слотов}
        ▼
campaign/automata_reports.py::_advance_story_events
        │ _story_context() → context + render_context
        ▼
story_events[]  (без выбора, ничего не меняет)
        │
        ├── view/screens/automata_screen*.py — лента кампании
        └── campaign/chronicle.py — эпизоды и итоговая хроника
```

Доклады идут отдельным потоком:

```
configs/campaigns/base/automata_defaults.json::dispatch
        │ ReportDispatcher (campaign/dispatch*.py)
        ▼
reports[] / intercepts[] / news[]
        │ выбор игрока → resolve() → BDI источника
        ├── view/screens/campaign_reports.py — окно решений
        └── campaign/chronicle.py — журнал и хроника
```

## 2. Файлы, которые правят вручную

### 2.1. События

| Файл | Что лежит | Кто читает | Что менять |
|---|---|---|---|
| `configs/systems/events.json` | 97 событий: категории, `templates`, `conditions`, `probability`, `speed`, `duration`, `cooldown`, `weight`, `tags`, `severity`, `stakes` | `EventCatalog.load()`, `EventEngine` | Тексты, условия, тайминг. **Главный файл для правки.** |
| `configs/schemas/event.schema.json` | Схема каталога | `campaign/content_lint.py` | Только при добавлении нового поля. |
| `configs/schemas/event_item.schema.json` | Схема одного события | `campaign/content_lint.py` | Только при добавлении нового поля. |
| `systems/events.py` | Рантайм: условия, выбор, рендер слотов | `EventEngine`, `EventTextGenerator` | Код, не контент. Менять только при новом типе условия/слота. |
| `campaign/automata_reports.py` | `_story_context()`, `_advance_story_events()` | `AutomataCampaign` | Источник реальных слотов. Новое поле контекста добавлять здесь. |
| `campaign/automata_core.py` | Тик кампании: `_advance_story_events()`, `dispatch.tick()` | `AutomataCampaign` | Код, не контент. |
| `campaign/automata_snapshot.py` | Сохранение `story_events` и `SNAPSHOT_TAIL` | Снимок | Хвост ленты после загрузки. |
| `campaign/audit.py` | Журнал `report_issued`, `report_choice`, `news_issued` и др. | Отладка и аудит | Только события журнала. |

### 2.2. Настройки выпуска событий

| Файл | Что лежит | Что менять |
|---|---|---|
| `configs/campaigns/base/automata_defaults.json` → `story` | `interval_seconds`, `side`, `render_context` | Шаг выпуска и список полей, которые попадают в текст. |
| `configs/schemas/automata_defaults.schema.json` → `$defs/story` | Схема блока `story` | При добавлении ключа в `story`. |

`story.render_context` — **белый список**. Если поля нет в списке,
шаблон не получит его из симуляции и `EventTextGenerator` подставит
случайное значение. Сейчас в списке:

`actor`, `target`, `rival`, `fallen`, `organization`,
`rival_organization`.

Условия при этом видят весь `_story_context()`: активы, органы, флаги,
ростер, намерения, отношения, пол, жизнь пары. `render_context` — только
для текста.

### 2.3. Доклады, слухи, новости, перехваты

| Файл | Что лежит | Кто читает |
|---|---|---|
| `configs/campaigns/base/automata_defaults.json` → `dispatch` | Активы, источники, полосы, тон, шаблоны, выборы, эффекты, память, обещания, брифинг, ИИ, угрозы, новости, перехваты, слухи, противоречия, контекст | `campaign/dispatch_core.py` |
| `configs/campaigns/base/lore_factions.json` | Посты (`posts`), органы, лидеры | `dispatch.source_by_asset`, новости |
| `campaign/dispatch_core.py` | Разбор настроек, такт, полосы | `ReportDispatcher` |
| `campaign/dispatch_reports.py` | Выпуск доклада, тон, уверенность, искажение, противоречие | `ReportDispatcher` |
| `campaign/dispatch_resolve.py` | Реакция на выбор, память, обещания, слухи, последствия | `ReportDispatcher` |
| `campaign/dispatch_intercepts.py` | Перехваты, контрмеры, retaliation | `ReportDispatcher` |
| `campaign/dispatch_news.py` | Городские вести: сводка, цены, улицы | `ReportDispatcher` |
| `campaign/dispatch_briefing.py` | Сводка штаба и тренды | `ReportDispatcher` |
| `campaign/dispatch_effects.py` | Эффекты для BDI источника и лидера | `ReportDispatcher` |
| `campaign/dispatch_queue.py` | Журнал, обрезка, снимок | `ReportDispatcher` |
| `campaign/dispatch_support.py` | Значения по умолчанию, `_render`, `_number` | Все миксины |

Подстановки докладов собираются в `dispatch_reports.py` и
`dispatch_core.py`. Допустимые слоты:

`asset`, `asset_label`, `band`, `count`, `counter_band`,
`counter_source`, `distance`, `faction`, `index`, `label`,
`last_asset_label`, `motive`, `parts`, `player`, `source`, `steps`,
`strong_band`, `strong_label`, `target`, `threshold_band`,
`truth_band`, `weak_band`, `weak_label`.

Если в шаблоне появился другой слот, это ошибка контента: аудит её
покажет.

### 2.4. Хроника и лента

| Файл | Что лежит | Что менять |
|---|---|---|
| `configs/campaigns/base/chronicle_phrases.json` | Языковые шаблоны эпизодов, заголовков, поворотов | Тексты хроники. |
| `campaign/chronicle.py` | Группировка журнала в эпизоды, заголовок, хроника, финал | Код, не контент. |
| `view/screens/campaign_reports.py` | Окно докладов и перехватов: кнопки, подписи | Тексты UI. |
| `view/screens/automata_screen.py` | Лента событий, сводка, прокрутка | UI-логику и подписи. |
| `view/screens/automata_screen_draw.py` | Отрисовка правой панели и ленты | Только отрисовку. |

## 3. Контракт слотов события

### 3.1. Реальные слоты

Приходят из `_story_context()` через `story.render_context`:

| Слот | Источник |
|---|---|
| `actor` | Живой лидер фракции. |
| `target` | Живой второй персонаж своей фракции, по возможности разнополый. |
| `rival` | Живой лидер соперника. |
| `fallen` | Погибший персонаж своей фракции, если есть. |
| `organization` | Название фракции. |
| `rival_organization` | Название фракции-соперника. |

### 3.2. Случайные слоты

Эти слоты `EventTextGenerator.default_context()` заполняет сам, если
рантайм не передал значение:

`child`, `place`, `object`, `cause`, `amount`, `consequence`.

Для кампании это разрыв с симуляцией: место, вещь или ребёнок не
существуют в данных. Контент должен либо не использовать такой слот,
либо получить его из нового поля `_story_context()`.

### 3.3. Как добавить реальный слот

1. Добавить поле в словарь `_story_context()` в
   `campaign/automata_reports.py`.
2. Добавить имя поля в `story.render_context` в
   `configs/campaigns/base/automata_defaults.json`.
3. Проверить, что поле — строка (словари в текст не подставляются).
4. Прогнать `python -m campaign.narrative_audit`.
5. Добавить проверку в `tests/test_story_context.py`.

## 4. Состояние контента на 2026-12-01

Команда:

```bash
venv/bin/python -m campaign.narrative_audit
```

Сводка:

| Показатель | Значение |
|---|---|
| Событий в каталоге | 97 |
| Без `conditions` | 80 |
| Без условий, кулдауна и шанса (повтор на каждом шаге) | 80 |
| Шаблонов со случайным `{place}` | 44 события |
| Случайный `{object}` | 4 события |
| Случайный `{child}` | 2 события |
| Случайный `{cause}` / `{amount}` | по 1 событию |
| `effects` заданы | 0 (по контракту события ничего не меняют) |
| Старое поле `cooldown` (секунды) | 9 событий |

### 4.1. События с `{place}`

Мир кампании не хранит географию, поэтому `{place}` сейчас — случайная
строка из `systems/events.py::_PLACES`, не связанная с фракцией.

`peace_treaty`, `rebellion`, `migration`, `famine`, `plague`,
`war_declared`, `siege`, `raid`, `truce`, `heroism`, `aftermath`,
`trade_route`, `shortage`, `market_crash`, `caravan`, `flood`, `fire`,
`earthquake`, `epidemic`, `landslide`, `shipwreck`, `wildfire_event`,
`smuggling`, `lost_relic`, `new_land`, `prophecy`, `disappearance`,
`curse`, `portal`, `elopement`, `old_flame`, `theater`, `legend`,
`ultimatum`, `diplomacy`, `hunger_riot`, `field_rumor`, `wound_fever`,
`mandate_crisis`, `empty_stores`, `broken_army`, `myth_crack`,
`street_panic`, `exposed_network`.

**Решение для каждой строки:** либо убрать место из текста и сказать
«в землях фракции», либо завести реальные места в данных кампании и
прокинуть их в `_story_context()`. Пока geography нет, второй путь
требует новой модели данных, а не правки одной строки.

### 4.2. События без условий

`homecoming`, `vocation`, `study`, `friendship`, `betrayal`, `secret`,
`sacrifice`, `temptation`, `exile_choice`, `peace_treaty`, `rebellion`,
`law_code`, `trial`, `festival`, `migration`, `famine`, `plague`,
`war_declared`, `siege`, `raid`, `truce`, `desertion`, `heroism`,
`capture`, `aftermath`, `trade_route`, `harvest`, `shortage`, `debt`,
`inheritance`, `market_crash`, `caravan`, `mine`, `flood`, `fire`,
`earthquake`, `epidemic`, `landslide`, `shipwreck`, `wildfire_event`,
`theft`, `murder`, `fraud`, `punishment`, `exile`, `conspiracy`,
`corruption`, `smuggling`, `lost_relic`, `new_land`, `ancient_text`,
`invention`, `cure`, `hidden_truth`, `prophecy`, `vision`,
`disappearance`, `curse`, `portal`, `cult`, `revelation`, `first_love`,
`forbidden_love`, `courtship`, `jealousy`, `elopement`, `heartbreak`,
`old_flame`, `song`, `theater`, `archive`, `heresy`, `patronage`,
`legend`, `alliance`, `election`, `reform`, `ultimatum`, `coronation`,
`diplomacy`.

Без условия событие может выпасть в любой сцене. Для сюжетных сцен
это нормально, для кризисов — нет: голод не должен начинаться при
полных складах. Приоритет — события с `severity`/`stakes` выше 0.6.

### 4.3. Старый `cooldown`

`hunger_riot` (12), `field_rumor` (8), `wound_fever` (10),
`mandate_crisis` (12), `empty_stores` (12), `broken_army` (12),
`myth_crack` (14), `street_panic` (10), `exposed_network` (12).

`cooldown` читается как **секунды**. При шаге выпуска 43200 секунд
такой кулдаун не ограничивает повтор. Если задуманы дни, писать
`cooldown_days`; если секунды — `cooldown_seconds`. Аудит показывает
оба случая.

## 5. Чек-лист ручной правки

### Событие

- [ ] У события есть хотя бы одно условие, кроме сюжетных сцен.
- [ ] Парные события (`birth_child`, `marriage`, `parenthood`) требуют
      `pair_alive`, `pair_same_faction`, а романтические — ещё и
      `opposite_gender`.
- [ ] Смерть/похороны/наследование требуют `has_dead`/`fallen` и не
      «воскрешают» персонажа.
- [ ] В шаблоне нет `{place}`, `{object}`, `{child}`, `{cause}`,
      `{amount}`, если источник не добавлен в `_story_context()`.
- [ ] Кулдаун задан в явных единицах: `cooldown_days` или
      `cooldown_seconds`.
- [ ] `effects` пуст: событие — проекция, а не причина.
- [ ] Текст в прошедшем времени описывает уже случившееся.
- [ ] `weight`/`probability` не равны нулю, если событие должно
      выпадать.

### Доклад

- [ ] `source_by_asset` ссылается на существующий пост из
      `lore_factions.json`.
- [ ] У каждого актива есть `asset_labels`.
- [ ] В шаблонах только слоты из §2.3.
- [ ] Тон соответствует BDI источника, а не всеведению автора.
- [ ] Выбор игрока не меняет активы напрямую: только мораль,
      потребности, убеждения, отношения и память источника.

### Новости и хроника

- [ ] Новость не выдаёт скрытую информацию точнее, чем источник.
- [ ] Слух отличается от доклада каналом и уверенностью.
- [ ] Фразы хроники не добавляют фактов, которых нет в журнале.

## 6. Проверка

```bash
venv/bin/python -m campaign.narrative_audit
venv/bin/python -m campaign.narrative_audit --strict
venv/bin/python -m campaign.content_lint
venv/bin/python -m campaign.dialogue.lint
venv/bin/python -m pytest -q tests/test_events_runtime.py \
    tests/test_story_context.py tests/test_narrative_audit.py \
    tests/test_campaign_dispatch.py
git diff --check
```

`--strict` возвращает код 1 только на ошибках (например, неизвестный
слот). Предупреждения — очередь ручной правки, они не ломают сборку.
