"""Меню сохранений не молчит об ошибке загрузки."""

import os

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def _app(pygame, **kwargs):
    class Manager:
        def pop(self):
            self.popped = True

    class App:
        font_body = pygame.font.Font(None, 22)
        font_title = pygame.font.Font(None, 26)
        font_small = pygame.font.Font(None, 18)
        font_tiny = pygame.font.Font(None, 14)
        manager = Manager()

    app = App()
    for key, value in kwargs.items():
        setattr(app, key, value)
    return app


def test_failed_load_is_shown_in_screen(monkeypatch):
    pygame = pytest.importorskip("pygame")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((64, 64))

    from view.screens import saves_menu

    monkeypatch.setattr(saves_menu, "list_saves", lambda: [])
    app = _app(pygame, load_game=lambda name: False)
    screen = saves_menu.SavesMenuScreen(app)

    screen.load("slot")

    assert "Не удалось загрузить" in screen.message


def test_save_without_active_game_is_reported(monkeypatch):
    pygame = pytest.importorskip("pygame")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((64, 64))

    from view.screens import saves_menu

    monkeypatch.setattr(saves_menu, "list_saves", lambda: [])
    app = _app(pygame)
    screen = saves_menu.SavesMenuScreen(app)

    screen.new_save()

    assert "Нет активной игры" in screen.message


def _entries(count):
    return [
        {
            "name": "slot%d" % index,
            "timestamp": "2026-12-03T10:%02d:00" % index,
            "compatible": True,
        }
        for index in range(count)
    ]


def test_saves_menu_paginates_instead_of_truncating(monkeypatch):
    pygame = pytest.importorskip("pygame")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((64, 64))

    from view.screens import saves_menu

    monkeypatch.setattr(saves_menu, "list_saves", lambda: _entries(9))
    app = _app(pygame)
    screen = saves_menu.SavesMenuScreen(app)

    assert screen.page_count == 2
    assert [entry["name"] for entry in screen.visible_saves] == [
        "slot%d" % index for index in range(7)
    ]

    screen.handle_event(
        pygame.event.Event(pygame.MOUSEWHEEL, {"y": -1})
    )
    assert screen.page == 1
    assert [entry["name"] for entry in screen.visible_saves] == [
        "slot7",
        "slot8",
    ]

    screen.change_page(1)
    assert screen.page == 1
    screen.change_page(-1)
    assert screen.page == 0


def test_delete_requires_a_second_click(monkeypatch):
    pygame = pytest.importorskip("pygame")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((64, 64))

    from view.screens import saves_menu

    removed = []
    monkeypatch.setattr(saves_menu, "list_saves", lambda: _entries(1))
    monkeypatch.setattr(
        saves_menu,
        "delete_save",
        lambda name: removed.append(name) or True,
    )
    app = _app(pygame)
    app.open_saves = lambda: setattr(app, "opened", True)
    screen = saves_menu.SavesMenuScreen(app)

    screen.delete("slot0")

    assert removed == []
    assert screen.pending_delete == "slot0"
    assert "X ещё раз" in screen.message

    screen.delete("slot0")

    assert removed == ["slot0"]
    assert app.manager.popped is True
    assert app.opened is True


def test_delete_failure_is_reported_and_screen_stays(monkeypatch):
    pygame = pytest.importorskip("pygame")
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((64, 64))

    from view.screens import saves_menu

    monkeypatch.setattr(saves_menu, "list_saves", lambda: _entries(1))
    monkeypatch.setattr(saves_menu, "delete_save", lambda name: False)
    app = _app(pygame)
    app.open_saves = lambda: setattr(app, "opened", True)
    screen = saves_menu.SavesMenuScreen(app)

    screen.delete("slot0")
    screen.delete("slot0")

    assert "Не удалось удалить" in screen.message
    assert getattr(app.manager, "popped", False) is False
    assert getattr(app, "opened", False) is False
