# Когнитивный слой: Soar и RiveScript

**Статус:** текущая реализация. Soar и RiveScript работают в игре;
открытые пункты перечислены в §9.
**Дата:** 2026-12-06.
**Связанные документы:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md),
[`DIALOGUE_NLG.md`](DIALOGUE_NLG.md),
[`ALGORITHMS.md`](ALGORITHMS.md),
[`history/SOAR_RIVESCRIPT_MIGRATION.md`](history/SOAR_RIVESCRIPT_MIGRATION.md).

Этот документ — единственная актуальная карта когнитивного слоя. Он
описывает, где живут Soar и RiveScript, какие флаги их включают, какие
JSON являются источником истины, какие артефакты генерируются и чем
проверяется поведение. Историю миграции и отклонённые варианты см. в
[`history/SOAR_RIVESCRIPT_MIGRATION.md`](history/SOAR_RIVESCRIPT_MIGRATION.md).

---

## 1. Границы слоя

`campaign/cognition/` — единственное место, где импортируются Soar и
RiveScript. Остальной код вызывает фасад и работает с JSON-контрактами:

- `understand(text, session=..., topic=..., flags=...)` — понять фразу,
  не выполняя действий и не меняя мир;
- `decide(policy=..., candidates=..., needs=..., flags=...)` — выбрать
  действие через `legacy`, `shadow` или `soar`;
- `UtteranceFrame` — типизированный, сериализуемый результат понимания;
- `soar_bridge.v1` — протокол команд между Python и Soar;
- `GoldenCorpus` и parity-метрики — база сравнения старого и нового NLU.

Правила слоя:

1. JSON — источник истины. `.soar` и `.rive` — генерируемые артефакты,
   которые не редактируются вручную.
2. Python — единственный писатель состояния мира. Soar и RiveScript
   возвращают решение/кадр, но не меняют игру напрямую.
3. Любой бэкенд можно отключить: при отсутствии пакета или ошибке слой
   деградирует до `legacy` с явным флагом `unavailable`, а не молча
   подменяет поведение.
4. Детерминизм обязателен: выборы Soar повторяют легаси-порядок и
   tie-break, а случайность (`rng`) остаётся в Python.

---

## 2. Флаги и режимы

Флаги, пороги и таймауты лежат в `configs/cognition/backends.json`
(английская копия — `configs/en/cognition/backends.json`). Загрузчик —
`campaign.cognition.load_flags()`.

| Флаг | Допустимые значения | Поставка | Что переключает |
|---|---|---|---|
| `ai_backend` | `legacy`, `shadow`, `soar` | `soar` | решения NPC, намерения, фракции, реакции, RL |
| `nlu_backend` | `legacy`, `shadow`, `rive` | `rive` | понимание фразы |
| `dialogue_backend` | `legacy`, `shadow`, `soar` | `shadow` | план и раскрытие в прагматике |
| `inference_backend` | `legacy`, `shadow`, `soar` | `soar` | логический вывод диалога |

Смысл режимов одинаков для всех четырёх флагов:

- `legacy` — работает прежний Python-путь, Soar/RiveScript не запускаются;
- `shadow` — ответ строит легаси, новый бэкенд считается рядом и
  сравнивается; расхождения попадают в отчёт;
- `soar`/`rive` — решение принимает новый бэкенд; ошибки не маскируются.

Дополнительные ключи:

| Ключ | Поставка | Смысл |
|---|---|---|
| `shadow.record` | `false` | записывать теневые результаты |
| `shadow.compare` | `false` | включать сравнение в отчёт |
| `thresholds.accept` | `0.75` | порог уверенности для принятия кадра |
| `thresholds.clarify` | `0.45` | порог уточнения |
| `thresholds.fallback_rate_max` | `0.05` | допустимая доля fallback |
| `timeouts.decision_ms` | `200` | бюджет решения Soar |
| `timeouts.tick_ms` | `250` | бюджет тика/пула |

Переменные окружения переопределяют только выбранный бэкенд, но не
пороги: `OZVERIN_AI_BACKEND`, `OZVERIN_NLU_BACKEND`,
`OZVERIN_DIALOGUE_BACKEND`, `OZVERIN_INFERENCE_BACKEND`,
`OZVERIN_COGNITION_CONFIG`.

Если пакет `soar-sml` не установлен, `soar_available()` возвращает
`False`; режимы `shadow`/`soar` понижаются до `legacy`, а отчёт помечает
`unavailable=True`, `ok=False`. Для RiveScript аналог — отсутствие пакета
`rivescript`: `RiveNlu` отдаёт `legacy`-результат с тем же признаком.
Пороговое значение `nlu_fallback_max` проверяется по отчёту
`NluReport.fallback_rate`.

---

## 3. Понимание фразы (NLU)

### 3.1. Конвейер

`campaign/cognition/nlu.py` — фасад. `understand()` выбирает бэкенд и
возвращает `UnderstandResult` с `UtteranceFrame`, уверенностью и следом.
Стадии кадра:

1. нормализация и лексикон;
2. синтаксический разбор (ChartParser / грамматические триггеры);
3. смысл: интент, речевой акт, предикат, аргументы, слоты, референты;
4. уверенность и решение `accept`/`clarify`/`reject`;
5. сериализуемый кадр без ссылок на объекты мира.

`UtteranceFrame` (`frame.py`, `FRAME_VERSION = 1`) хранит `id`, `text`,
`tokens`, `core`, `confidence`, `evidence` и версию. `Clarification` и
`Rejection` — альтернативные результаты. `frame_confidence()` собирает
уверенность из сработавших правил.

### 3.2. Бэкенды

| Бэкенд | Модуль | Поведение |
|---|---|---|
| `legacy` | `nlu.py` (`LegacyNlu`) | оборачивает `ChartParser`, эллипсис и fallback в кадр |
| `shadow` | `nlu.py` + `nlu_backend.py` | легаси-ответ первичен, RiveScript считается рядом |
| `rive` | `nlu_backend.py` (`NluBackend`), `rive_runtime.py` (`RiveNlu`) | триггер и слоты выбирает RiveScript |

`NluBackend` ведёт `NluReport`: `total`, `matched`, `fallback`,
`semantic_fallback`, `mismatches`, `recoveries`, `errors`, `elapsed_ms`,
`unavailable`, `last_error`. Это публичный источник метрик для UI,
линтера и тестов.

### 3.3. RiveScript

**Компиляция.** `campaign/cognition/rive_compiler.py` читает
`configs/dialogue/` (лексикон, грамматику, парафразы, действия, маркеры) и
пишет:

- `configs/rive/dialogue.rive` — сгенерированный сценарий;
- `configs/rive/manifest.json` — `source_digest`, статистика, подстановки,
  триггеры и предупреждения.

Для английского языка источник — `configs/en/dialogue/`, артефакты —
`configs/en/rive/`. Компилятор поддерживает `--write` и `--check`;
`--check` доказывает, что артефакт не разошёлся с JSON.

Компилятор строит:

- `! sub` — нормализацию лексикона (поверхностная форма → лемма);
- точные триггеры парафраз, действий и маркеров с готовой логической
  формой;
- грамматические триггеры с шаблоном правила и ролями слотов (`<star>`);
- манифест с покрытием грамматики.

Текущая поставка (RU): 422 лексиконные записи, 2056 подстановок,
95 триггеров, 72 точных кадра, 67 грамматических правил (23 покрыто,
44 отложено), 63 парафразы, 13 действий, 3 маркера, 0 пропущенных
кадров. EN: 430 записей, 497 подстановок, 115 триггеров, 68 точных
кадров, 105 правил (47 покрыто, 58 отложено), 63 парафразы.
Расхождения лексикона (44 RU / 9 EN) остаются парсеру и перечислены в
`warnings`.

**Макросы.** `campaign/cognition/rive_macros.py` регистрирует object
macros `morph`, `entity`, `number`, `quality`. Они работают только с
лексиконом, не обращаются к LLM и не меняют мир. `morph` нормализует
токены, `entity` возвращает id сущности, `number`/`quality` разбирают
числительные и качественные оценки.

**Исполнение.** `RiveNlu` загружает `.rive` и манифест, выбирает триггер,
получает захваты `<star>` и собирает кадр:

- точный триггер несёт готовую логическую форму из манифеста;
- грамматический триггер несёт шаблон правила и роли слотов;
- `ChartParser` разбирает вложенные `S`-слоты и служит полным откатом,
  если триггер не найден или слот не разрешился.

Движок кешируется по mtime; при ошибке загрузки бэкенд возвращается к
легаси-разбору и увеличивает `recoveries`.

### 3.4. Линтер, корпус и parity

- `campaign/cognition/nlu_lint.py` — линтер лексикона, триггеров и
  неоднозначностей. Не падает на неизвестных словах по умолчанию:
  показывает, какие фразы выйдут за пределы словаря.
- `campaign/cognition/corpus.py` — `GoldenCorpus`, `CORPUS_VERSION = 1`.
  Корпус фиксирует `(seed, snapshot, input) → trace` и не переписывается
  под результат без отдельного ревью.
- `campaign/cognition/corpus_builder.py` — сборка и проверка корпуса
  (`--write`/`--check`, `--seed`).
- `campaign/cognition/parity.py` — сравнение смысловой части кадра
  (`core`): интент, речевой акт, предикат, аргументы, слоты, референты.
  Технические поля (`id`, `tokens`, `evidence`) в exact-сравнение не
  входят. `DecisionReport` сравнивает выборы действий.

Текущий корпус: 144 кадра (RU), 143 (EN), `configs/cognition/golden_corpus.json`
и `configs/en/cognition/golden_corpus.json`.

---

## 4. Решения Soar

### 4.1. Рантаймы

| Рантайм | Модуль | Что решает | Легаси-аналог |
|---|---|---|---|
| `SoarNpcPolicy` | `soar_runtime.py` | работу NPC по потребностям | `NeedPolicy` |
| `SoarAgent` | `soar_runtime.py` | долгоживущий агент с JSON-снимком WM | — |
| `SoarNpcAgent`, `SoarNpcPool` | `soar_npc.py` | именные NPC и лидеры фракций с BDI-памятью | `Character` BDI |
| `SoarIntention`, `SoarIntentionPool` | `intention_runtime.py` | выбор BDI-намерения; общий пул для толпы | `BDIState` |
| `SoarFactionPolicy` | `faction_runtime.py` | действие/приказ фракции | взвешенная рулетка |
| `SoarReactionPolicy` | `reaction_runtime.py` | реакция лидера на доклад/угрозу | строгий максимум |
| `SoarPragmatics` | `pragmatics_runtime.py` | план и раскрытие диалога | Python-выбор |
| `SoarInference` | `inference_runtime.py` | прямое замыкание правил диалога | `InferenceEngine` |
| `SoarRlTrainer`, `RlPreference`, `SoarRlPolicy` | `soar_rl.py` | RL-предпочтения и сравнение эпизодов | — |

`SoarIntentionPool` и `shared_intention(seed)` дают один общий агент для
толпы; `SoarNpcPool` ограничен `npc_policy.agent_pool.max_agents`
(по умолчанию 32) и хранит `max_beliefs`/`max_intentions`. Пулы
переиспользуют агентов между ходами: продукции остаются в Soar, вход
заменяется через `init-soar`, а прошлые WME не накапливаются.

Для каждого рантайма есть монитор (`IntentionMonitor`,
`FactionDecisionMonitor`, `ReactionDecisionMonitor`), который собирает
согласие с легаси, задержки и расхождения. Отчёты входят в
`npc_outcome_report()` и `mass_npc_report()`.

### 4.2. Компиляторы

| Команда | JSON-источник | Артефакт |
|---|---|---|
| `python -m campaign.cognition.soar_compiler` | `configs/soar/decision.json` | `configs/soar/npc_policy.soar` |
| `python -m campaign.cognition.intention_compiler` | `configs/characters/bdi.json`, `configs/soar/intention.json` | `configs/soar/intention.soar` |
| `python -m campaign.cognition.faction_compiler` | `configs/soar/faction.json` | `configs/soar/faction.soar` |
| `python -m campaign.cognition.reaction_compiler` | `configs/soar/reaction.json` | `configs/soar/reaction.soar` |
| `python -m campaign.cognition.rl_compiler` | `configs/soar/rl.json` | `configs/soar/rl.soar` |
| `python -m campaign.cognition.pragmatics_compiler` | `configs/soar/pragmatics.json`, `configs/dialogue/disclosure.json` | `configs/soar/pragmatics.soar` |
| `python -m campaign.cognition.inference_compiler` | `configs/dialogue/rules.json`, `configs/dialogue/ontology.json`, `configs/soar/inference.json` | `configs/soar/inference.soar` |

Все компиляторы поддерживают `--write`, `--check` и `--soar-dir`.
`--check` сравнивает `source_digest` и завершается ошибкой, если артефакт
разошёлся с источником. `configs/en/soar/` собирается из
`configs/en/` теми же командами.

### 4.3. Как сохраняется детерминизм

- Python раскладывает кандидатов на готовые слагаемые и передаёт Soar
  числа, а не решения.
- Soar выбирает строгий максимум: `epsilon-greedy` с `epsilon=0`
  превращает `numeric-indifferent` предпочтения в argmax (по умолчанию
  Soar 9.6 использует softmax).
- Tie-break повторяет легаси-порядок: ранг кандидата с крошечным
  отрицательным шагом, для реакций — порядок имени.
- Случайность (`rng`, `pick`, шум) остаётся в Python и расходуется в том
  же порядке, что и в легаси.
- Для рулетки фракции Python считает накопленные границы и `pick`; Soar
  выбирает первого кандидата, чья граница не меньше `pick`.

### 4.4. Мост `soar_bridge.v1`

`campaign/cognition/soar_bridge.py` не зависит от способа запуска Soar
(SML, subprocess, Tcl). Запрос:

```text
{version, agent_id, tick, snapshot_version, input}
```

Ответ:

```text
{version, commands, trace, timing_ms}
```

Команды: `say`, `act`, `clarify`, `remember`, `order`, `move`, `wait`.
`validate_command()` — единственная точка допуска команд; обязательные
поля зависят от вида. Python отдаёт снимок и принимает только
валидированные команды; Soar не пишет в состояние игры.

### 4.5. Снимок рабочей памяти

`campaign/cognition/soar_snapshot.py`:

- `SNAPSHOT_SCHEMA = "soar_snapshot.v1"`, `SNAPSHOT_VERSION = 1` —
  JSON-зеркало `input-link` одного агента;
- `STORE_SCHEMA = "soar_snapshots.v1"`, `STORE_VERSION = 1` — хранилище
  нескольких агентов;
- `validate_snapshot()` отвергает неизвестную схему и версию новее
  сборки; известная старая проходит таблицу миграций;
- `SoarSnapshotStore` читает/пишет хранилище, `build_snapshot()` собирает
  снимок, `load_wm()`/`load_wm_handles()` восстанавливают WM;
- `restore` всегда создаёт чистый агент, заново применяет продукции и
  загружает WM, поэтому повторная загрузка не удваивает WME.

Родной бинарный формат Soar не используется.

---

## 5. Диалоговые бэкенды

`campaign/dialogue/pragmatics.py` и `campaign/dialogue/inference_backend.py`
читают те же флаги `dialogue_backend`/`inference_backend`.

- Прагматика: Python раскладывает проверенные планы, класс кадра и вход
  политики раскрытия; Soar проходит три шага
  (`interpret-frame` → `select-plan` → `disclose`) и пишет решение и
  трассировку. Синтез текста остаётся в Python.
- Вывод: Soar строит прямое замыкание правил над фактами; Python
  выбирает из замыкания решения в порядке легаси и отсекает
  доказательства с повтором `(правило, аргументы)`. Глубина ограничена
  `^height`, поэтому рекурсивные правила завершаются.
- Без `soar-sml` оба режима понижаются до `legacy` с
  `unavailable=True`, `ok=False`.

---

## 6. Конфиги и данные

| Путь | Что содержит | Кто читает/пишет |
|---|---|---|
| `configs/cognition/backends.json` | флаги, режимы, пороги, таймауты | `campaign.cognition.load_flags()` |
| `configs/cognition/golden_corpus.json` | 144 зафиксированных кадра NLU | `GoldenCorpus`, `corpus_builder` |
| `configs/dialogue/` | лексикон, грамматика, парафразы, действия, правила, онтология, раскрытие | `rive_compiler`, `inference_compiler` |
| `configs/rive/dialogue.rive` | сгенерированный RiveScript | `RiveNlu` |
| `configs/rive/manifest.json` | `source_digest`, статистика, триггеры, предупреждения | `RiveNlu` |
| `configs/soar/*.json` | формулы, пороги, параметры выбора | компиляторы Soar |
| `configs/soar/*.soar` | сгенерированные продукции | рантаймы Soar |
| `configs/characters/bdi.json` | веса и коэффициенты намерений | `intention_compiler` |
| `configs/dialogue/disclosure.json` | политика раскрытия | `pragmatics_compiler` |
| `configs/dialogue/rules.json`, `ontology.json` | правила и глубина вывода | `inference_compiler` |

Английские копии лежат в `configs/en/` с той же структурой. При
`language: en` загрузчики читают английское дерево; `configs/en/rive/` и
`configs/en/soar/` собираются из английских источников.

---

## 7. Команды

```bash
# Пересобрать артефакты
venv/bin/python -m campaign.cognition.rive_compiler --write
venv/bin/python -m campaign.cognition.soar_compiler --write
venv/bin/python -m campaign.cognition.intention_compiler --write
venv/bin/python -m campaign.cognition.faction_compiler --write
venv/bin/python -m campaign.cognition.reaction_compiler --write
venv/bin/python -m campaign.cognition.rl_compiler --write
venv/bin/python -m campaign.cognition.pragmatics_compiler --write
venv/bin/python -m campaign.cognition.inference_compiler --write

# Проверить, что артефакты не разошлись с JSON
venv/bin/python -m campaign.cognition.rive_compiler --check
venv/bin/python -m campaign.cognition.soar_compiler --check
venv/bin/python -m campaign.cognition.intention_compiler --check
venv/bin/python -m campaign.cognition.faction_compiler --check
venv/bin/python -m campaign.cognition.reaction_compiler --check
venv/bin/python -m campaign.cognition.rl_compiler --check
venv/bin/python -m campaign.cognition.pragmatics_compiler --check
venv/bin/python -m campaign.cognition.inference_compiler --check

# Корпус и линтер
venv/bin/python -m campaign.cognition.corpus_builder --check
venv/bin/python -m campaign.cognition.nlu_lint
```

Для английского дерева добавьте `--dialogue-dir configs/en/dialogue`,
`--rive-dir configs/en/rive` или `--soar-dir configs/en/soar`.

---

## 8. Тесты

Когнитивный слой покрыт отдельными файлами:

- фрейм и фасад: `test_cognition_frame.py`, `test_cognition_boundaries.py`,
  `test_cognition_backends.py`;
- NLU: `test_cognition_nlu.py`, `test_nlu_backend.py`,
  `test_cognition_rive.py`, `test_cognition_macros.py`,
  `test_cognition_lint.py`;
- корпус и parity: `test_cognition_corpus.py`,
  `test_cognition_corpus_builder.py`, `test_cognition_parity.py`;
- Soar: `test_cognition_soar.py`, `test_soar_bridge.py`,
  `test_soar_snapshot.py`, `test_soar_full_runs.py`,
  `test_cognition_soar_npc.py`, `test_cognition_crowd.py`,
  `test_cognition_intention.py`, `test_cognition_faction.py`,
  `test_cognition_reaction.py`, `test_cognition_rl.py`;
- NPC и диалог: `test_npc_decisions.py`, `test_npc_policy.py`,
  `test_d6_pragmatics.py`, `test_d6_inference.py`, `test_d6_bridge.py`.

Быстрая проверка:

```bash
venv/bin/python -m pytest -q tests/test_cognition_*.py \
    tests/test_soar_*.py tests/test_nlu_backend.py \
    tests/test_npc_decisions.py tests/test_npc_policy.py
```

---

## 9. Границы и открытые пункты

- Soar и RiveScript не являются обязательными зависимостями: без пакетов
  игра работает на `legacy`; это штатная деградация, а не ошибка.
- Новые правила, фразы и веса добавляются в JSON, затем пересобираются
  артефакты. Ручная правка `.soar`/`.rive` запрещена.
- `nlu_backend = rive` использует `ChartParser` как откат для вложенных
  слотов; полный отказ от легаси-парсера не заявлен.
- Открыты: полное покрытие грамматических правил RiveScript (23/67 в RU,
  47/105 в EN), снижение доли fallback до `fallback_rate_max`, расширение
  RL-предпочтений и выравнивание теневых отчётов с production-порогами.
- История миграции, фаз и отклонённых решений —
  [`history/SOAR_RIVESCRIPT_MIGRATION.md`](history/SOAR_RIVESCRIPT_MIGRATION.md).
