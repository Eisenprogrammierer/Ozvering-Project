"""Минимальный runtime редактора автоматов.

Здесь живут только те функции pygame, которые нужны ``automata.app``:
инициализация окна, подбор размера и шрифты. Раньше они приходили из
удалённой легаси-арены.
"""

from __future__ import annotations

import logging
import traceback

import pygame


FPS = 60
SCREEN_W, SCREEN_H = 1024, 640


class _Log:

    def __init__(self):
        self._logger = logging.getLogger("automata.runtime")

    def info(self, msg):
        self._logger.info(msg)

    def warn(self, msg):
        self._logger.warning(msg)

    def debug(self, msg):
        self._logger.debug(msg)

    def exc(self, where, err, key=None):
        text = "".join(
            traceback.format_exception(type(err), err, err.__traceback__)
        ).rstrip()
        self._logger.error(
            "%s: %s: %s\n%s", where, type(err).__name__, err, text
        )


LOG = _Log()


def init_pygame_minimal():
    try:
        pygame.display.init()
    except pygame.error as exc:
        LOG.warn("pygame.display.init(): %s" % exc)
    try:
        pygame.font.init()
    except pygame.error as exc:
        LOG.warn("pygame.font.init(): %s" % exc)


def quit_pygame():
    try:
        pygame.display.quit()
    except pygame.error as exc:
        LOG.warn("pygame.display.quit(): %s" % exc)
    try:
        pygame.font.quit()
    except pygame.error as exc:
        LOG.warn("pygame.font.quit(): %s" % exc)


def compute_window_size():
    base_w, base_h = SCREEN_W, SCREEN_H
    try:
        info = pygame.display.Info()
        dw, dh = int(info.current_w), int(info.current_h)
    except pygame.error as exc:
        LOG.warn("compute_window_size: display.Info() недоступен (%s)" % exc)
        return base_w, base_h
    if dw < base_w or dh < base_h:
        return base_w, base_h
    avail_w = int(dw * 0.92)
    avail_h = int(dh * 0.90)
    width = min(avail_w, int(avail_h * 12 / 9))
    height = int(width * 9 / 12)
    width -= width % 2
    height -= height % 2
    return max(base_w, width), max(base_h, height)


def _probe_font():
    try:
        pygame.font.init()
        try:
            pygame.font.set_sdl_ttf_default(True)
        except (AttributeError, pygame.error):
            pass
        probe = pygame.font.Font(None, 17)
        if probe.size("A")[0] <= 0:
            return None
        return probe
    except (pygame.error, OSError) as exc:
        LOG.warn("шрифт недоступен: %s" % exc)
        return None


class _Font:

    def __init__(self, font):
        self._font = font

    def render(self, text, antialias=True, color=(255, 255, 255)):
        text = str(text)
        try:
            return self._font.render(text, bool(antialias), color)
        except (pygame.error, OSError):
            surface = pygame.Surface(
                (max(1, len(text) * 7), 14), pygame.SRCALPHA
            )
            pygame.draw.rect(surface, color, surface.get_rect(), 1)
            return surface

    def size(self, text):
        return self._font.size(str(text))


class _EmptyFont:

    def render(self, text, antialias=True, color=(255, 255, 255)):
        surface = pygame.Surface(
            (max(1, len(str(text)) * 7), 14), pygame.SRCALPHA
        )
        surface.fill((0, 0, 0, 0))
        return surface

    def size(self, text):
        return max(1, len(str(text)) * 7), 14


class FontSet:

    def __init__(self):
        self.pygame_font = None
        self.cyrillic_ok = False
        self.note = ""
        self._f_default = _EmptyFont()
        self._f_small = _EmptyFont()
        self._f_big = _EmptyFont()

    @property
    def is_bitmap(self):
        return self.pygame_font is None

    def setup(self, probe):
        if probe is not None:
            try:
                self.pygame_font = pygame.font
                self._f_default = _Font(probe)
                self._f_small = _Font(pygame.font.Font(None, 14))
                self._f_big = _Font(pygame.font.Font(None, 24))
                self.cyrillic_ok = (
                    self._f_default.size("Я")[0] > 0
                    and self._f_default.render(
                        "Я", True, (255, 255, 255)
                    ).get_width()
                    > 0
                )
                return
            except (pygame.error, OSError) as exc:
                self.note = str(exc)
                self.pygame_font = None
        self.note = self.note or "pygame.font unavailable"
        self.cyrillic_ok = False
        self._f_default = _EmptyFont()
        self._f_small = _EmptyFont()
        self._f_big = _EmptyFont()

    def _pick(self, name):
        return {
            "default": self._f_default,
            "small": self._f_small,
            "big": self._f_big,
        }[name]

    @property
    def font(self):
        return self._pick("default")

    @property
    def font_s(self):
        return self._pick("small")

    @property
    def font_b(self):
        return self._pick("big")
