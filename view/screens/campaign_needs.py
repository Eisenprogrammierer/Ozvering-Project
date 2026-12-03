"""Вкладка потребностей героя.

Главный экран кампании перегружен, поэтому полный список нужд живёт
здесь: иконка, имя и качественная полоса без числовых шкал. На главном
экране остаются только те иконки, которые вышли из спокойной полосы.

Игрок управляет ресурсами фракции, а не нуждами чужих людей: личная
забота ``feed``/``rest``/``treat`` помечена в данных как ``self_only`` и
доступна только герою. Нужды остальных персонажей закрывает бытовая
рутина за счёт снабжения и положения.
"""

from __future__ import annotations

import pygame

from ..ui.overlays import OverlayScreen
from ..ui.placeholders import icon_surface
from ..ui.text_layout import fit_line, wrap_text
from view.support.log_journal import get_logger
from view.support.metrics import (
    cost_phrase,
    effect_phrase,
    need_band,
    need_icon_name,
    need_label,
)

logger = get_logger("view.campaign_needs")

PANEL_RECT = (200, 40, 880, 640)
NEEDS_RECT = pygame.Rect(220, 166, 470, 440)
CARE_RECT = pygame.Rect(710, 166, 350, 440)
CELL_W = 232
CELL_H = 50
CARE_ROW_H = 66

TEXT = (226, 231, 239)
MUTED = (150, 162, 180)
DIM = (108, 120, 138)
GOOD = (110, 200, 150)
BAD = (216, 106, 106)
WARN = (230, 184, 96)
PANEL_BORDER = (58, 70, 92)
BUTTON = (46, 86, 138)
BUTTON_OFF = (46, 50, 62)

BAND_COLORS = {
    "calm": MUTED,
    "strained": WARN,
    "urgent": (235, 150, 80),
    "critical": BAD,
}

ASSET_LABELS = {
    "legitimacy": "законность",
    "influence": "влияние",
    "cohesion": "сплочённость",
    "supply": "снабжение",
    "fear": "страх",
    "morale": "мораль",
    "energy": "энергия",
}
try:
    from campaign.defaults import default_dict

    ASSET_LABELS = default_dict("asset_labels")
except Exception:  # pragma: no cover - UI не должен падать без конфига
    pass


def _cost_text(cost):
    parts = []
    for key, value in (cost or {}).items():
        label = ASSET_LABELS.get(str(key), str(key))
        parts.append(cost_phrase(label, value))
    return ", ".join(parts)


class NeedsOverlay(OverlayScreen):

    escape_action = "pop"

    def __init__(self, app, campaign):
        super().__init__(app, PANEL_RECT)
        self.campaign = campaign
        self.message = ""
        self._care_rects = self._care_rects_now()
        logger.info("Открытие вкладки потребностей героя")

    def _hero(self):
        return self.campaign.avatar_character()

    def _hero_id(self):
        hero = self._hero()
        if hero is not None:
            return str(getattr(hero, "campaign_id", "") or "")
        avatar = getattr(self.campaign, "avatar", None)
        return str(getattr(avatar, "character_id", "") or "")

    def _need_items(self):
        hero = self._hero()
        if hero is None:
            return []
        items = []
        for key, value in (getattr(hero, "needs", {}) or {}).items():
            band = need_band(key, value)
            items.append(
                {
                    "key": str(key),
                    "value": float(value),
                    "band": band["key"],
                    "band_label": band["label"],
                    "label": need_label(key),
                    "icon": need_icon_name(key, value),
                }
            )
        rank = {"critical": 3, "urgent": 2, "strained": 1, "calm": 0}
        items.sort(
            key=lambda item: (
                -rank.get(item["band"], 0),
                -item["value"],
                item["label"],
            )
        )
        return items

    def _care_options(self):
        """Личная забота: только взаимодействия с ``self_only``."""
        hero = self._hero()
        if hero is None or bool(getattr(hero, "is_dead", False)):
            return []
        hero_id = self._hero_id()
        if not hero_id:
            return []
        try:
            options = self.campaign.character_interaction_options(
                self.campaign.player_side, hero_id
            )
        except Exception:
            logger.exception("Не удалось собрать личную заботу")
            return []
        return [
            option
            for option in options
            if option.get("target_is_self")
            and option.get("allow_self")
            and option.get("interaction", {}).get("self_only")
        ]

    def _perform(self, option):
        hero_id = self._hero_id()
        result = self.campaign.perform_character_interaction(
            self.campaign.player_side,
            hero_id,
            option.get("id"),
        )
        if result.get("ok"):
            if result.get("started"):
                self.message = "%s: взято в работу." % option.get("label")
            else:
                self.message = "%s: готово." % option.get("label")
        else:
            self.message = "%s: %s" % (
                option.get("label") or "забота",
                result.get("reason") or "недоступно",
            )
        logger.info(
            "Личная забота %s: %s",
            option.get("id"),
            self.message,
        )

    def _care_rects_now(self, options=None):
        if options is None:
            options = self._care_options()
        rects = []
        for index, option in enumerate(options):
            rects.append(
                (
                    pygame.Rect(
                        CARE_RECT.x,
                        CARE_RECT.y + 34 + index * CARE_ROW_H,
                        CARE_RECT.width,
                        CARE_ROW_H - 8,
                    ),
                    option,
                )
            )
        return rects

    def handle_event(self, event):
        if self.close_btn.handle_event(event):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, option in self._care_rects:
                if rect.collidepoint(event.pos) and option.get("enabled"):
                    self._perform(option)
                    return

    def _draw_need_grid(self, screen, items):
        columns = 2
        rows = (len(items) + columns - 1) // columns
        for index, item in enumerate(items):
            column = index // max(1, rows)
            row = index % max(1, rows)
            x = NEEDS_RECT.x + column * CELL_W
            y = NEEDS_RECT.y + 34 + row * CELL_H
            color = BAND_COLORS.get(item["band"], MUTED)
            screen.blit(icon_surface(item["icon"], (22, 22)), (x, y + 4))
            screen.blit(
                self.app.font_small.render(
                    fit_line(self.app.font_small, item["label"], 170),
                    True,
                    TEXT,
                ),
                (x + 30, y),
            )
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny, item["band_label"], 170
                    ),
                    True,
                    color,
                ),
                (x + 30, y + 22),
            )
        if not items:
            screen.blit(
                self.app.font_small.render(
                    "У героя нет наблюдаемых потребностей.", True, MUTED
                ),
                (NEEDS_RECT.x, NEEDS_RECT.y + 34),
            )

    def _draw_care(self, screen, options):
        for rect, option in self._care_rects:
            enabled = bool(option.get("enabled"))
            pygame.draw.rect(
                screen,
                BUTTON if enabled else BUTTON_OFF,
                rect,
                border_radius=7,
            )
            pygame.draw.rect(
                screen, PANEL_BORDER, rect, 1, border_radius=7
            )
            title = str(option.get("label") or option.get("id") or "")
            screen.blit(
                self.app.font_small.render(
                    fit_line(self.app.font_small, title, rect.width - 16),
                    True,
                    TEXT if enabled else DIM,
                ),
                (rect.x + 10, rect.y + 5),
            )
            cost = _cost_text(option.get("cost"))
            if cost:
                screen.blit(
                    self.app.font_tiny.render(
                        fit_line(
                            self.app.font_tiny,
                            "цена — %s" % cost,
                            rect.width - 16,
                        ),
                        True,
                        DIM,
                    ),
                    (rect.x + 10, rect.y + 22),
                )
            effect_parts = [
                effect_phrase(need_label(key), value)
                for key, value in (option.get("needs") or {}).items()
            ]
            detail = " · ".join(effect_parts)
            if not enabled and option.get("reason"):
                detail = str(option.get("reason"))
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(self.app.font_tiny, detail, rect.width - 16),
                    True,
                    GOOD if enabled else WARN,
                ),
                (rect.x + 10, rect.y + 37),
            )
        if not options:
            message = (
                "Герой мёртв: забота недоступна."
                if self._hero() is not None
                and bool(getattr(self._hero(), "is_dead", False))
                else "Нет личной заботы в данных фракции."
            )
            screen.blit(
                self.app.font_small.render(
                    fit_line(self.app.font_small, message, CARE_RECT.width),
                    True,
                    MUTED,
                ),
                (CARE_RECT.x, CARE_RECT.y + 40),
            )

    def _draw_resources(self, screen):
        faction = self.campaign.faction(self.campaign.player_side)
        if faction is None:
            return
        y = CARE_RECT.bottom - 92
        screen.blit(
            self.app.font_tiny.render("РЕСУРСЫ ФРАКЦИИ", True, MUTED),
            (CARE_RECT.x, y),
        )
        y += 22
        for key in ("supply", "energy", "influence"):
            label = ASSET_LABELS.get(key, key)
            value = float(faction.asset(key))
            screen.blit(
                self.app.font_tiny.render(
                    "%s — «%s»"
                    % (
                        label,
                        "скудно"
                        if value < 0.25
                        else "умеренно"
                        if value < 0.5
                        else "достаточно",
                    ),
                    True,
                    TEXT,
                ),
                (CARE_RECT.x, y),
            )
            y += 20
        screen.blit(
            self.app.font_tiny.render(
                "Чужие нужды закрывает бытовая рутина за счёт этих запасов.",
                True,
                DIM,
            ),
            (CARE_RECT.x, y + 4),
        )

    def draw(self, screen):
        self.draw_base(screen, "ПОТРЕБНОСТИ ГЕРОЯ")
        panel = self.panel.rect
        # Плотная подложка под содержимым: главный экран просвечивает
        # сквозь полупрозрачную панель и мешает читать длинный список.
        pygame.draw.rect(
            screen,
            (18, 23, 33),
            pygame.Rect(
                panel.x + 4,
                panel.y + 44,
                panel.width - 8,
                panel.height - 50,
            ),
            border_radius=6,
        )
        hero = self._hero()
        if hero is None:
            screen.blit(
                self.app.font_small.render(
                    "В этой кампании нет героя: личные нужды не ведутся.",
                    True,
                    MUTED,
                ),
                (panel.x + 20, panel.y + 60),
            )
            return
        subtitle = "%s · %s" % (
            getattr(hero, "name", "герой"),
            getattr(hero, "campaign_post", "") or "без должности",
        )
        screen.blit(
            self.app.font_small.render(
                fit_line(self.app.font_small, subtitle, panel.width - 40),
                True,
                TEXT,
            ),
            (panel.x + 20, panel.y + 50),
        )
        screen.blit(
            self.app.font_tiny.render(
                "Полоса — личный порог нужды, не общая шкала. "
                "Числа остаются в отчётах и снимках.",
                True,
                DIM,
            ),
            (panel.x + 20, panel.y + 74),
        )
        screen.blit(
            self.app.font_tiny.render("СОСТОЯНИЕ", True, MUTED),
            (NEEDS_RECT.x, NEEDS_RECT.y + 8),
        )
        screen.blit(
            self.app.font_tiny.render("ЛИЧНАЯ ЗАБОТА", True, MUTED),
            (CARE_RECT.x, CARE_RECT.y + 8),
        )
        items = self._need_items()
        options = self._care_options()
        self._care_rects = self._care_rects_now(options)
        self._draw_need_grid(screen, items)
        self._draw_care(screen, options)
        self._draw_resources(screen)
        if self.message:
            for line in wrap_text(
                self.app.font_tiny, self.message, panel.width - 40
            )[:2]:
                screen.blit(
                    self.app.font_tiny.render(line, True, GOOD),
                    (panel.x + 20, panel.bottom - 42),
                )
