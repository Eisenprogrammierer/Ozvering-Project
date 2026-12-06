# Архив статуса `SOURCE_OF_TRUTH.md` на 2026-12-06

**Статус:** историческая запись. Не канон и не обновляется.
Материал перенесён из `SOURCE_OF_TRUTH.md` при сокращении документа.
Актуальные факты и открытые пункты — в [`SOURCE_OF_TRUTH.md`](../SOURCE_OF_TRUTH.md)
и [`WORLD_CORE_MODEL.md`](../WORLD_CORE_MODEL.md).

---

## Прежний раздел «Ближайший статус»

- Онтология, одна энергия, BDI/не-BDI, реальное время, поражение и проекции
  старых шкал согласованы.
- Реализован вертикальный срез `core41`: одна универсальная энергия, форма
  работы как канал, обработчики, логистический успех и `DuelEnv` для обучения.
- Реализован runtime активной арены `core41.arena`: `ArenaAgent`,
  `ArenaMatch`, `run_duel_tick`, `check_capture` и UI-совместимый фасад.
- Срез A9 сделал такт одновременным (эффекты по снимку начала такта),
  связал здоровье с нападением (`HEALTH_ATTACK_FLOOR`), добавил `F`-лимит
  работы, двухтактную подготовку сильного удара, туман наблюдения
  (`core41/intel.py`) и разведку `info` со слабой точкой; легаси-пара
  `DuelWorld`/`DuelEnv` сохраняет последовательное разрешение.
- Работа кампании приведена к канону: `campaign/work.py` строит `Work`,
  `campaign/handlers.py` выбирает JSON-правило получателя по `form`,
  `WorkReport` считает `stored/loss/entropy`, а `campaign/effects.py::
  apply_report` применяет проекции. Арена вызывает
  `_receive_channel` из `resolve_work`. Дневной мир (фаза 4b), открытый
  payload-реестр и квинтуплы остаются остатком —
  [`WORK_MECHANIC_PLAN.md`](history/WORK_MECHANIC_PLAN.md) §2.
- Доклады источников разложены по швам: `campaign/dispatch.py` — фасад
  `ReportDispatcher`, реализация — в `campaign/dispatch_core.py`,
  `dispatch_news.py`, `dispatch_reports.py`, `dispatch_resolve.py`,
  `dispatch_intercepts.py`, `dispatch_briefing.py`, `dispatch_effects.py`,
  `dispatch_queue.py` и `dispatch_support.py`. Публичный API и формат
  снимка не менялись; полный набор 2026-12-03 — 2363 теста, зелёный.
- `WorldEngine` разложен тем же способом: `campaign/world.py` — фасад
  с `__init__`, загрузчиками и `build_world`; реализация — в
  `campaign/world_core.py` (свойства, такт, день, журнал, LOD),
  `world_entities.py` (узлы, сущности, сцены, персонажи),
  `world_relations.py` (отношения, обязательства, ценности, коалиции),
  `world_career.py` (должности, рынок труда, карьера, намерения),
  `world_actions.py` (действия, проверки, эффекты, ИИ, стратегии),
  `world_day.py` (экономика, здоровье, предметы, сюжетные линии),
  `world_snapshot.py` (`to_dict`/`load_snapshot`) и `world_support.py`
  (константы, загрузка и валидация конфигов, профили). Публичный API,
  monkeypatch-точки `campaign.world` и формат снимка сохранены.
- `AutomataCampaign` разложен аналогично: `campaign/automata.py` — фасад
  с `__init__`; `automata_core.py` (инициализация, фракции, геометрия,
  часы, время), `automata_actions.py` (действия и взаимодействия),
  `automata_processes.py` (процессы, слоты, эффекты), `automata_ai.py`
  (ИИ и автоигра), `automata_characters.py` (агентность и цели),
  `automata_orders.py` (заказы фракций), `automata_reports.py` (доклады,
  решения, перехваты), `automata_snapshot.py` (снимок, сохранение, аудит),
  `automata_support.py` (константы, помощники, `FactionRuntime`).
  Алиасы `interact_organ`/`interact_automaton`/`interact_character` и
  `to_dict` сохранены как атрибуты класса; публичный API прежний, снимок
  получил обратносовместимые поля поста, органа, личных ролей и вакансий.
- В кампании автоматов появился длительный перевод персонала:
  `character_interactions.transfer` требует орган-цель (`target: organ`),
  длительность берётся из `action_process.interaction_durations.transfer`,
  по завершении меняются `campaign_organ_id`/`campaign_post_id`, а старый
  пост уходит в `vacancy_board(side)` и в ключ снимка `vacancies`.
  Посты могут объявлять `patron`/`rival`/`debt`; при старте они
  разрешаются в id персонажей, попадают в `RelationStore` и
  `ObligationLedger` и учитываются `_choose_executor`. В UI сети цель
  перевода выбирается кликом по узлу; кодекс целевые действия скрывает.
- View-слой разрезан по тем же швам. `view/app.py` — фасад `App` и точка
  входа `main`; реализация — в `app_core.py` (инициализация, окно, ввод,
  цикл), `app_storyline.py` (запуск сюжетов), `app_scenes.py` (сцены и
  переходы), `app_flow.py` (ходы и исходы), `app_dialogue.py` (сессия
  диалога), `app_saves.py` (сохранения) и `app_menu.py`; общие помощники —
  в `app_support.py`. `view/screens/world_screen.py` — фасад
  `WorldScreen` + `world_screen_{core,events,draw,detail,personality}.py`
  и `world_screen_support.py`. `view/screens/automata_network.py` — фасад
  `AutomataNetworkScreen` +
  `automata_network_{core,selection,actions,events,draw}.py` и
  `automata_network_support.py`. Публичные имена, атрибуты классов и
  порядок `__init__` сохранены.
- Легаси-спецификации [`history/MODEL.md`](history/MODEL.md),
  [`history/BASELINE.md`](history/BASELINE.md),
  [`history/DESIGN_ADVANCED.md`](history/DESIGN_ADVANCED.md),
  [`history/UI.md`](history/UI.md) и GAP-аудит
  [`history/WORK_MECHANIC_GAP.md`](history/WORK_MECHANIC_GAP.md)
  перенесены в `docs/history/`; карта §6 и ссылки обновлены.
- Реализовано здоровье как отдельное состояние в дуэльном срезе `core41`:
  смерть при `health <= 0`, переполнение урона после `F=0`, отдых/голод и
  множители `aging/illness/stress/care`; дуэльный срез откалиброван
  экспериментом `experiments/exp_health_calibration.py`. В world-слое
  кампании и в automata-слое (`campaign.agent_model.Character`) смерть
  определяется `health <= 0`; `force = 0` — потеря влияния.
- Реализована болезнь как процесс: `sickness ∈ [0,1]`, прогресс без отдыха,
  восстановление отдыхом, урон здоровью и добавка к переполнению урона,
  API `infect()`/`treat()`. Лечение встроено шестым действием `TREAT`
  (`CORE_ACTIONS` из шести), политики видят `self_sickness`/
  `opponent_sickness`, BDI и QTable учитывают болезнь; `TREAT` предлагается
  только при `sickness > 0`. Источник — явное `--sickness`/`infect()`;
  успешный `force`-контакт может передать болезнь асимметрично
  (`CONTAGION_CHANCE`/`CONTAGION_SEVERITY`). Начальная болезнь задаётся
  `--sickness` (оба бойца) или `--sickness-rl`/`--sickness-ai`; `illness` не
  умножает урон от текущей `sickness` повторно, а `SICKNESS_*`,
  `TREAT_ENERGY_FRACTION` и `CONTAGION_*` входят в `CALIBRATABLE`.
  Острая болезнь снижает успех работы через `work_effectiveness`, не меняя
  навык и расход `E`. `health`/`sickness` — состояние персонажа:
  `condition_state()`/`load_condition()` переносят его между партиями;
  клиентских сейвов арены больше нет. В кампании персонаж — `CampaignActor`
  на том же ядре: `E` —
  дневной бюджет действий (`CAMPAIGN_ENERGY_MAX / actions_per_day` на
  действие), `F` — `standing`, `H`/`sickness` — общие с ареной;
  `actions_left` остаётся проекцией `E`. Есть дневной срез болезни, смерти
  героя/персонажей, grace-распад организации (`power`/`cohesion <= 0.05`
  два дня подряд, проверка идемпотентна в пределах дня), смена роли при
  увольнении (не чаще раза в день; потеря должности без замены завершает
  эпизод нейтральным исходом), бесконечный горизонт и доход должности
  (`_apply_daily_income()` возвращает влияние/связи по полномочиям и
  репутации, чтобы `E` оставался реальным бюджетом действий). Сюжетная
  глава задаётся блоком `storyline` (`min_day`, `deadline_day`,
  `win.standing_at_least`, `lose.standing_at_most` + `lose.days`):
  `_check_storyline()` завершает её `win`/`lose`/`neutral`, а без блока мир
  остаётся бесконечным. Production-мир свободной жизни не задаёт `days`:
  `sandbox` отключает главу и горизонт. Фон и
  оффлайн-догон ограничены `campaign/clock.py` и `saved_at`. В
  `CampaignEnv` есть `TREAT_SELF` (одно действие дня, снимает `0.20`
  болезни) и `target_mode="all"` по умолчанию — действия по всем доступным
  адресатам. UI арены,
  тактического поля и шапки кампании показывает болезнь; средовой резервуар
  болезни и острые раны закрыты первым срезом `ArenaEnvironment` (§2.3.5),
  кампанийная передача — контактом в одном узле; устойчивые раны
  реализованы срезом A2 (`wound`).
  Первый срез real-time-планировщика —
  `campaign/planner.py`: `schedule_intent()`/`IntentQueue` откладывают
  события на будущие дни, исполняются в начале `end_day()` до хода ИИ и
  входят в снимок мира; персонаж с `autonomous: true` сам назначает
  контакты. Срез 2 (A4, 2026-10-31): приоритеты намерений, отмена по
  условию (`cancel_when`/`condition_holds`) и политика автономных
  персонажей через общую `campaign_success_chance`. Внутридневные тики
  закрыты A5: `CampaignClock.slot` и `WorldEngine.tick(max_slot=...)`;
  открыт production-планировщик сквозного цикла игрока.
- Реализован секундный клок `core41.SimulationClock`: скорости
  `pause/1x/2x/4x/8x/16x`, авто-пауза (включая `SICKNESS_CRITICAL`) и
  ограниченный догон; это часы **арены**. Кампания автоматов и свободный
  режим живут по физическому времени `1:1`, где ускорение — только явный
  множитель `speed`.
- Реализован слой `agents`: `BDIPolicy` с online-обновлением,
  `QTablePolicy`, `MLPPolicy` (tanh-hidden=16, без PyTorch, с target-сетью)
  и CLI `python -m agents.train`. Вектор
  признаков — 22 (18 прежних, стабильный код действия и три признака среды:
  `env_pressure`, `env_season` и окно уязвимости `env_window` из среза A1),
  чекпойнты — `CHECKPOINT_VERSION = 3`; BDI
  v0/v1/v2 и MLP v1/v2 мигрируют дополнением нулями, старый MLP без target-сети
  копирует online-веса в target. `--max-steps` по умолчанию зависит от
  среды: `arena=2000`, `duel=160`, `campaign=30`; defaults Python API и CLI
  выровнены. Held-out `qtable`/`mlp` без чекпойнта прогреваются
  (`--eval-baseline-episodes`, по умолчанию 50) и помечаются
  `trained_episodes`/`policy_source`; явный `--eval-checkpoint NAME=PATH`
  отключает прогрев. `win_rate` сопровождается Wilson CI
  (`win_rate_ci`); для production-выбора есть `--save-best`/
  `--best-every`/`--best-eval-episodes`, а `--eval-campaign-baselines`
  добавляет warmed baseline-строки в кампанийную held-out матрицу.
- Реализован актор среды `ArenaEnvironment`: при `with_env=True`
  `ArenaMatch`/`BattlefieldModel` получают реальный `env`,
  который по расписанию добавляет истощение/передышку, средовой источник
  болезни (`ENV_ILLNESS_INTERVAL`/`ENV_SICKNESS`) и острые раны
  (`ENV_WOUND_INTERVAL`/`ENV_WOUND_DAMAGE`), учитывает сезонность
  (`SEASONS`, `ENV_SEASON_LENGTH`) и асимметрию (основная сторона получает
  полный эффект, вторая — `ENV_SECONDARY_SHARE`). `public_state()` отдаёт
  наблюдаемое расписание в `Observation.env_pressure/env_season`, включая
  `illness`/`wound`. У среды есть собственная логистическая экономика с
  целью: `goal`/`collapse` — события фона, которые меняют `work_bonus` и
  поддержку, но не завершают партию. `ArenaEnv` по умолчанию `with_env=True`
  (train/serve alignment); при `with_env=False` среды нет и прежняя
  калибровка сохраняется.
- Клиент арены удалён; `core41` остаётся библиотекой дуэли, а легаси-ядро
  войны доступно только в архиве `experiments/simulation.py`.
- Реализован диалоговый слой `campaign/dialogue/` — read-only над BDI и
  кампанией, без LLM и статистики. Данные лежат в `configs/dialogue/`,
  Python интерпретирует. Сделаны D0 (разбор), D1 (вопросы о мире), D1.5
  (композиционный синтез), D2 (QUD, референты, память), D3.1 (сравнения),
  D4 (речевые действия), D5.1–D5.4 (дискурс, регистры, агрегация,
  `topics`), D3.2 (движок контрфактов), D6.1 (аудит лексикона),
  D6.2a–d (отрицание,
  «то»-клауза, `predicate_relations`, условия/уступки, косвенная и
  прямая речь), D6.3 (раскрытие и ложь), D6.4 (цели, планировщик,
  мост к действиям, императивы и псевдонимы), D7.0 (история, откат,
  подсказки), D7.1 (social-действия через мост), D7.2 (перемещение
  по геометрии игрока), D7.3 (время и темп через текст) и D7.4
  (описание сцены из видимых story-событий, работ и прочих событий).
  В чате `DialogueChatScreen` стиль
  выбирается вручную; авторежим `DialogueSession(style_id=None)` доступен
  через API сессии. Сквозные контрфакты достижимы: `believe`, `have` и
  `fight` дают `changed`. Тесты — `tests/test_d3_counterfactual.py`,
  `tests/test_d6_grammar.py`, `tests/test_d6_lexicon.py`,
  `tests/test_d6_disclosure.py`,
  `tests/test_d6_planner.py`, `tests/test_d6_bridge.py`,
  `tests/test_d6_actions.py`, `tests/test_d7_console.py`,
  `tests/test_d7_social.py`, `tests/test_d7_movement.py`,
  `tests/test_d7_time.py`, `tests/test_d7_narrator.py`.
- Полная миграция остального UI, сейвов и организационных шкал кампании
  **не завершена**: персонаж уже на `E/F/H`, но `power/cohesion/...` остаются
  легаси-проекциями мира. Устойчивые раны и внутридневные действия закрыты;
  открыты полная миграция организационных шкал, связь кампанийных стратегий
  с аренным планом и стратегическая политика среды (`force/defense/in_open`).
  Калибровку здоровья нужно повторить после миграции и смены политик.
  Чекпойнт BDI/QTable загружается в активные сцены явно (`--checkpoint`)
  или находится автоматически (`agents/checkpoints.py`: `checkpoints/`,
  `best.json` → `latest.json` → свежий `*.json`, `--no-auto-checkpoint`,
  `--list-checkpoints`); тот же путь использует автопилот кампании.
  `--save-best` выбирает лучший held-out чекпойнт во время обучения.
- Следующий шаг — production-планировщик сквозного цикла игрока,
  автоматическая карьера политики, полная миграция организационных шкал и
  экономика распада/легитимности (см. §7), не выдавая аренный срез за весь
  мир.
