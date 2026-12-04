# Демо: запуск и готовность

> **Дата проверки:** 2026-12-02.
> Канон проекта — [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md), открытые
> задачи — [`TODO.md`](TODO.md).

## 1. Быстрый запуск

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt -r requirements-dev.txt
venv/bin/python main.py
```

Без флага открывается современный клиент `view/`: главное меню →
«Новая игра» → роль → сюжет → кампания/дневной мир. Самый короткий
путь к игре — «Быстрая кампания» в главном меню.

| Команда | Что открывает |
| --- | --- |
| `venv/bin/python main.py` | главное меню `view/` (режим по умолчанию) |
| `venv/bin/python main.py --campaign` | то же, явный флаг |
| `venv/bin/python main.py --automata` | редактор автоматов |
| `venv/bin/python main.py --list-checkpoints` | список чекпойнтов без окна |
| `venv/bin/python -m campaign.dialogue.lint` | проверка диалоговых данных |
| `venv/bin/python -m campaign.content_lint` | проверка контента |

Журнал пишется только по `--log`/`--log-file`; каждый запуск
перезаписывает файл.

## 2. Проверенный демо-путь

| Что проверено | Как | Результат |
| --- | --- | --- |
| Главное меню и живой цикл | `tests/test_gui_smoke.py` | кадры рисуются, меню живо |
| «Быстрая кампания» | `tests/test_demo_path.py`, ручной прогон | ход завершает день; ручной прогон — 229 действий за 8 ходов до 9-го дня |
| «Новая игра» → роль → сюжет | `tests/test_campaign.py`, `tests/test_view_world.py` | доходит до выбора должности и мира |
| Свободная жизнь (`free_citizen`) | ручной headless-прогон, `tests/test_free_mode.py` | мир открывается, 65 действий, день идёт, сейв пишется |
| Лорная кампания (`empire_leader`) | ручной headless-прогон | сводка → кампания автоматов → работа в личном слоте |
| Дневной мир и действие | `tests/test_view_world.py`, `tests/test_world*.py` | действие исполняется, день двигается |
| Кампания автоматов | `tests/test_automata_campaign.py`, `tests/test_gui_smoke.py` | ходы, процессы, хроника |
| Чат «СВЯЗЬ» | `tests/test_view_dialogue_chat.py` | ответ агента, тон вычисляется |
| Редактор автоматов | `main.py --automata` | открывается, цикл работает |
| Сохранения и настройки | `tests/test_save_system.py`, `tests/test_view_settings.py` | сейв/загрузка, настройки переживают перезапуск |
| Headless-смоук | `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy venv/bin/python -m pytest -q tests/test_gui_smoke.py` | зелёный |

## 3. Ограничения демо

Это не блокеры, но честно перечислено:

- графика — процедурные плейсхолдеры (по умолчанию
  `use_placeholders=true`; файла `configs/view/presentation.json` в
  поставке нет); реальных портретов персонажей нет;
- музыка — 19 треков Kevin MacLeod без per-track лицензионных файлов;
- `pip install .` не ставит `assets/`, `configs/`, `music/`; демо
  запускается из дерева репозитория или PyInstaller-сборки;
- сейвы, настройки и журналы пишутся в пользовательский data-dir
  (`OZVERING_DATA_DIR`, иначе XDG `~/.local/share/ozvering`), а не в
  дерево проекта; схема сейва `SAVE_VERSION = 4` с миграциями 1→4;
- легаси-клиент `ui/` удалён: его UI-кит переехал в `automata/kit/`,
  а полный легаси-движок дуэлей архивно лежит в `experiments/simulation.py`;
  отдельного клиента арены больше нет, дуэль осталась библиотекой `core41`.

## 4. Что доделать после демо

Приоритеты и подробности — в [`TODO.md`](TODO.md). Коротко:

### 4.1. Легаси-слой (сделано)

Легаси-клиент `ui/` удалён, UI-кит перенесён в `automata/kit/`; полный
легаси-движок архивно лежит в `experiments/simulation.py`, а боевые
`warfare*.py` и `lod.py` удалены; легаси-флаги клиента убраны;
`scenarios/maps/` больше не нужен `view/`, а `campaigns/` остаётся
выходным каталогом пресетов `save_preset()`. Свободный режим сведён к
специфике сюжета кампании: `agora_campaign` объявляет `mode: free`, а
`story_mode` роли выбирает `free` или `chapter`; отдельного
`free_life`-сюжета в данных нет.

### 4.2. Играбельность и контент (P1)

- реальные портреты и лицензии на музыку.

### 4.3. Инфраструктура (P2)

- перенести логи, сейвы и настройки в XDG data-dir — сделано
  (`view/support/paths.py`, `OZVERING_DATA_DIR`);
- поддерживать миграции схемы сейва при будущих изменениях (сейчас
  покрыт путь 1→4);
- Windows/macOS-сборка и CI-артефакт;
- бывшая зависимость `campaign → organizations.runtime → warfare_support`
  устранена: runtime организаций больше не наследует легаси-среду, а
  обычный запуск не загружает арену.

### 4.4. ИИ (P1, отдельным треком)

- W2a: eval-матрица и self-play политики NPC;
- покрытие языка и паритет диалога, затем снятие shadow;
- полный демонтаж legacy-модулей ИИ — только после этих проверок.
