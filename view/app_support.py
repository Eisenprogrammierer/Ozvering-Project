"""Общие примитивы приложения: логгер, шрифты и адаптеры
сохранений.

Выделены из ``view.app``, чтобы миксины приложения не
образовывали циклический импорт с фасадом."""

from __future__ import annotations

import os
import sys
import time
import pygame

from ozvering_i18n import translate_text
from .support.log_journal import get_logger

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
BG_COLOR = (15, 15, 25)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class _AutomataSaveState:
    """Минимальный адаптер снимка автоматов к формату сохранения."""

    def __init__(self, snapshot):
        self.snapshot = dict(snapshot or {})

    def to_snapshot(self):
        return {"automata": self.snapshot}


class _WorldSaveState:
    """Адаптер мира: состояние живёт в ``storyline.state.world``.

    ``Core41WorldEngine`` не требует отдельного состояния кампании.
    Контейнер помечает режим, а полный снимок мира лежит в
    ``storyline.state.world``.
    """

    def to_snapshot(self):
        return {"mode": "world"}


class _StrategySaveState:
    """Адаптер стратегии: состояние живёт в ``storyline.state.strategy``."""

    def to_snapshot(self):
        return {"mode": "strategy"}


logger = get_logger("view.app")


def _find_first_valid_ttf():
    fonts_dir = os.path.normpath(
        os.path.join(BASE_DIR, "..", "assets", "fonts")
    )
    if not os.path.isdir(fonts_dir):
        return None
    for filename in sorted(os.listdir(fonts_dir)):
        if filename.lower().endswith(".ttf"):
            path = os.path.join(fonts_dir, filename)
            try:
                font = pygame.font.Font(path, 12)
                if font.render("Test", True, (255, 255, 255)) is not None:
                    return path
            except (OSError, TypeError, pygame.error):
                continue
    return None


pygame.font.init()


class _LocalizedFont(pygame.font.Font):
    """Шрифт, который переводит готовые подписи перед отрисовкой.

    Централизованный перевод на уровне рендера избавляет экраны от
    сотен парных вызовов ``tr`` и работает для динамических строк.
    """

    def render(self, text, antialias, color, background=None):
        return super().render(
            translate_text(text), antialias, color, background
        )

    def size(self, text):
        """Мерить ту же строку, которая будет нарисована."""
        return super().size(translate_text(text))


# Подменяем фабрику до создания шрифтов приложения: C-тип pygame нельзя
# патчить по методу, но модульный атрибут ``Font`` заменяется.
pygame.font.Font = _LocalizedFont

FONT_PATH = _find_first_valid_ttf()


def load_font(size):
    if FONT_PATH:
        try:
            return pygame.font.Font(FONT_PATH, size)
        except (OSError, TypeError, pygame.error):
            pass
    logger.warning("Шрифт не найден или не работает, использую встроенный")
    return pygame.font.Font(None, size)
