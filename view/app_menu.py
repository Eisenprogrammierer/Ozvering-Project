"""Сохранения, настройки и справка."""

from __future__ import annotations

from .app_support import (
    logger,
)


class AppMenuMixin:

    def open_saves(self):
        from .screens.saves_menu import SavesMenuScreen

        self.manager.push(SavesMenuScreen(self))
        logger.debug("Открыто меню сохранений")

    def open_settings(self):
        from .screens.settings_menu import SettingsMenuScreen

        self.manager.push(SettingsMenuScreen(self))
        logger.debug("Открыто меню настроек")

    def open_how_to_play(self):
        from .screens.how_to_play import HowToPlayScreen

        self.manager.push(HowToPlayScreen(self))
        logger.debug("Открыт экран «Как играть»")
