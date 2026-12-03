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
