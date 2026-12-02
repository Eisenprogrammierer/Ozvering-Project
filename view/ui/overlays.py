"""Базовый оверлей и журнал последнего тика.

Здесь остались только вещи, общие для современных кампаний: рамка
``OverlayScreen`` (её переиспользуют доклады, процессы и эмуляция
времени) и ``TurnLogOverlay``, который читает события кампании
автоматов. Военные оверлеи легаси-RTS удалены вместе с ней.
"""

import pygame

from .screen_manager import BaseScreen
from .widgets import Button, Panel


class OverlayScreen(BaseScreen):

    def __init__(self, app, rect):
        super().__init__(app)
        self.panel = Panel(rect)
        self.close_btn = Button(
            (rect[0] + rect[2] - 46, rect[1] + 8, 38, 34),
            "X",
            app.font_body,
            app.manager.pop,
        )

    def draw_base(self, screen, title):
        dim = pygame.Surface((1280, 720), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 140))
        screen.blit(dim, (0, 0))
        self.panel.draw(screen)
        t = self.app.font_body.render(title, True, (220, 220, 230))
        screen.blit(t, (self.panel.rect.x + 20, self.panel.rect.y + 14))
        self.close_btn.draw(screen)


class TurnLogOverlay(OverlayScreen):

    def __init__(self, app):
        super().__init__(app, (240, 60, 800, 600))

    def handle_event(self, event):
        if self.close_btn.handle_event(event):
            return

    def _entries(self):
        """Последние события кампании автоматов или мира.

        Лог нельзя читать через военный ``engine.state``: его больше нет.
        Источник — события текущей кампании, а если их нет, оверлей честно
        показывает «Нет событий.».
        """

        campaign = getattr(self.app, "automata_campaign", None)
        source = (
            getattr(campaign, "events", None)
            or getattr(campaign, "log", None)
            or ()
        ) if campaign is not None else ()
        entries = []
        for item in list(source)[-30:]:
            data = item if isinstance(item, dict) else {}
            tick = data.get("turn", data.get("tick", "?"))
            message = (
                data.get("text")
                or data.get("message")
                or data.get("label")
                or ""
            )
            entries.append((tick, message))
        return entries

    def draw(self, screen):
        self.draw_base(screen, "Лог последнего тика")
        y = 130
        entries = self._entries()
        if not entries:
            screen.blit(
                self.app.font_small.render(
                    "Нет событий.", True, (180, 180, 190)
                ),
                (270, y),
            )
            return
        for tick, message in entries:
            line = f"[{tick}] {message}"
            if len(line) > 96:
                line = line[:93] + "..."
            screen.blit(
                self.app.font_small.render(line, True, (210, 210, 220)),
                (270, y),
            )
            y += 22
            if y > 620:
                break
