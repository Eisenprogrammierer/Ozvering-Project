"""Проверки тупиков не меняют движок и учитывают бюджет действий."""

from view.support.playability import (
    automata_dead_end,
    strategy_dead_end,
    world_dead_end,
)


class _World:
    def __init__(
        self,
        actions=(),
        actions_left=1,
        attached=True,
        finished=False,
        node_id="square",
    ):
        self._actions = list(actions)
        self.actions_left = actions_left
        self.attached = attached
        self.finished = finished
        self.player_node_id = node_id

    def available_actions(self, node_id):
        assert node_id == self.player_node_id
        return list(self._actions)


class _Automata:
    def __init__(self, actions=(), free=1, finished=False):
        self._actions = list(actions)
        self.free = free
        self.finished = finished
        self.player_side = "red"

    def slot_state(self, side):
        assert side == "red"
        return {"free": self.free}

    def available_actions(self, side):
        assert side == "red"
        return list(self._actions)


class _Strategy:
    def __init__(self, actions_by_entity=None, actions_left=1, finished=False):
        self._actions = dict(actions_by_entity or {})
        self.actions_left = actions_left
        self.finished = finished

    def sorted_entities(self):
        return [{"id": entity_id} for entity_id in self._actions]

    def available_actions(self, entity_id):
        return list(self._actions.get(entity_id, ()))


def test_world_dead_end_requires_actions_budget_and_no_choice():
    assert world_dead_end(None) is False
    assert world_dead_end(_World(actions=())) is True
    assert world_dead_end(_World(actions=("work",))) is False
    assert world_dead_end(_World(actions=(), actions_left=0)) is False
    assert world_dead_end(_World(actions=(), attached=False)) is False
    assert world_dead_end(_World(actions=(), finished=True)) is False


def test_automata_dead_end_requires_a_free_slot():
    assert automata_dead_end(None) is False
    assert automata_dead_end(_Automata(actions=(), free=1)) is True
    assert automata_dead_end(_Automata(actions=("work",), free=1)) is False
    assert automata_dead_end(_Automata(actions=(), free=0)) is False
    assert automata_dead_end(_Automata(actions=(), finished=True)) is False


def test_strategy_dead_end_checks_every_entity():
    assert strategy_dead_end(None) is False
    assert strategy_dead_end(_Strategy({})) is True
    assert strategy_dead_end(_Strategy({"one": (), "two": ()})) is True
    assert strategy_dead_end(_Strategy({"one": ("work",)})) is False
    assert strategy_dead_end(_Strategy({}, actions_left=0)) is False
    assert strategy_dead_end(_Strategy({}, finished=True)) is False
