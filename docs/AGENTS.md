# Обучаемые агенты и RL-срез

**Статус:** текущая реализация. Это первый слой, а не полная миграция мира.
**Дата:** 2026-11-28
**Связанные документы:** [`SOURCE_OF_TRUTH.md`](SOURCE_OF_TRUTH.md),
[`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md),
[`history/MODEL.md`](history/MODEL.md), [`ALGORITHMS.md`](ALGORITHMS.md),
[`FORMULAS.md`](FORMULAS.md).

Точные формулы, порядок такта, признаки, гиперпараметры и известные
расхождения текущей реализации — в [`ALGORITHMS.md`](ALGORITHMS.md). Ниже —
обзор слоя и его места в проекте.

---

## 1. Что уже работает

В коде появились два независимых, но совместимых слоя.

### 1.1. `core41/` — дуэльный срез целевой модели

`core41` реализует минимальный вертикальный срез 4-2-1:

- `Work` — работа `{amount, form, payload, duration}`; `form` — канал, а не
  тип энергии;
- `Automaton` — `I/O/H/S/F/E/W` с одной универсальной энергией; `F` —
  одновременно целостность и пропускная способность, `E` — оплата работы;
  `conversion_report()` раскладывает работу на `stored/loss/entropy`
  (`loss + entropy + stored = amount`), а `set_handler()` заменяет
  обработчик канала явно;
- `CompositeAutomaton` (`core41/composite.py`) — автомат из автоматов:
  ёмкость `F/E` складывается, качество (`H`, навык, эффективность) —
  взвешенное среднее нормированных долей по структурной массе; работа
  распределяется между листьями без дублирования (стратегии
  `proportional/even/weakest/strongest/round_robin`), вложенность
  ациклическая с `MAX_COMPOSITE_DEPTH = 8`; `composite_state()`/
  `load_composite_state()` сохраняют состояние и известных детей, но не
  обработчики;
- `DuelWorld` — два автомата, обработчики, давление, окно входа,
  логистическая вероятность успеха;
- `DuelEnv` — Gym-подобный интерфейс `reset/step` для раннего `force`-среза;
- `ArenaEnv` — Gym-подобная среда активной арены: `ArenaMatch`, шесть
  `CORE_ACTIONS`, `info`/`force`, захват и та же награда, что в игре;
  обучение идёт внешним циклом (`auto_learn=False`), чтобы политика не
  обновлялась дважды;
- `ArenaEnvironment` — актор среды: при `with_env=True` по расписанию
  добавляет истощение/передышку, средовой источник болезни
  (`ENV_ILLNESS_INTERVAL`/`ENV_SICKNESS`) и острые раны
  (`ENV_WOUND_INTERVAL`/`ENV_WOUND_DAMAGE`), учитывает сезонность
  (`SEASONS`) и асимметрию (основная сторона получает полный эффект,
  вторая — `ENV_SECONDARY_SHARE`); наблюдаемое расписание отдаётся в
  `Observation.env_pressure/env_season` (включая `illness`/`wound`); имеет
  собственную логистическую экономику с целью, где `goal`/`collapse` —
  события фона, а не конец партии. При
  `with_env=False` среды нет, а признаки нейтральны, поэтому прежняя
  калибровка арены сохраняется;
- `arena.py` — runtime активной арены: `ArenaAgent`, `ArenaMatch`,
  `run_duel_tick`, `check_capture`, формы `force`/`info` и UI-совместимый
  фасад (`force`, `energy_pool`, `health`, `defense`, `w_adopt`, `Q`,
  истории);
- здоровье — отдельное состояние `S`, не энергия: `health ∈ [0, max_health]`,
  смерть при `health <= 0`; урон переполнения после `F=0` идёт в здоровье;
- болезнь — отдельное изменяющееся состояние `sickness ∈ [0, 1]`, не энергия
  и не статический множитель: она влияет на урон, отдых и лечение;
- `Action`, `Observation`, `Transition` — общий контракт агентского слоя;
- `REST` предлагается только когда есть что восстанавливать (`E`, `F`,
  здоровье неполны или есть болезнь). Полностью отдохнувшему агенту no-op
  не предлагается: иначе две стороны могут бесконечно выбирать `REST`, и
  self-play сходится к 100% таймаутов;
- лимит шагов арены — **усечение** (`truncated`), а не победа по остатку
  `(force, health)`. На усечении `winner=None`, а `Transition.done=False`:
  политика не получает выдуманный терминальный `±1.0`.

`core41` не является полным миром: в нём нет кампании, организаций и
кампанийного планировщика. Переходы между формами работы с потерями
(`conversion_report`, `FORM_CONVERSION_EFFICIENCY`) и агрегация составных
автоматов реализованы. Типизированный `payload` тоже реализован
(`core41/payload.py`, `make_payload`/`normalize_payload`/`apply_payload`), но
обработчики арены его пока не читают: `Work.payload` не влияет на исход такта
(см. [`ALGORITHMS.md`](ALGORITHMS.md) §9.1, п. 5).
Здоровье/смерть и секундный клок реализованы как первый рабочий срез, а не как
финальная физиология и не как полный real-time мир.

### 1.2. Здоровье, смерть и множители

Принятая первая модель (константы — `core41/model.py`):

| Параметр | Значение | Смысл |
|---|---|---|
| `HEALTH_MAX` | 100 | старт и потолок здоровья |
| `HEALTH_CRITICAL` | 25 | критический порог (авто-пауза, HUD) |
| `HEALTH_REST_REGEN` | 0.78/тик | отдых при `E > 0` восстанавливает здоровье |
| `HEALTH_STARVE_DECAY` | 0.20/тик | при `E = 0` здоровье падает |
| `HEALTH_DAMAGE_RATIO` | 0.25 | доля переполнения урона, идущая в здоровье |
| `HEALTH_ATTACK_FLOOR` | 0.50 | нижняя граница множителя нападения от здоровья |

Урон сначала поглощается `F`; остаток после `F=0` уменьшает здоровье. Смерть —
`health <= 0`, а не `F=0`: обнулённая сила означает потерю способности влиять,
но персонаж ещё может отдохнуть. `REST` восстанавливает `F`, `E` и немного
здоровья; работа при нулевой энергии ускоряет истощение.

Множители состояния (`health_factors`): `aging`, `illness`, `stress`, `care`.
Их можно задать у `Automaton` или через `ArenaAgent.set_health_factor(...)`:

- истощение: `aging · illness · stress`;
- урон: `aging · illness`;
- восстановление: `care / max(0.25, illness)`.

Значения клампятся в `[0, 10]`. Это позволяет моделировать возраст, болезнь,
уход и стресс без введения отдельных типов энергии.

Болезнь как процесс (`sickness ∈ [0, 1]`, `core41/model.py`):

| Параметр | Значение | Смысл |
|---|---|---|
| `SICKNESS_MAX` | 1.0 | потолок тяжести болезни |
| `SICKNESS_CRITICAL` | 0.75 | порог тяжёлой болезни для UI/авто-паузы |
| `SICKNESS_HEALTH_DECAY` | 1.5/тик | урон здоровью при `sickness = 1` |
| `SICKNESS_DAMAGE_BONUS` | 0.5 | добавка к переполнению урона |
| `SICKNESS_PROGRESS` | 0.004/тик | пассивное прогрессирование |
| `SICKNESS_REST_RECOVERY` | 0.01/тик | восстановление отдыхом |
| `SICKNESS_TREAT_RATE` | 0.08 | снятие болезни действием `TREAT` |
| `CONTAGION_CHANCE` | 0.35 | шанс передачи при `sickness = 1` |
| `CONTAGION_SEVERITY` | 0.50 | доля болезни источника при передаче |
| `SICKNESS_WORK_PENALTY` | 0.60 | снижение работоспособности при `sickness = 1` |
| `SICKNESS_WORK_FLOOR` | 0.40 | нижняя граница множителя работы |

- `infect(severity)` задаёт болезнь, `treat(amount)` снимает её;
- без отдыха болезнь растёт на `SICKNESS_PROGRESS · aging · illness · stress`
  за такт и наносит `SICKNESS_HEALTH_DECAY · sickness · aging` урона
  здоровью (без повторного `illness`);
- отдых снижает болезнь на `SICKNESS_REST_RECOVERY · care / max(0.25, illness)`
  и лечит здоровье;
- переполнение урона после `F=0` умножается на
  `1 + SICKNESS_DAMAGE_BONUS · sickness`;
- успех работы умножается на `work_effectiveness = max(0.40,
  1 - 0.60 · sickness)` в логите `success_probability`; сохранённый навык и
  расход `E` не меняются, `illness` действует только через `sickness`;
- `sickness = 0` по умолчанию не меняет прежнюю калибровку здоровья;
- лечение — шестое действие `TREAT` (`CORE_ACTIONS` из шести): тратит
  `TREAT_ENERGY_FRACTION = 0.10` от `max_energy`, снимает
  `SICKNESS_TREAT_RATE`, при отсутствии болезни бесполезно;
- `TREAT` предлагается политике и в `DuelWorld.legal_actions` только при
  `sickness > 0`, поэтому здоровая дуэль сохраняет прежнюю калибровку;
- `Observation` содержит `self_sickness`/`opponent_sickness`; BDI-политика
  видит их и признак `is_treat`, QTable включает болезнь в ключ состояния;
- источник болезни — явное `--sickness`/`infect()`; после успешного
  `force`-контакта возможна асимметричная передача:
  шанс `CONTAGION_CHANCE · sickness`, тяжесть
  `CONTAGION_SEVERITY · sickness`; `info`, мёртвый получатель и максимум
  болезни передачи не дают;
- средовой резервуар болезни и острые раны реализованы в
  `ArenaEnvironment` (первый срез §2.3.5); кампанийная передача болезни —
  контакт в одном узле (`CAMPAIGN_CONTAGION_CHANCE`/
  `CAMPAIGN_CONTAGION_SEVERITY`); устойчивые раны с отдельным состоянием
  реализованы срезом A2 (`wound`: прогрессируют, снижают работу, лечатся
  отдыхом и `TREAT`);
- `health`/`sickness` — состояние персонажа: `condition_state()`/
  `load_condition()` переносят его между партиями, `reset_state()` остаётся
  жёстким сбросом. `GameApp.progress()` сохраняет текущие `health_*`/
  `sickness_*`, `GameScene` восстанавливает их после перемотки тика; старые
  сейвы используют начальное `sickness`;
- кампанийный `WorldEngine` получил дневной срез §2.3.4: у героя и персонажей
  есть `health/sickness/alive`, `end_day()` прогрессирует болезнь, смерть
  героя наступает при `force <= 0` и завершает кампанию, смерть персонажа
  запрещает действия с ним (здоровье и болезнь — условия BDI, ведущие к
  падению силы),
  `power`/`cohesion` узла не выше `0.05` два дня подряд — распад организации
  (полный ноль — сразу), а низкая репутация/легитимность — смена роли, не
  поражение. Условия сохраняются в `to_dict()`/`load_snapshot()`;
  `WorldScreen` показывает `H` и болезнь, панель поля боя — бар болезни.

Начальная болезнь задаётся через `--sickness 0..1`
(или раздельно `--sickness-rl`/`--sickness-ai`), `MatchEngine(sickness=...)`,
`ArenaMatch(sickness_rl=..., sickness_ai=...)` или
`BattlefieldModel(sickness=...)`.

Калибровка дуэльного среза закреплена экспериментом
`experiments/exp_health_calibration.py` (N=200, 2000 тактов, QTable
против BDI). После среза A9 (одновременный такт, дешёвая разведка, туман)
действуют `0.25` урона, `0.20` голода, `0.78` отдыха и `CAPTURE_STREAK = 36`:
контрольное плечо без среды даёт 58.5% смертей, 23.5% захватов и 18.0%
таймаутов при медиане 439 тактов; голод — 22.9% урона. С активной средой
(`with_env=True`, `goal`/`collapse` — события фона, а не конец партии) —
67.0/32.5/0.5% при медиане 345, `goal` в 60% партий (медиана 311),
коллапсов нет. Для активной игры действуют отдельные полосы: смерть
55–90%, захват 10–35%, таймаут 0–20% (наблюдается 0–1%). Диагностическое
плечо без тумана (`--no-fog`, N=100) проходит полосы по контролю
(`53.0/24.0/23.0`), но активный захват даёт 39% — известная чувствительность
диагностического плеча. Калибровка с болезнью после смены семантики
переснята: `--sickness 0.25/0.50/0.75` дают 75/25/0, 71/29/0 и 66/34/0
при медиане 354–362 и голодном уроне 15.9–19.4%. Целевые полосы, таблица и
команды повторной проверки — в
[`WORLD_CORE_MODEL.md`](WORLD_CORE_MODEL.md), §2.3.2–2.3.3.

### 1.3. A9: одновременный бой, туман и разведка

Активная арена (`ArenaMatch`, `ArenaEnv`, `run_duel_tick`) разрешает такт
одновременно:

- оба действия выбираются и оплачиваются по снимку начала такта;
- успех, сопротивление, урон и лечение считаются от этого снимка, эффекты
  применяются атомарно; убитый в этом такте боец всё равно успевает ударить;
- здоровье влияет на нападение:
  `attack_effectiveness = HEALTH_ATTACK_FLOOR + (1 - HEALTH_ATTACK_FLOOR) *
  H / H_max`, поэтому живой боец всегда сохраняет не менее `0.50`;
- `F` — не только запас прочности, но и пропускная способность: работа за
  такт не превышает `F * duration * FORCE_WORK_RATIO`;
- `Work.duration` реализует подготовку: силовой удар с `fraction >= 0.7`
  занимает два такта, первый из них — `WAIT`/charge. Подготовка видна
  противнику (`opponent_busy`, `opponent_pending_form`,
  `opponent_pending_fraction`) и даёт `CHARGE_DAMAGE_BONUS` к урону.

Наблюдаемость частичная (туман включён всегда, `fog=True`):

- скрыты `E/H/sickness/wound` противника; видны `F`, давление, открытость,
  защита и подготовка;
- `Intel` (`core41/intel.py`) хранит оценки скрытых полей, уверенность и
  свежую слабую точку. Уверенность затухает за такт без разведки;
- `info` — дешёвая разведка (`INFO_COST_FACTOR = 0.60`), не наносит прямого
  урона, но сильнее давит на цель. Успех раскрывает скрытые поля и ставит
  `weak_point = 1.0` на `INTEL_WEAK_POINT_TICKS`; провал лишь немного
  повышает уверенность;
- `force` по свежей слабой точке получает `INTEL_ATTACK_BONUS` к логиту
  успеха и `INTEL_DAMAGE_BONUS` к урону; бонус расходуется успешным ударом.

`DuelWorld`/`DuelEnv` остаются легаси-срезом с последовательным
разрешением: новые механики к ним не применяются. Точные формулы — в
[`ALGORITHMS.md`](ALGORITHMS.md), §5–6.

### 1.4. Реальное время

`core41/clock.py` содержит `SimulationClock` — первый срез реального времени:

- базовый тик — `1.0` секунды (`BASE_TICK_SECONDS`);
- скорости — пауза, `1x`, `2x`, `4x`, `8x`, `16x` (`SPEEDS`);
- `advance(dt)` копит дробные тики и возвращает число целых тактов;
- пауза сохраняет выбранную скорость и возвращается к ней при `resume()`;
- авто-пауза (`auto_pause=True`) срабатывает на завершении партии и при
  здоровье `H <= 25` (`HEALTH_CRITICAL` в `core41/model.py`);
- догон ограничен `MAX_CATCHUP_TICKS = 64`, лишние тики отбрасываются и
  считаются в `dropped_ticks` — окно не «зависает» после сворачивания;
- при потере фокуса `GameApp.run` пропускает отрисовку, но продолжает
  `update`, то есть симуляция идёт в фоне.

Активная арена (`GameApp`) использует этот клок: `--speed 1|2|4|8|16`,
`--no-auto-pause`. Кампания использует гибрид: дневная граница плюс
внутридневные слоты (`WorldEngine.tick()`), очередь намерений
(`campaign/planner.py`) и фон/оффлайн-догон (`campaign/clock.py`); срез 2
(A4, 2026-10-31) добавил приоритеты, отмену по условию и осмысленную
политику автономных персонажей. Открыт production-планировщик сквозного
цикла игрока.

### 1.5. `agents/` — политики и адаптивный агент

- `BDIPolicy` — BDI-политика с убеждениями/желаниями/намерениями и линейной
  TD-оценкой; обновляется online. Кампанейный срез использует отдельный
  набор `campaign_weights`: аренные веса поощряют отдых, из-за чего baseline
  всегда завершал день, а кампанейский приор (`campaign_weights_from()`)
  делает `END_DAY` дорогим, пока есть бюджет действий;
- `QTablePolicy` — табличный baseline;
- `RandomPolicy` — baseline для сравнения;
- `PolicyAgent` — совместимый мост к `warfare_support.Agent` для легаси-тестов и
  экспериментов; активные сцены его больше не создают;
- `agents.train` — CLI обучения на `ArenaEnv` (легаси-срез — `--env duel`).

`PolicyAgent` сохраняет API `warfare_support.Agent` (`force`, `energy_pool`,
`sense`, `form_intention`, `rest_if_starving` и т.д.), поэтому старые тесты и
эксперименты можно запускать без переписывания. Активная арена использует
`ArenaAgent` и одну универсальную энергию.

**Владение обучением (принято 2026-11-27):** игровые NPC учатся в Soar RL;
`agents/` остаётся полигоном арены, `CampaignEnv` и офлайн-бенчмарков. Одно
игровое решение не учат два владельца одновременно: внешняя политика рядом
допустима только для сравнения и отката.

---

## 2. Что изменилось в игре

Активные сцены (`game_engine` и RTS в `view/`) работают на `core41`:

- `game_engine.MatchEngine` создаёт `ArenaMatch`; RL-сторона — `QTablePolicy`
  (Q-learning), BDI-сторона — `BDIPolicy`. `PolicyAgent`, `RLAgent` и
  типизированная энергия в игровой поток не входят;
- RTS-сцена `view/` создаёт `ArenaAgent`; человек управляет своей стороной,
  противник использует `BDIPolicy`;
- дуэль в RTS идёт через `core41.run_duel_tick`, захват — через
  `core41.check_capture`;
- `UtilityAI` больше не создаётся в игровом потоке; он остаётся в
  `warfare_support.py` как baseline, а полный легаси-движок — в
  `experiments/simulation.py` (его использует `tests/test_canon.py`).

`warfare_support.check_capture` сохраняет необязательные метки победителя
(`winner_rl`, `winner_ai`) для легаси-тестов. Активные сцены используют
`core41.check_capture`, а `warfare_support.py` не импортируется из
`game_engine.py` и `view/`.

Обучение в игре:

- `ArenaMatch` обновляет обе политики после каждого такта (`auto_learn=True`);
- `ArenaEnv` по умолчанию создаёт матч с `auto_learn=False`: действия
  выбирает и `Transition` обрабатывает внешний цикл обучения;
- `BattlefieldModel` обновляет BDI-политику противника после дуэли;
- награда — реальный урон и потери сторон плюс терминальный бонус
  (`advantage_cost` по умолчанию): восстановление `E/F/H` не оплачивается,
  потраченная энергия стоит `0.10·ΔE/E_max`, снятие своей болезни —
  `+1.0·Δsickness`, заражение противника — `+0.5·Δsickness`, победа `+1.0`,
  поражение `-1.0` (`reward_delta`, `terminal_reward` в `core41/arena.py`);
  профиль `legacy` сохраняет прежнюю формулу для старых прогонов.

Это online-обучение на коротких партиях. Оно не заменяет офлайн-тренировку и
не гарантирует сильную политику.

---

## 3. Как обучить политику

Из корня репозитория:

```bash
venv/bin/python -m agents.train --episodes 500 --seed 0
```

По умолчанию обучение идёт в `ArenaEnv` — той же среде, что активная арена
(`force`/`info`, `TREAT`, захват). Горизонт арены по умолчанию — 2000 шагов:
на 160 шагах захват (20 тактов доминирования) почти не успевает случиться, и
self-play выглядит как 100% ничьих. Ранний `force`-срез доступен явно:

```bash
venv/bin/python -m agents.train --episodes 500 --seed 0 --env duel
```

Дневной кампанейный срез (проблема готовности №6) выбирается флагом
`--env campaign`: там один агент без оппонента и без self-play, действие —
`CampaignAction` (`END_DAY`, `TREAT_SELF` и ordinary-ходы `WorldEngine` по
всем доступным адресатам), награда — `campaign_reward()` из дельт
положения/организации/здоровья/болезни с терминальным бонусом исхода ±1.0;
горизонт 30 дней — усечение обучения, а не поражение. Мир по умолчанию
работает в бесконечной рамке (`infinite=True`), а нарративный финал задаётся
`end_storyline()`.

```bash
venv/bin/python -m agents.train --episodes 100 --seed 0 --env campaign \
    --policy bdi \
    --world tests/fixtures/content/configs/worlds/agora_world.json
```

`--world` задаёт JSON-мир явно; без флага `CampaignEnv` берёт
production-мир `configs/worlds/agora_world.json`. Компактный тестовый мир
на 43 узла лежит в `tests/fixtures/content/` и удобен для быстрых прогонов.

Флаг `--campaign-career` (только для `--env campaign`) пробрасывает
`career_actions=True` в `CampaignEnv`: карьерные действия `seek_promotion`,
`request_transfer`, `resign` открываются в `legal_actions()`, и политика
учится менять должность сама (готовность A3). По умолчанию флаг выключен —
пространство действий остаётся прежним, чтобы не ломать существующие
чекпойнты; карьерный чекпойнт несёт те же признаки, но посещает новые коды
действий. Проверка проброса — `tests/test_core41.py::test_train_campaign_career_flag_opens_career_space`.

Кампанейные наблюдения проходят через `campaign_features()` (22 слота:
18 прежних, код действия, рана героя `wound` и два env-слота — фиксированные
значения для совместимости длины с аренным вектором), поэтому `bdi`/`mlp`
различают `inspect` и `build_network`; для таблиц есть отдельный вид
`qtable-campaign` — его ключ строится из дневных разрядов и не смешивается
с аренной Q-таблицей.
Персонаж кампании — `CampaignActor` на том же ядре: `E` — дневной бюджет
действий (`CAMPAIGN_ENERGY_MAX / actions_per_day` на действие), `F` —
`standing` (0..1), `H`/`sickness` — общие с ареной. `actions_left` остаётся
проекцией `E`, поэтому старый UI/сейвы совместимы, а наблюдение отдаёт
`energy/max_energy/force/max_force`.
`WorldEngine.projection_view()` (`campaign/projections.py`) отдаёт сырые
`F/E/H` и легаси-имена в одном стабильном виде; `standing` — алиас `F`,
`influence/favor/evidence` — состояния/права/обязательства, а не второй
бюджет действий. Снимки мира и кампании автоматов несут
`SCHEMA_VERSION = 3`; старые читаются как v0, будущие отвергаются.
`CampaignEnv(target_mode="all")` открывает действия по всем узлам (по
умолчанию), `target_mode="first"` сохраняет прежний узкий режим. Потеря
должности без замены завершает эпизод нейтральным исходом, а не оставляет
состояние с единственным `END_DAY`. Персистентность среды:
`CampaignEnv.state_dict()/load_state_dict()` сохраняют снимок мира, сид,
горизонт и `target_mode`.

Навыки профиля растут от практики: `WorldEngine.execute()` после действия
добавляет прирост в навыки домена цели (или домена действия), успех —
`CAMPAIGN_SKILL_GAIN`, провал — `CAMPAIGN_SKILL_FAILURE_GAIN`, с
насыщением к `CAMPAIGN_SKILL_CAP`. `aptitudes` и доступные предметы
пересчитываются, поэтому стартовый профиль может дорасти до требований
`seek_promotion` и вышестоящих должностей. Карьерные действия в
`CampaignEnv` по умолчанию исключены из `legal_actions()`: повышение — это
решение игрока/UI, а не автоматический шаг политики. Флаг
`career_actions=True` открывает их для калибровки карьерной политики;
`CampaignEnv.state_dict()` сохраняет флаг вместе с `target_mode`.
`office_options()` отдаёт `competition` — детерминированную очередь
кандидатов; если лучший соперник сильнее игрока по навыку, репутации и
связям, карьерное действие недоступно и не тратит ресурсы (§2.3.4, №29).
Очередь обновляется блоками `labor_market.refresh_days`, ротируется между
поколениями и уважает `structure_quota`/`quota`; публичное API —
`vacancy_board()`. Стратегии узлов читаются из `strategies_path`
(`campaign/node_strategy.py`), прогресс сохраняется в
`node_strategy_state` и виден через `strategy_progress()`. Калибровка
кампании получила `--drift-scale`, `--deadline`, `--dismissal-standing`,
`--dismissal-legitimacy`, `--collapse-grace`; все они переопределяют
конфиг мира только на время прогона.

Влияние и связи — политическая проекция `E`, а не второй бюджет:
`WorldEngine._apply_daily_income()` каждый день возвращает
`CAMPAIGN_INFLUENCE_INCOME + CAMPAIGN_INFLUENCE_PER_AUTHORITY * authority`
влияния и `CAMPAIGN_FAVOR_INCOME + CAMPAIGN_FAVOR_PER_STANDING * standing`
связей, пока герой жив и занимает должность. Доход растёт с должностью и
репутацией, поэтому высокая роль действует чаще, но `E` остаётся
ограничением; без дохода стоимость действий съедала ресурс за 2–3 хода.

Сюжетная глава задаётся блоком `storyline` в конфиге мира (`min_day`,
`deadline_day`, `win.standing_at_least`, `lose.standing_at_most` +
`lose.days`). `WorldEngine._check_storyline()` проверяет правила на границе
дня: ранний провал — несколько дней подряд ниже порога доверия, а в
`deadline_day` глава заканчивается `win`, `lose` или `neutral`. Без блока
мир остаётся бесконечным; сюжет может ссылаться на исход через
`world_outcome`, поэтому UI и `CampaignEnv` видят один и тот же финал.
Счётчик `storyline_days` входит в снимок мира и в наблюдение среды.

Очередь намерений (`campaign/planner.py`, срезы 1–2 real-time-
планировщика §7 №31): `WorldEngine.schedule_intent(due_day, kind, ...)`
откладывает событие на будущий день, `IntentQueue` исполняет его в начале
`end_day()` до хода ИИ (сортировка: день → приоритет ↓ → вид → источник →
актёр), а очередь входит в снимок мира. Виды: `message` (только журнал) и
`contact`. У намерений есть `priority` (`PRIORITY_MIN..PRIORITY_MAX = 0..9`)
и `cancel_when` — условие отмены по легаси-полям актёра
(`condition_holds`: `lt/le/gt/ge/eq/ne`; неизвестное поле не отменяет).
`IntentQueue.cancel(**criteria)` снимает намерения реактивной логикой.
Персонаж с `autonomous: true` и `autonomy_period` сам назначает контакты;
политика `_autonomy_intent` выбирает ветку (`reconcile` при affinity ≤ −0.2
с приоритетом 1, `rapprochement` при affinity ≥ 0 и trust ≥ 0.35, иначе
`probe`), исход бросается общей `campaign_success_chance`
(`AUTONOMY_BASE_CHANCE = 0.6`, форма `info`, защитник — структура): успех —
позитивные эффекты (+0.02/+0.01), провал — зеркало вдвое слабее; контакт
аннулируется при affinity > 0.8 к моменту исполнения. По умолчанию автономия
выключена, баланс существующих миров не меняется. `CampaignEnv` отдаёт число
планов в `info["intents"]`, а `WorldScreen` показывает `планов N` в шапке.
Очередь ограничена `MAX_INTENTS = 64` и отбрасывает самые далёкие события.
Граница управления — `campaign/control.py` (`DirectiveBook`): игрок задаёт
`autonomy/intentions/beliefs/desires/work_queue` со сроком, `autonomy`
приостанавливает контакты, `intentions` подменяет ветку, а истёкшая
директива возвращает персонажа к своей политике. Директивы входят в снимок
мира.

Ценности и коалиции (`campaign/values.py`, `campaign/coalitions.py`, §2.14).
Предательство по умолчанию разрешено и оплачивается отношениями,
репутацией и обязательствами; жёсткий запрет задаётся только блоком
`values` на действии (`forbid`, `require_any`, `threshold`, `betrayal`).
`WorldEngine.value_check()`/`value_view()` используют `value_ids` профиля
(главная ценность сильнее поддерживающей) и `values` узла; проверка стоит в
`validate()` и выборе действия ИИ. `CoalitionBook` считает силу пары из
взаимных осей и обязательств, формирует связку после `form_days` и
распускает после `decay_days`/выбытия участника; внутри активной коалиции
`_ai_score()` получает небольшой бонус сотрудничеству. Блок `coalitions`
выключен по умолчанию; журнал, давление и id входят в снимок мира.

Отношения влияют на работу (`campaign/relations.py`): `relation_effect()`
складывает оси `affinity/trust/fear/respect` с весами по форме (`force`:
`fear/respect` положительны, `trust` отрицателен; `info`: `trust/affinity`
положительны, `fear` отрицателен), ограничивает вклад `0.20` и берёт
направление `R_target→actor`. `WorldEngine._action_chance()` добавляет
сдвиг к авторскому шансу до ядрового смешивания, поэтому отношения не
заменяют `F/E` и сопротивление. Обязательства — `campaign/obligations.py`
(`ObligationLedger`): `creditor/debtor/kind/amount/due_day/status`,
`WorldEngine.add_obligation()`/`fulfill_obligation()`/`obligation_view()`;
исполнение повышает доверие кредитора к должнику, а первый день просрочки
снижает его и уменьшает шанс переговоров и силу коалиционной пары
(`breached_day`, `obligations.overdue`, `coalitions.overdue_penalty`).
Журнал и дата нарушения входят в снимок мира.
Карточка структуры показывает оба направления отношений через
`asymmetry_rows()` (`вы → цель` / `цель → вы`).

Успех действия использует именованные коэффициенты
`DEFAULT_SUCCESS_COEFFICIENTS` (`core41/model.py`): `intercept`, `skill`,
`authority`, `resistance`, `open`, `env`, `intel`, `amount`. Действие
переопределяет их в `success.coefficients`/`success_coefficients`
(`campaign/success.py`, `resolve_success_coefficients()`); неизвестные
ключи игнорируются, значения ограничены `[-10, 10]`. Исход остаётся
бинарным (`roll < chance`), но результаты и события несут `chance`, `roll`
и `margin = chance − roll` для калибровки.

Экономика (`campaign/economy.py`) остаётся на одной `E`.
`conversion_quote()`/`price_for_effect()` дают цену и аддитивные
`loss/entropy/stored`; `maintenance_cost()`/`repair_quote()` —
поддержание и ремонт; `scaled_cost()`/`scaled_effect()` — масштаб по
уровню, силе и сопротивлению. `WorldEngine.economy_view()` показывает
источники/стоки, бедность и проекции ресурсов; `_apply_economy_day()`
применяет блок `economy` на границе суток и по умолчанию ничего не
меняет. `rest_player()`/`request_help()`/`take_credit()`/`repair_player()`
— клапаны бедности: отдых тратит действия, помощь создаёт `favor`,
кредит — `debt` со сроком и процентом, ремонт — явный расход `E`.
Деньги — сохранённая энергия (`exchange_quote("wealth","energy")` с
потерей), информация — сигнал, влияние/связи — права/состояния; прямого
обмена с `E` у них нет. `nature_yield()` считает сезонную работу природы
и возвращает часть в казну узла.

Журнал и масштаб (§2.13). `campaign/logbook.py` размечает события
(`debug/info/notice/critical`), отдаёт `log_view()` без мутации исходного
списка, `digest()`/`summary_text()` для сводки и `compact()`, который
сохраняет критические записи и недавнюю историю. `WorldEngine.log_view()`,
`log_digest()`, `log_stats()` и `critical_pause_reason()` — публичное API;
`background_pause_reason()` в `campaign/clock.py` учитывает причины из
блока `logging.pause`. `campaign/lod.py` задаёт три уровня детальности по
иерархии `parent`/`children`/`links`; `WorldEngine.lod_view()`/
`scale_view()` показывают профиль и стоимость тика. LOD, сжатие журнала и
авто-пауза по пользовательским событиям включаются конфигом (`lod`,
`logging`), по умолчанию старые миры ведут себя как раньше. Снимок хранит
`log`/`log_trimmed`; LOD-профиль и `tick_stats` — производные.

Типизированный payload (`core41/payload.py`). `Work.payload` — неизменяемый
кортеж пар с видом `kind`: `item`, `evidence`, `order`, `info`, `force`.
`make_payload()`/`normalize_payload()` проверяют обязательные поля и
отвергают опечатки; `apply_payload()` применяет нагрузку к
`Automaton.state` (предметы, свидетельства, приказы, сведения), не меняя
`E/F/H`. Payload без `kind` остаётся непрозрачным для собственного
обработчика; при ошибке схемы работа всё равно принимается, а причина
попадает в `payload_error`.

Обучение по умолчанию идёт в self-play: обе стороны получают собственный
`Transition` и обновляют свои политики. Отключить обучение противника можно
флагом `--no-self-play`; тогда он остаётся фиксированным спарринг-партнёром.

После обучения CLI по умолчанию играет held-out матрицу силы: политика
против `bdi`, `qtable`, `random` и `mlp` на отдельных seed'ах, без
обновления весов. По умолчанию оценка детерминированная (`explore=False`);
`--eval-explore` включает тот же исследовательский режим, в котором
политика играет в арене и учится. Детерминированные политики могут
уходить в затяжные ничьи, поэтому для production-выбора аренного
чекпойнта полезны обе матрицы. Параметры:

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
    --eval-episodes 50 --eval-seed 100000 \
    --eval-opponents bdi,qtable,random,mlp \
    --out saves/bdi.json --eval-out saves/eval.json
```

`--eval-episodes 0` выключает оценку. Матрица также доступна из Python:
`agents.train.evaluate(policy, opponent, ...)` и
`agents.train.evaluate_matrix(policies, opponents, ...)`. Оценка никогда не
вызывает `observe()` и не меняет веса.

Перед held-out матрицей `qtable`/`mlp` без чекпойнта **прогреваются** на
отдельном потоке seed'ов (`--eval-baseline-episodes`, по умолчанию 50):
иначе их строка измеряла бы случайную инициализацию, а не baseline. Прогрев
идёт против стабильного `bdi`, не касаясь основной политики и eval seed'ов;
в строке появляются `trained_episodes` и `policy_source` (`warmup`/
`builtin`). Готовый чекпойнт можно передать явно и отключить прогрев:

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
    --eval-episodes 50 --eval-opponents bdi,qtable,random,mlp \
    --eval-checkpoint qtable=saves/qtable.json \
    --out saves/bdi.json --eval-out saves/eval.json
```

`--eval-baseline-episodes 0` оставляет baseline нетренированным (строка
честно помечается `policy_source: builtin`, `trained_episodes: 0`).

С сохранением весов:

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 --out saves/bdi.json
```

CLI печатает JSON со статистикой (`wins`, `losses`, `draws`, `win_rate`,
`policy_updates`, `opponent_updates`, `resumed_from`, `eval`). `BDIPolicy`
умеет `save/load`; все политики — `state_dict/load_state_dict`.
`agents.load_policy(path)` читает `kind` из файла и возвращает `BDIPolicy`,
`QTablePolicy`, `MLPPolicy` или `DuelMLPPolicy`.

Продолжить обучение с чекпойнта можно флагами `--resume`/`--resume-opponent`
(проблема готовности №5). `--resume` относится к обучению и остаётся явным:
случайный чекпойнт из `checkpoints/` не должен незаметно менять эксперимент.

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
    --resume saves/bdi.json --resume-opponent saves/qtable.json \
    --out saves/bdi.json
```

Доменная рандомизация (проблема готовности №7): `--domain-randomize` берёт
перед каждым обучающим эпизодом новый домен — профили арены, стартовую
болезнь сторон, множители health-факторов (`arena`) или джиттер навыков и
болезнь героя (`campaign`). Диапазоны задаются флагами; жеребьёвка
детерминирована `--seed` (отдельный rng с солью 7919), поэтому запуск
воспроизводим. Для `--env duel` флаг честно игнорируется (легаси-срез без
доменных параметров, в статистике `domain_randomize: false`):

```bash
venv/bin/python -m agents.train --episodes 2000 --seed 0 \
    --domain-randomize \
    --profiles CANON,ZEALOT,ORTHODOX \
    --sickness-min 0.0 --sickness-max 0.6 \
    --health-factors aging,illness,stress,care \
    --health-min 0.75 --health-max 1.25 \
    --skill-jitter 0.25          # только для --env campaign
```

Held-out оценка по умолчанию идёт на фиксированном каноническом домене —
иначе матрица силы несравнима между запусками. Явный
`--eval-domain-randomize` усредняет оценку по распределению доменов
(строки матрицы получают `domain_randomized: true`; для `--env duel` флага
нет, потому что домены там не применяются). Для `--env campaign` held-out
оценка — одна строка «политика против мира» (`opponent: "world"`): оппонента
в кампании нет, и матрица из одинаковых строк была бы шумом. Неизвестные
имена профилей и health-факторов отвергаются с `ValueError`.

В общем учёте кампании усечение горизонта (`truncated`) — ничья
(`winner: None`), а не поражение; терминальный `lose` остаётся поражением
только при гибели героя/распаде организации по правилам `WorldEngine`.

Загрузить чекпойнт в активную сцену можно явно:

```bash
python3 main.py --checkpoint saves/bdi.json
python3 main.py --arena --checkpoint saves/bdi.json
python3 main.py --health-factors aging=1.5,illness=2,care=0.8
python3 main.py --sickness 0.5    # начальная болезнь 0..1
python3 main.py --speed 4          # 1x/2x/4x/8x/16x
python3 main.py --no-auto-pause    # отключить авто-паузу
```

Production-автопоиск (P2, `agents/checkpoints.py`): если `--checkpoint` не
задан, игра сама берёт чекпойнт из каталога `checkpoints/` (или
`OZVERING_CHECKPOINT_DIR`, или `--checkpoints-dir`). Порядок — `best.json`,
`latest.json`, затем самый свежий `*.json` по `mtime`. Файл должен быть
JSON-объектом известного вида (`bdi`/`qtable`/`mlp`/`duel-mlp`) и не новее
своей версии (`CHECKPOINT_VERSION` для базовых политик,
`DUEL_CHECKPOINT_VERSION` для duel-MLP); битые и чужие файлы пропускаются,
поэтому испорченный
`best.json` не ломает запуск. Явный `--checkpoint` всегда важнее автопоиска,
`--no-auto-checkpoint` возвращает прежнее поведение «всегда новая BDI», а
`--list-checkpoints` печатает найденное без открытия окна:

```bash
python3 main.py --list-checkpoints
python3 main.py --arena --list-checkpoints --checkpoints-dir saves/
python3 main.py --no-auto-checkpoint            # игнорировать checkpoints/
```

Тот же автопоиск работает для автопилота кампании (`main.py --view`):
`App(checkpoint=...)` передаёт путь в `WorldScreen`, а битый файл
логируется и заменяется свежей BDI, не роняя игру. Аренный чекпойнт
(`duel-mlp`) валиден для `load_policy`, но не читает `CampaignObservation`,
поэтому проверяется контракт `supports_campaign` **до** первого `act()`:
автопилот берёт BDI и пишет причину в сообщение экрана. Любая ошибка
политики останавливает автопилот, а не игровой цикл.

```python
from agents import load_policy
from core41 import ArenaAgent

policy = load_policy("saves/bdi.json", seed=0)
agent = ArenaAgent("player", policy=policy, seed=0)
```

Старый `PolicyAgent` по-прежнему умеет `load_policy("saves/bdi.json")` для
легаси-моста. Оценка качества загруженной политики есть в
`agents.train.evaluate`; `--save-best` выбирает лучший held-out чекпойнт во
время обучения, а `agents/checkpoints.py` находит его при запуске игры.

---

## 4. Контракт наблюдения и действия

```text
Observation: F/E/H свои и противника, давление, окно входа, время, формы,
             уверенность разведки, слабая точка, занятость/подготовка
Action:      REST | WAIT | TREAT | WORK(form, fraction), form = force | info
Transition:  observation, action, reward, next_observation, done, next_actions
```

`ArenaAgent` — это автомат плюс политика. Он не хранит типизированную
энергию: `energy_pool` — проекция единственного `E`, а `form` выбирает канал
работы. `Policy`-объект должен уметь:

- `act(observation, actions, explore=True) -> Action`;
- `observe(transition) -> None`;
- `state_dict()/load_state_dict()` для сохранения.

Этого достаточно для подключения будущей нейросетевой политики без изменения
игрового цикла.

### Ёмкость политик и версии чекпойнтов (проблемы готовности №4–№5)

Активный набор политик в `agents/policies.py`:

| kind      | ёмкость                          | обучение                        | роль                    |
|-----------|----------------------------------|---------------------------------|-------------------------|
| `bdi`     | линейные веса 22×6               | online градиент по признакам    | baseline AI             |
| `qtable`  | таблица, ключ 12 полей           | tabular Q(λ)-подобный TD        | baseline RL             |
| `mlp`     | tanh-hidden=16                   | online TD(0) + target-сеть      | function approximation  |
| `duel-mlp`| 30 признаков, tanh-hidden=24     | online TD(0) + target-сеть      | аренный production-агент|
| `random`  | нет весов                        | нет                             | спарринг/нижняя граница |

`MLPPolicy` использует те же 22 признака, что `BDIPolicy`, совместима с
`ArenaEnv`/`DuelEnv` и не требует PyTorch; `bdi`/`qtable` остаются
baseline. Двадцатый и двадцать первый признаки — наблюдаемое расписание
среды (`env_pressure`/`env_season`); в кампании они нейтральны. Двадцать
второй (срез A1) — открытое окно уязвимости среды `env_window` (0/1):
собственный интерес `ArenaEnvironment`; вне env-актора и в кампании — 0.0.
Девятнадцатый
признак — стабильный код действия (`action_feature_code()`): без него в
кампании `inspect` и `build_network` давали одинаковый вектор, потому что у
обоих `fraction=0`.

Формат чекпойнта версионирован: `CHECKPOINT_VERSION = 3` пишется в поле
`version` каждого `state_dict()`; файлы без поля трактуются как v0
(`checkpoint_version()`). Миграции при загрузке:

- v0 `QTablePolicy` — легаси-ключи 8/10 → 12 полей (отсутствующие
  sickness-поля заполняются нулём, коллизии усредняются). Ключи v1→v3 не
  менялись: код действия уже входит в ключ отдельным полем.
- v0/v1/v2 `BDIPolicy` — короткий вектор веса дополняется нулями до 22
  (v2→v3: добавлен 22-й слот `env_window`).
- v1/v2/v3 `MLPPolicy` — строки `weights1` 18/19/21→22 дополняются нулями,
  поэтому выученные веса сохраняются; старый чекпойнт без target-сети
  копирует online-веса в target, а не оставляет случайную инициализацию.
- `duel-mlp` версионируется отдельно — `DUEL_CHECKPOINT_VERSION = 5`.
  Срез A9 расширил вектор с 26 до 30 признаков (туман, слабая точка,
  подготовка, статистика оппонента), поэтому `v4/26` дополняется нулями до
  `v5/30`. Production-файл `checkpoints/duel_mlp_production.json` обучен
  заново под `advantage_cost` (seed 1, 500 эпизодов, best-эпизод 400,
  `updates=135780`); в нём обучены все 30 признаков, слотов-заглушек нет.
  Матрица N=50 (живая арена, seed 100000): `bdi 33/0/17`,
  `qtable 39/10/1`, `random 50/0/0`; независимый seed 200000 —
  `bdi 34/0/16`, `qtable 35/12/3`, `random 50/0/0`. Воспроизведение на
  seed 2 слабое (`bdi 0/14/16`), поэтому чекпойнт выбран по held-out;
  подробности — `ALGORITHMS.md` §6.7 и §8.6.

`load_policy` отказывается читать файлы с версией выше поддерживаемой.
Старые шкалы и ранние сейвы при этом не ломаются: миграция происходит только
в памяти загруженной политики.

---

## 5. Ограничения и следующий шаг

- `warfare_support.py` всё ещё использует контекстные фазы `WATER/FIRE/EARTH`;
  это ядро warfare-модулей и baseline, но не активный игровой поток.
- `core41.arena` — дуэль/арена, а не мир. Кампания теперь использует
  `CampaignActor` с теми же `E/F/H`: `E` — дневной бюджет действий, `F` —
  `standing`, `H`/`sickness` — общие с ареной. Организационные шкалы
  (`power/cohesion/...`) остаются легаси-проекциями мира и не смешиваются с
  ареной; `CampaignEnv` (проблема №6) подключает их к обучению отдельной
  средой.
- Здоровье/смерть откалиброваны для дуэльного среза; болезнь, контактная
  передача и лечение реализованы в `core41` как процесс и шестое действие
  `TREAT`. `health`/`sickness` сохраняются в сейве и переносятся через
  `condition_state()`. В кампании есть дневной срез болезни, смерти,
  grace-распада организации, смена роли и бесконечный горизонт. Средовой
  резервуар болезни и острые раны закрыты первым срезом; устойчивые раны
  реализованы срезом A2 (`wound`). UI показывает `H` и `sickness`; открыт
  production-планировщик сквозного цикла игрока (очередь намерений, слоты и
  `tick()` уже есть).
- `illness`-множитель и `sickness` сосуществуют осознанно: `illness` задаёт
  чувствительность процесса и общий урон, но не удваивает урон от текущей
  `sickness`. `SICKNESS_*`, `TREAT_ENERGY_FRACTION` и `CONTAGION_*` входят в
  `CALIBRATABLE`; болезнь сторон задаётся `--sickness-rl`/`--sickness-ai`.
- Реальное время есть в арене (`SimulationClock`); в кампании появился
  ограниченный фоновый/оффлайн-догон (`campaign/clock.py`) и срезы 1–3
  планировщика — очередь намерений с приоритетами, отменой по условию и
  политикой автономных персонажей (`campaign/planner.py`), а также
  внутридневное исполнение: `WorldEngine.tick()` проигрывает очередь слотов
  текущего дня без сдвига суток, `end_day()` — полный цикл суток
  (долги → ИИ-ход → дневной дрейф) с защитой от двойного исполнения
  намерений (`campaign/world.py`, задача A5 оси A). Production-планировщик
  (сквозной игровой цикл игрока поверх этих примитивов) — открыт.
- Актор среды `ArenaEnvironment` есть в новом runtime: при `with_env=True`
  он по расписанию добавляет истощение/передышку (`ENV_EVENT_INTERVAL`/
  `ENV_RELIEF_INTERVAL`), учитывает сезонность и асимметрию, а
  `ArenaMatch`, `MatchEngine` и `BattlefieldModel` выставляют `env`
  реальным объектом. `ArenaEnv` по умолчанию `with_env=True`
  (train/serve alignment), `--no-with-env` — контрольное плечо. У среды есть
  собственная экономика и цель: `goal`/`collapse` — события фона, которые
  меняют `work_bonus` и поддержку, но **не** завершают партию; дуэль идёт до
  смерти, захвата или лимита шагов. Это рабочий срез, а не полная экономика
  среды: полноценная стратегическая политика среды
  (`force/defense/in_open`) остаётся открытой; устойчивые раны бойца
  реализованы срезом A2 (`wound`).
- Коэффициенты логистики закрыты в §2.11 (именованные
  `DEFAULT_SUCCESS_COEFFICIENTS`, переопределение по действию); единицы
  `E/F/W` и их потери закрыты в §2.6, проекции старых шкал и версия
  снимка — в §2.8.
- Нет PyTorch-зависимости; `MLPPolicy` — собственный tanh-MLP (online TD(0)
  с target-сетью и периодической синхронизацией) без внешних библиотек,
  `bdi`/`qtable` остаются линейной/табличной baseline.
- Production-чекпойнт находится автоматически (`agents/checkpoints.py`):
  `--checkpoint` важнее поиска, `checkpoints/best.json` → `latest.json` →
  свежий `*.json`, `--no-auto-checkpoint` отключает, `--list-checkpoints`
  печатает кандидатов. Для выбора лучшего чекпойнта во время обучения есть
  `--save-best`/`--best-every`/`--best-eval-episodes`; матрица силы
  считается через `agents.train.evaluate_matrix`.
- `UtilityAI` не удалён: он нужен как воспроизводимый baseline.

Следующий инженерный шаг — production-планировщик сквозного цикла игрока,
автоматическая карьера политики и собственные цели среды. Калибровку
здоровья после миграции нужно повторить на новых политиках (`mlp`) и на
длинных прогонах. Проблемы готовности к
обучению №1–№7 закрыты по порядку: ArenaEnv, награда, self-play/eval,
ёмкость политик, версионирование чекпойнтов, CampaignEnv (включая `E/F/H`
персонажа), доменная рандомизация. Первый срез вопросов §7 №28–31 закрыт
(grace-распад, смена роли, бесконечный горизонт без `win`, ограниченный
фон/оффлайн-догон); что осталось — §7.0 `WORLD_CORE_MODEL.md`.
