import os

import pygame

from ..ui.screen_manager import BaseScreen
from ..ui.widgets import Button, Panel
from view.support.save_system import list_saves, delete_save
from view.support.log_journal import get_logger

logger = get_logger("view.saves_menu")

SAVES_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "saves")
)
MAX_VISIBLE_SAVES = 7


class SavesMenuScreen(BaseScreen):

    def __init__(self, app):
        super().__init__(app)
        self.panel = Panel((340, 90, 600, 540))
        self.buttons = []
        saves = list_saves()
        self.empty = not saves
        logger.info("Меню сохранений открыто: сохранений=%d", len(saves))
        y = 160
        for entry in saves[:MAX_VISIBLE_SAVES]:
            label = entry["name"]
            if entry["timestamp"]:
                label = f"{entry['name']}  ({entry['timestamp'][:16]})"
            if not entry.get("compatible", True):
                label += "  · несовместимо"
            load_button = Button(
                (380, y, 440, 40),
                label,
                app.font_small,
                lambda n=entry["name"]: self.load(n),
            )
            load_button.enabled = bool(entry.get("compatible", True))
            self.buttons.append(load_button)
            self.buttons.append(
                Button(
                    (830, y, 70, 40),
                    "X",
                    app.font_small,
                    lambda n=entry["name"]: self.delete(n),
                )
            )
            y += 48
        self.buttons.append(
            Button(
                (380, 530, 260, 40),
                "Новое сохранение",
                app.font_small,
                self.new_save,
            )
        )
        self.buttons.append(
            Button(
                (660, 530, 200, 40),
                "Назад",
                app.font_body,
                app.manager.pop,
            )
        )

    def load(self, name):
        logger.info("Загрузка сохранения: %s", name)
        self.app.load_game(name)

    def delete(self, name):
        logger.info("Удаление сохранения: %s", name)
        delete_save(name)
        self.app.manager.pop()
        self.app.open_saves()

    def new_save(self):
        slot_name = self._slot_name()
        if slot_name is None:
            logger.warning("Сохранение недоступно: нет активного режима")
            return
        logger.info("Создание нового сохранения: %s", slot_name)
        self.app.save_game(slot_name)
        self.app.manager.pop()
        self.app.open_saves()

    def _slot_name(self):
        campaign = getattr(self.app, "automata_campaign", None)
        if campaign is not None:
            turn = int(getattr(campaign, "turn", 0) or 0)
            return f"automata_turn{turn}"
        strategy = getattr(self.app, "strategy", None)
        if strategy is not None:
            day = int(getattr(strategy, "day", 1) or 1)
            return f"strategy_day{day}"
        world = getattr(self.app, "world", None)
        if world is not None:
            day = int(getattr(world, "day", 1) or 1)
            return f"world_day{day}"
        return None

    def handle_event(self, event):
        for b in self.buttons:
            if b.handle_event(event):
                return

    def draw(self, screen):
        self.panel.draw(screen)
        title = self.app.font_body.render("Сохранения", True, (220, 220, 230))
        screen.blit(title, title.get_rect(center=(640, 125)))
        if self.empty:
            msg = self.app.font_small.render(
                "Пока пусто", True, (150, 150, 160)
            )
            screen.blit(msg, msg.get_rect(center=(640, 300)))
        for b in self.buttons:
            b.draw(screen)
