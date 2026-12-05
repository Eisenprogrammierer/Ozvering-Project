from ozvering_i18n import LANGUAGE_LABELS, get_language, tr

from ..ui.screen_manager import BaseScreen
from ..ui.widgets import Button, FlagButton
from ..ui.asset_loader import AssetLoader
from view.support.save_system import list_compatible_saves
from view.support.log_journal import get_logger

logger = get_logger("view.main_menu")


class MainMenuScreen(BaseScreen):

    escape_action = "none"

    def __init__(self, app):
        super().__init__(app)
        self.bg = AssetLoader.load("menus/main_menu_bg", (1280, 720))
        self._rebuild()
        logger.info(
            "Главное меню инициализировано: сохранений=%s, язык=%s",
            "есть" if self._has_saves else "нет",
            get_language(),
        )

    def _rebuild(self):
        app = self.app
        self._has_saves = bool(list_compatible_saves())
        self.btn_continue = Button(
            (500, 272, 280, 50),
            tr("Продолжить", "Continue"),
            app.font_body,
            app.continue_game,
        )
        self.btn_continue.enabled = self._has_saves
        language = get_language()
        self.buttons = [
            Button(
                (500, 215, 280, 50),
                tr("Новая игра", "New game"),
                app.font_body,
                app.new_game,
            ),
            self.btn_continue,
            Button(
                (500, 329, 280, 50),
                tr("Быстрая кампания", "Quick campaign"),
                app.font_body,
                app.quick_campaign,
            ),
            Button(
                (500, 386, 280, 50),
                tr("Сохранения", "Saves"),
                app.font_body,
                app.open_saves,
            ),
            Button(
                (500, 443, 280, 50),
                tr("Как играть", "How to play"),
                app.font_body,
                app.open_how_to_play,
            ),
            Button(
                (500, 500, 280, 50),
                tr("Настройки", "Settings"),
                app.font_body,
                app.open_settings,
            ),
            Button(
                (500, 557, 280, 50),
                tr("Выход", "Quit"),
                app.font_body,
                app.quit,
            ),
            FlagButton(
                (986, 28, 132, 52),
                "ru",
                LANGUAGE_LABELS["ru"],
                app.font_small,
                lambda: app.set_language("ru"),
                selected=language == "ru",
            ),
            FlagButton(
                (1128, 28, 132, 52),
                "us",
                LANGUAGE_LABELS["en"],
                app.font_small,
                lambda: app.set_language("en"),
                selected=language == "en",
            ),
        ]

    def handle_event(self, event):
        for b in self.buttons:
            if b.handle_event(event):
                return

    def draw(self, screen):
        screen.blit(self.bg, (0, 0))
        title = self.app.font_title.render(
            tr("ОПЕРАЦИЯ «ОЗВЕРИН»", "OPERATION OZVERIN"),
            True,
            (220, 220, 230),
        )
        screen.blit(title, title.get_rect(center=(640, 170)))
        for b in self.buttons:
            b.draw(screen)
        credit = self.app.font_tiny.render(
            "Music by Kevin MacLeod", True, (150, 145, 135)
        )
        credit.set_alpha(165)
        rect = credit.get_rect(
            bottomright=(screen.get_width() - 16, screen.get_height() - 12)
        )
        screen.blit(credit, rect)
