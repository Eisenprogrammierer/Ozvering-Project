"""Персонаж кампании на ядре 4-2-1.

Кампания исторически жила на собственных шкалах: `standing`, `power`,
`cohesion` и дневной счётчик `actions_left`. Этот модуль вводит первый
полноценный слой персонажа на тех же `E/F/H`, что и арена:

- `E` — единая энергия персонажа; в дневном срезе она является бюджетом
  действий дня (`CAMPAIGN_ENERGY_MAX / actions_per_day` на действие);
- `F` — сила позиции (`standing`, 0..1), то же состояние, что и раньше,
  но теперь это `force` автомата;
- `H`/`sickness` — здоровье и болезнь, уже общие с ареной.

`actions_left` остаётся совместимым представлением `E`: это не второй
счётчик, а проекция `floor(E / energy_per_action)`. Поэтому старый UI,
сейвы и тесты продолжают работать, а среда обучения видит те же `E/F/H`,
что и арена.
"""

from bdi import BDIState
from core41 import Automaton, HEALTH_MAX, SICKNESS_MAX
from core41.model import WOUND_MAX, success_probability
from core41.types import Work

CAMPAIGN_ENERGY_MAX = 100.0
CAMPAIGN_WOUND_MAX = WOUND_MAX
CAMPAIGN_CORE_CHANCE_WEIGHT = 0.30
DAY_SECONDS = 86400.0
_NEED_TICK_KEYS = frozenset(
    (
        "in_combat",
        "under_fire",
        "support",
        "resting",
        "resting_needs",
        "order_needs",
        "rate_multipliers",
        "trait_model",
        "seconds_per_unit",
    )
)


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, float(value)))


def campaign_success_chance(
    base,
    attacker,
    defender,
    form="force",
    amount=0.0,
    is_open=False,
    weight=CAMPAIGN_CORE_CHANCE_WEIGHT,
    coefficients=None,
):
    """Смешать авторский шанс действия с ядровой `success_probability`.

    `attacker`/`defender` — `Automaton` (или `CampaignActor` с `.unit`).
    Так `F` (standing/authority), навык, болезнь и сопротивление цели
    входят в кампанийный бросок, а не остаются декоративными шкалами.
    `coefficients` — необязательные переопределения логистики конкретного
    действия; по умолчанию действует калибровка ядра.
    """
    attacker_unit = getattr(attacker, "unit", attacker)
    defender_unit = getattr(defender, "unit", defender)
    core = success_probability(
        attacker_unit,
        defender_unit,
        Work(amount=float(amount), form=form or "force"),
        bool(is_open),
        coefficients=coefficients,
    )
    blended = float(base) + float(weight) * (core - 0.5)
    return _clamp(blended, 0.05, 0.95)


class CampaignActor:
    """Игровой персонаж кампании: `Automaton` + дневной бюджет действий."""

    def __init__(
        self,
        actions_per_day=3,
        health=HEALTH_MAX,
        sickness=0.0,
        standing=0.0,
        energy=CAMPAIGN_ENERGY_MAX,
        wound=0.0,
        items=None,
        granted_items=None,
        consumed_items=None,
        resources=None,
        character_cooldowns=None,
        used_character_actions=None,
        character_action_count=0,
    ):
        self.actions_per_day = max(1, int(actions_per_day))
        # Личные ресурсы мира (влияние, связи, доказательства). Это не
        # активы стороны: по ним платят разговоры и личные шаги.
        self.resources = {
            str(key): _clamp(value)
            for key, value in dict(resources or {}).items()
        }
        self.character_cooldowns = {
            str(key): int(value)
            for key, value in dict(character_cooldowns or {}).items()
        }
        self.used_character_actions = [
            str(value) for value in (used_character_actions or ())
        ]
        self.character_action_count = max(0, int(character_action_count))
        # Личные предметы — перенос в кампанию мира, где они были полем
        # ``player_item_ids``. Наборы ``granted``/``consumed`` отделяют
        # выданные сюжетом вещи от подобранных по месту и профилю.
        self.item_ids = self._item_ids(items)
        self.granted_items = set(self._item_ids(granted_items))
        self.consumed_items = set(self._item_ids(consumed_items))
        self.unit = Automaton(
            id="player",
            force=_clamp(standing),
            max_force=1.0,
            energy=_clamp(energy, 0.0, CAMPAIGN_ENERGY_MAX),
            max_energy=CAMPAIGN_ENERGY_MAX,
            health=_clamp(health, 0.0, HEALTH_MAX),
            max_health=HEALTH_MAX,
            sickness=_clamp(sickness, 0.0, SICKNESS_MAX),
            wound=_clamp(wound, 0.0, CAMPAIGN_WOUND_MAX),
            inputs=("force", "info", "care"),
            outputs=("force", "info"),
            skills={"force": 0.6, "info": 0.4},
            authority=_clamp(standing),
        )
        self.bdi = BDIState(character_id="player")
        self._sync_bdi_conditions()

    @staticmethod
    def _item_ids(values):
        result = []
        for value in values or ():
            item_id = str(value).strip()
            if item_id and item_id not in result:
                result.append(item_id)
        return result

    def grant_item(self, item_id):
        """Выдать личный предмет; возвращает, появился ли он впервые."""
        item_id = str(item_id or "").strip()
        if not item_id:
            return False
        added = item_id not in self.item_ids
        if added:
            self.item_ids.append(item_id)
        self.granted_items.add(item_id)
        self.consumed_items.discard(item_id)
        return added

    def consume_item(self, item_id):
        """Израсходовать личный предмет, если он есть при герое."""
        item_id = str(item_id or "").strip()
        if not item_id or item_id not in self.item_ids:
            return False
        self.item_ids = [
            value for value in self.item_ids if value != item_id
        ]
        self.granted_items.discard(item_id)
        self.consumed_items.add(item_id)
        return True

    @property
    def needs(self):
        """16 потребностей BDI игрока; изменяемая проекция состояния."""
        return self.bdi.needs

    def load_needs(self, values):
        self.bdi.needs = {
            str(key): _clamp(value)
            for key, value in dict(values or {}).items()
            if str(key) in self.bdi.needs
        }
        return self.bdi.needs

    def _sync_bdi_conditions(self):
        self.bdi.conditions["sickness"] = _clamp(
            self.unit.sickness, 0.0, SICKNESS_MAX
        )
        self.bdi.conditions["wound"] = _clamp(
            self.unit.wound, 0.0, CAMPAIGN_WOUND_MAX
        )

    def tick_needs(self, seconds=DAY_SECONDS, **kwargs):
        """Продвинуть 16 потребностей; давление BDI идёт в `F/E`."""
        self._sync_bdi_conditions()
        allowed = {
            key: value
            for key, value in kwargs.items()
            if key in _NEED_TICK_KEYS
        }
        deltas = self.bdi.tick(seconds=seconds, **allowed)
        if deltas.get("force"):
            self.force = max(0.0, self.force + float(deltas["force"]))
        if deltas.get("energy"):
            self.unit.energy = max(
                0.0, self.unit.energy + float(deltas["energy"])
            )
        damage = self.bdi.neglect_health_per_day() * (
            max(0.0, float(seconds)) / DAY_SECONDS
        )
        if damage > 0.0:
            self.health = max(0.0, self.health - damage)
        self._sync_bdi_conditions()
        return deltas

    def satisfy(self, effects, morale_bonus=0.0):
        """Удовлетворить потребности; вернуть восстановленные значения."""
        result = self.bdi.satisfy(effects)
        if result.get("force"):
            self.force = min(
                self.max_force, max(0.0, self.force + result["force"])
            )
        if result.get("energy"):
            self.unit.energy = min(
                self.max_energy,
                max(0.0, self.unit.energy + result["energy"]),
            )
        return dict(result.get("restored") or {})

    @property
    def energy(self):
        return float(self.unit.energy)

    @energy.setter
    def energy(self, value):
        self.unit.energy = _clamp(value, 0.0, self.unit.max_energy)

    @property
    def max_energy(self):
        return float(self.unit.max_energy)

    @property
    def energy_per_action(self):
        return float(self.unit.max_energy) / self.actions_per_day

    @property
    def actions_left(self):
        """Проекция `E` в целое число действий (совместимость с UI).

        Небольшой допуск нужен из-за деления `100 / 3`: после одного
        действия остаток равен `66.666…`, и без допуска он мог бы
        округлиться вниз до одного действия.
        """
        if self.unit.energy <= 1e-9:
            return 0
        ratio = self.unit.energy / self.energy_per_action + 1e-9
        return max(0, min(self.actions_per_day, int(ratio)))

    @actions_left.setter
    def actions_left(self, value):
        value = max(0, min(self.actions_per_day, int(value)))
        self.unit.energy = value * self.energy_per_action

    def spend_action(self):
        """Списать одно действие; `False`, если энергии не хватает."""
        if self.actions_left <= 0:
            return False
        self.unit.energy = max(
            0.0, self.unit.energy - self.energy_per_action
        )
        return True

    def spend_energy(self, amount):
        """Списать произвольную энергию; `False`, если её не хватает.

        Это не второй бюджет и не обход дневного лимита: дополнительная
        цена действия (поддержание, ремонт) списывается из той же `E`.
        """
        amount = max(0.0, float(amount))
        if self.unit.energy + 1e-9 < amount:
            return False
        self.unit.energy = max(0.0, self.unit.energy - amount)
        return True

    def grant_energy(self, amount):
        """Вернуть энергию с насыщением на `max_energy`."""
        before = self.unit.energy
        self.unit.energy = min(
            self.unit.max_energy,
            max(0.0, before + max(0.0, float(amount))),
        )
        return self.unit.energy - before

    def restore_day(self):
        """Новый день: энергия действий восстанавливается полностью."""
        self.unit.energy = self.unit.max_energy

    @property
    def force(self):
        return float(self.unit.force)

    @force.setter
    def force(self, value):
        self.unit.force = _clamp(value, 0.0, self.unit.max_force)
        self.unit.authority = self.unit.force

    @property
    def max_force(self):
        return float(self.unit.max_force)

    @property
    def health(self):
        return float(self.unit.health)

    @health.setter
    def health(self, value):
        self.unit.health = _clamp(value, 0.0, self.unit.max_health)

    @property
    def max_health(self):
        return float(self.unit.max_health)

    @property
    def sickness(self):
        return float(self.unit.sickness)

    @sickness.setter
    def sickness(self, value):
        self.unit.sickness = _clamp(value, 0.0, SICKNESS_MAX)

    @property
    def wound(self):
        return float(self.unit.wound)

    @wound.setter
    def wound(self, value):
        self.unit.wound = _clamp(value, 0.0, CAMPAIGN_WOUND_MAX)

    @property
    def is_wounded(self):
        return self.unit.is_wounded()

    def injure(self, severity):
        """Получить устойчивую рану; повторная рана не лечит старую."""
        return self.unit.injure(severity)

    def treat_wound(self, amount):
        """Отдельное лечение раны (отличается от лечения болезни)."""
        return self.unit.treat_wound(amount)

    @property
    def alive(self):
        return float(self.unit.health) > 0.0

    @property
    def standing(self):
        return self.force

    @standing.setter
    def standing(self, value):
        self.force = value

    def work_effectiveness(self):
        return self.unit.work_effectiveness()

    def state_dict(self):
        return {
            "actions_per_day": self.actions_per_day,
            "energy": self.energy,
            "max_energy": self.max_energy,
            "force": self.force,
            "max_force": self.max_force,
            "health": self.health,
            "max_health": self.max_health,
            "sickness": self.sickness,
            "wound": self.wound,
            "alive": self.alive,
            "needs": dict(self.needs),
            "items": list(self.item_ids),
            "granted_items": sorted(self.granted_items),
            "consumed_items": sorted(self.consumed_items),
            "resources": {
                key: round(float(value), 6)
                for key, value in self.resources.items()
            },
            "character_cooldowns": {
                key: int(value)
                for key, value in self.character_cooldowns.items()
            },
            "used_character_actions": list(self.used_character_actions),
            "character_action_count": int(self.character_action_count),
        }

    def load_state_dict(self, state):
        state = state or {}
        actions_per_day = int(
            state.get("actions_per_day", self.actions_per_day)
        )
        self.actions_per_day = max(1, actions_per_day)
        if "health" in state:
            self.health = state["health"]
        if "sickness" in state:
            self.sickness = state["sickness"]
        if "wound" in state:
            self.wound = state["wound"]
        if "force" in state:
            self.force = state["force"]
        if "energy" in state:
            self.energy = state["energy"]
        elif "actions_left" in state:
            self.actions_left = state["actions_left"]
        if "needs" in state:
            self.load_needs(state.get("needs"))
        if "items" in state:
            self.item_ids = self._item_ids(state.get("items"))
        if "granted_items" in state:
            self.granted_items = set(
                self._item_ids(state.get("granted_items"))
            )
        if "consumed_items" in state:
            self.consumed_items = set(
                self._item_ids(state.get("consumed_items"))
            )
        if "resources" in state:
            self.resources = {
                str(key): _clamp(value)
                for key, value in dict(
                    state.get("resources") or {}
                ).items()
            }
        if "character_cooldowns" in state:
            self.character_cooldowns = {
                str(key): int(value)
                for key, value in dict(
                    state.get("character_cooldowns") or {}
                ).items()
            }
        if "used_character_actions" in state:
            self.used_character_actions = [
                str(value)
                for value in (state.get("used_character_actions") or ())
            ]
        if "character_action_count" in state:
            self.character_action_count = max(
                0, int(state.get("character_action_count") or 0)
            )
        return self.state_dict()
