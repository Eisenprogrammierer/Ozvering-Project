import pygame

from ..ui.screen_manager import BaseScreen
from ..ui.widgets import Button, Panel
from view.support.save_system import list_saves, delete_save
from view.support.log_journal import get_logger

logger = get_logger("view.saves_menu")

MAX_VISIBLE_SAVES = 7


class SavesMenuScreen(BaseScreen):

    def __init__(self, app):
        super().__init__(app)
        self.panel = Panel((340, 90, 600, 540))
        self.buttons = []
        self.message = ""
        self.saves = list_saves()
        self.empty = not self.saves
        self.page = 0
        self.page_size = MAX_VISIBLE_SAVES
        self.page_count = max(
            1,
            (len(self.saves) + self.page_size - 1) // self.page_size,
        )
        self.pending_delete = None
        self._rebuild_buttons()
        logger.info(
            "Меню сохранений открыто: сохранений=%d, страниц=%d",
            len(self.saves),
            self.page_count,
        )

    @property
    def visible_saves(self):
        start = self.page * self.page_size
        return self.saves[start:start + self.page_size]

    def _rebuild_buttons(self):
        app = self.app
        self.buttons = []
        y = 160
        for entry in self.visible_saves:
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
        if self.page_count > 1:
            previous = Button(
                (380, 496, 44, 32),
                "◀",
                app.font_small,
                lambda: self.change_page(-1),
            )
            previous.enabled = self.page > 0
            following = Button(
                (796, 496, 44, 32),
                "▶",
                app.font_small,
                lambda: self.change_page(1),
            )
            following.enabled = self.page < self.page_count - 1
            self.buttons.extend((previous, following))
        self.buttons.append(
            Button(
                (380, 540, 260, 38),
                "Новое сохранение",
                app.font_small,
                self.new_save,
            )
        )
        self.buttons.append(
            Button(
                (660, 540, 200, 38),
                "Назад",
                app.font_body,
                app.manager.pop,
            )
        )

    def change_page(self, delta):
        page = max(
            0,
            min(self.page_count - 1, self.page + int(delta)),
        )
        if page == self.page:
            return
        self.page = page
        self.pending_delete = None
        self.message = ""
        self._rebuild_buttons()
        logger.info(
            "Страница сохранений: %d/%d",
            self.page + 1,
            self.page_count,
        )

    def load(self, name):
        self.pending_delete = None
        logger.info("Загрузка сохранения: %s", name)
        if not self.app.load_game(name):
            self.message = (
                "Не удалось загрузить сохранение: файл повреждён, "
                "несовместим или неполон."
            )
            logger.warning("Загрузка отклонена: %s", name)

    def delete(self, name):
        if self.pending_delete != name:
            self.pending_delete = name
            self.message = (
                "Удалить сохранение «%s»? Нажмите X ещё раз." % name
            )
            logger.info("Запрошено подтверждение удаления: %s", name)
            return
        self.pending_delete = None
        logger.info("Удаление сохранения: %s", name)
        if not delete_save(name):
            self.message = "Не удалось удалить сохранение."
            logger.warning("Удаление не выполнено: %s", name)
            return
        self.app.manager.pop()
        self.app.open_saves()

    def new_save(self):
        self.pending_delete = None
        slot_name = self._slot_name()
        if slot_name is None:
            self.message = "Нет активной игры для сохранения."
            logger.warning("Сохранение недоступно: нет активного режима")
            return
        logger.info("Создание нового сохранения: %s", slot_name)
        if self.app.save_game(slot_name) is None:
            self.message = "Не удалось записать сохранение."
            logger.warning("Сохранение не создано: %s", slot_name)
            return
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
        if event.type == pygame.MOUSEWHEEL:
            if event.y:
                self.change_page(-1 if event.y > 0 else 1)
            return
        for button in self.buttons:
            if button.handle_event(event):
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
        if self.page_count > 1 and self.visible_saves:
            first = self.page * self.page_size + 1
            last = first + len(self.visible_saves) - 1
            info = "Сохранения %d–%d из %d" % (
                first,
                last,
                len(self.saves),
            )
            surf = self.app.font_tiny.render(info, True, (150, 150, 160))
            screen.blit(surf, surf.get_rect(center=(640, 512)))
        for button in self.buttons:
            button.draw(screen)
        if self.message:
            note = self.app.font_small.render(
                self.message, True, (230, 160, 120)
            )
            screen.blit(note, note.get_rect(center=(640, 595)))
