"""Языковой слой: каталог UI, дерево контента и флаги в меню."""

from __future__ import annotations

from types import SimpleNamespace

import pygame

import ozvering_i18n as i18n
from view.ui.widgets import FlagButton


def _reset_language(monkeypatch, language="ru"):
    monkeypatch.setattr(i18n, "_language", language)
    monkeypatch.setattr(i18n, "_catalog", None)
    monkeypatch.setattr(i18n, "_catalog_mtime", None)
    monkeypatch.setattr(i18n, "_patterns", None)
    monkeypatch.setattr(i18n, "_patterns_mtime", None)


def test_translate_text_exact_and_template(monkeypatch):
    _reset_language(monkeypatch, "en")
    catalog = {
        "Новая игра": "New game",
        "День %s": "Day %s",
        "Здоровье": "Health",
    }
    monkeypatch.setattr(i18n, "load_ui_catalog", lambda: catalog)
    monkeypatch.setattr(
        i18n,
        "_patterns",
        i18n._compile_patterns(catalog),
    )

    assert i18n.translate_text("Новая игра") == "New game"
    assert i18n.translate_text("День 12") == "Day 12"
    assert i18n.translate_text("Здоровье: 80") == "Health: 80"
    assert i18n.translate_text("Неизвестно") == "Неизвестно"


def test_translate_text_is_noop_for_russian(monkeypatch):
    _reset_language(monkeypatch, "ru")
    assert i18n.translate_text("Новая игра") == "Новая игра"


def test_config_path_uses_english_copy_when_present():
    root = i18n.ROOT / "configs"
    english = root / "en" / "roles" / "roles.json"
    if not english.is_file():
        return
    original = i18n._language
    try:
        i18n.set_language("en")
        assert i18n.config_path("roles", "roles.json") == english
    finally:
        i18n.set_language(original)


def test_flag_button_draws_both_flags():
    pygame.font.init()
    surface = pygame.Surface((260, 80))
    font = pygame.font.Font(None, 16)
    ru = FlagButton((0, 0, 120, 52), "ru", "Русский", font)
    us = FlagButton((130, 0, 120, 52), "us", "English", font)

    ru.draw(surface)
    us.draw(surface)

    assert ru.flag == "ru"
    assert us.flag == "us"


def test_set_language_persists_and_requests_restart(monkeypatch):
    from view.app_core import AppCoreMixin
    from view.support import settings_store

    saved = {}
    monkeypatch.setattr(
        settings_store,
        "save_settings",
        lambda data: saved.update(data) or dict(data),
    )
    _reset_language(monkeypatch, "ru")
    app = SimpleNamespace(settings={"language": "ru"}, running=True)
    app.restart_requested = False

    language = AppCoreMixin.set_language(app, "en")

    assert language == "en"
    assert saved["language"] == "en"
    assert app.settings["language"] == "en"
    assert app.restart_requested is True
    assert app.running is False


def test_pattern_reuses_repeated_placeholder():
    catalog = {
        "%s: начато · %s · слоты %d/%d": "%s: started · %s · slots %d/%d",
    }
    patterns = i18n._compile_patterns(catalog)
    regex, tokens, target, _length = patterns[0]
    result = i18n._apply_pattern(
        regex, tokens, target, "Работа: начато · 12:00 · слоты 2/3"
    )
    assert result == "Работа: started · 12:00 · slots 2/3"


def test_config_root_switches_to_english_tree(monkeypatch):
    _reset_language(monkeypatch, "en")
    assert i18n.config_root() == i18n.ROOT / "configs" / "en"
    _reset_language(monkeypatch, "ru")
    assert i18n.config_root() == i18n.ROOT / "configs"


def test_config_path_falls_back_to_russian(monkeypatch):
    _reset_language(monkeypatch, "en")
    fallback = i18n.config_path("definitely", "missing.json")
    assert fallback == i18n.ROOT / "configs" / "definitely" / "missing.json"


def test_english_world_and_story_are_translated():
    import json

    world_path = i18n.ROOT / "configs" / "en" / "worlds" / "agora_world.json"
    if not world_path.is_file():
        return
    world = json.loads(world_path.read_text(encoding="utf-8"))
    title = world.get("title", "")
    assert title
    assert not any("А" <= char <= "я" or char in "Ёё" for char in title)


def test_settings_store_normalizes_language():
    from view.support.settings_store import normalize_settings

    assert normalize_settings({"language": "en"})["language"] == "en"
    assert normalize_settings({"language": "de"})["language"] == "ru"
    assert normalize_settings({})["language"] == "ru"


def test_flag_button_selected_state():
    pygame.font.init()
    font = pygame.font.Font(None, 16)
    button = FlagButton(
        (0, 0, 120, 52), "us", "English", font, selected=True
    )
    assert button.selected is True
    surface = pygame.Surface((140, 80))
    button.draw(surface)
