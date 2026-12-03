"""Реестр сцен: новый тип подключается без правки if/elif."""

import pytest

from view.app_scenes import SCENE_HANDLERS, AppScenesMixin


class _Scenes(AppScenesMixin):
    def _play_custom(self, scene):
        self.seen = scene


def test_scene_type_can_be_registered():
    before = dict(SCENE_HANDLERS)
    try:
        _Scenes.register_scene_type("custom", "_play_custom")
        app = _Scenes()
        app._play_scene({"type": "custom", "value": 7})
        assert app.seen["value"] == 7
        assert SCENE_HANDLERS["custom"] == "_play_custom"
    finally:
        SCENE_HANDLERS.clear()
        SCENE_HANDLERS.update(before)


def test_unknown_scene_is_rejected_on_registration():
    with pytest.raises(ValueError):
        _Scenes.register_scene_type("", "_play_custom")
    with pytest.raises(ValueError):
        _Scenes.register_scene_type("custom", "_missing")


def test_storyline_screen_paginates_instead_of_truncating(monkeypatch):
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame = pytest.importorskip("pygame")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((64, 64))

    import view.screens.storyline_select as module

    entries = [
        {"storyline_id": "s%d" % i, "title": "Сюжет %d" % i,
         "description": "", "tags": []}
        for i in range(6)
    ]
    monkeypatch.setattr(module, "list_storylines", lambda tags=None: entries)

    class Manager:
        def pop(self):
            pass

    class App:
        font_body = pygame.font.Font(None, 20)
        font_title = pygame.font.Font(None, 24)
        font_small = pygame.font.Font(None, 18)
        font_tiny = pygame.font.Font(None, 14)
        manager = Manager()
        selected_role = None
        selected_archetype_id = ""

    screen = module.StorylineSelectScreen(App())
    assert screen.page_count == 2
    assert len(screen.visible_storylines) == 5
    screen.change_page(1)
    assert [item["storyline_id"] for item in screen.visible_storylines] == [
        "s5"
    ]
    assert screen.selected_id == "s5"


def test_storyline_condition_type_can_be_registered():
    from view.support import storyline

    before = dict(storyline.CONDITION_HANDLERS)
    try:
        storyline.register_condition_type(
            "custom_value",
            lambda condition, state, storyline_state: (
                condition.get("value") == 7
            ),
        )
        assert storyline.check_storyline_condition(
            {"type": "custom_value", "value": 7}, {}, {}
        )
        assert not storyline.check_storyline_condition(
            {"type": "custom_value", "value": 6}, {}, {}
        )
    finally:
        storyline.CONDITION_HANDLERS.clear()
        storyline.CONDITION_HANDLERS.update(before)


def test_effect_handler_can_be_registered():
    from campaign import effects

    before = dict(effects.EFFECT_HANDLERS)
    seen = []

    def handler(faction, value, scale, applied, scope):
        seen.append((faction, value, scale, scope))
        applied["flags"].append({"scope": scope, "key": "custom"})

    class Faction:
        pass

    try:
        effects.register_effect("custom_effect", handler)
        actor = Faction()
        report = effects.apply_effects(
            actor, {"self": {"custom_effect": 3}}, scale=2.0
        )
        assert seen == [(actor, 3, 2.0, "self")]
        assert report["flags"] == [{"scope": "self", "key": "custom"}]
    finally:
        effects.EFFECT_HANDLERS.clear()
        effects.EFFECT_HANDLERS.update(before)


def test_registry_rejects_bad_handlers():
    from campaign import effects
    from view.support import storyline

    with pytest.raises(ValueError):
        effects.register_effect("", lambda *args: None)
    with pytest.raises(ValueError):
        effects.register_effect("x", "not-callable")
    with pytest.raises(ValueError):
        storyline.register_condition_type("x", None)
