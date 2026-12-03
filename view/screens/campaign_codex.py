"""Кодекс кампании: персонажи и автоматы пресета.

Экран показывает то, что уже собрано в ``CampaignPreset``: людей, фракции
и органы-автоматы. Если кампания запущена, выбранную запись своей фракции
можно сразу усилить: для персонажа доступны повышение, награда, поддержка
и допрос, для органа — усиление, реформа, чистка и снабжение. Действия
занимают личный слот исполнителя и не требуют перехода в сеть.

В блоке действий показывается ожидаемый отчёт обработчика на текущем
снимке (``build_interaction_work`` → ``handlers.receive``), без применения.
Это превью: если контент без ``template``, честно помечается как legacy.
"""

from __future__ import annotations

import pygame

from ..ui.placeholders import backdrop_surface, icon_surface
from ..ui.portraits import draw_portrait
from ..ui.screen_manager import BaseScreen
from ..ui.text_layout import draw_fitted, fit_line, wrap_text
from ..ui.widgets import Button, Panel
from view.support.log_journal import get_logger
from view.support.metrics import (
    amount_phrase,
    delta_phrase,
    effect_phrase,
    efficiency_phrase,
    metric_phrase,
    need_icon_name,
    need_phrase,
)

logger = get_logger("view.campaign_codex")


def _trait_label(key):
    from character_traits import load_traits

    definition = load_traits().traits.get(str(key))
    return definition.label if definition is not None else str(key)


WIDTH, HEIGHT = 1280, 720
PANEL_RECT = pygame.Rect(30, 30, 1220, 660)
LIST_RECT = pygame.Rect(56, 170, 390, 450)
DETAIL_RECT = pygame.Rect(466, 170, 758, 450)
ROW_H = 26
ACTION_AREA_H = 110
ACTION_COL_GAP = 10
ACTION_ROW_H = 28
TEXT = (226, 231, 239)
MUTED = (150, 162, 180)
DIM = (108, 120, 138)
ACCENT = (80, 150, 220)
GOOD = (110, 200, 150)
BAD = (216, 106, 106)
WARN = (230, 184, 96)
PANEL_BORDER = (58, 70, 92)

TABS = (("characters", "Персонажи"), ("automata", "Автоматы"))
KIND_LABELS = {
    "organization": "организация",
    "faction": "фракция",
    "organ": "орган",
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


def _effect_to_text(effect):
    if not isinstance(effect, dict) or not effect:
        return ""
    parts = []
    for key, value in effect.items():
        try:
            number = float(value)
        except (TypeError, ValueError):
            parts.append("%s %s" % (ASSET_LABELS.get(key, key), value))
            continue
        parts.append(
            effect_phrase(ASSET_LABELS.get(key, key), number)
        )
    return " · ".join(parts)


def _projection_text(projections):
    if not isinstance(projections, dict) or not projections:
        return ""
    parts = []
    self_part = _effect_to_text(projections.get("self"))
    target_part = _effect_to_text(projections.get("target"))
    if self_part:
        parts.append("вы: %s" % self_part)
    if target_part:
        parts.append("цель: %s" % target_part)
    return "; ".join(parts)


def _interaction_preview(campaign, kind, owner_id, interaction):
    """Симулировать обработчик взаимодействия на текущем снимке.

    ``kind`` — ``"character"`` или ``"organ"``. ``owner_id`` — id
    персонажа/органа. Возвращает ``(plan, report_ok, report_fail)``
    или ``None``. Ничего не применяет.
    """
    if campaign is None or interaction is None:
        return None
    faction = campaign.faction(campaign.player_side)
    if faction is None:
        return None
    try:
        from campaign.work import build_interaction_work
        from campaign.handlers import receive as handler_receive
    except Exception:
        return None
    record = dict(interaction)
    if kind == "character":
        record["character_id"] = str(owner_id)
        plan = build_interaction_work(
            record, "character_interaction", faction, faction, campaign
        )
    else:
        record["organ_id"] = str(owner_id)
        plan = build_interaction_work(
            record, "organ_interaction", faction, faction, campaign
        )
    if plan is None:
        return None
    work = plan.to_work()
    reports = {}
    for success in (True, False):
        try:
            reports[success] = handler_receive(
                work, plan, faction, faction, campaign, success=success
            )
        except Exception:
            reports[success] = None
    if reports.get(True) is None and reports.get(False) is None:
        return None
    return plan, reports.get(True), reports.get(False)


class CampaignCodexScreen(BaseScreen):

    def __init__(self, app):
        super().__init__(app)
        self.panel = Panel(PANEL_RECT)
        self.preset = getattr(app, "campaign_preset", None)
        self.campaign = getattr(app, "automata_campaign", None)
        self.tab = "characters"
        self.scroll = {"characters": 0, "automata": 0}
        self.selected = {"characters": 0, "automata": 0}
        self.action_message = ""
        self.last_action_result = None
        self.characters = list(
            getattr(self.preset, "characters", ()) or ()
        )
        self.all_automata = list(
            getattr(self.preset, "automata", ()) or ()
        )
        self.automata = [
            item
            for item in self.all_automata
            if item.get("kind") != "organization"
        ]
        self._faction_names = {}
        self._organization_names = {}
        self._owner_sides = {}
        if self.preset is not None:
            for faction in getattr(self.preset, "factions", ()) or ():
                self._faction_names[faction.get("id")] = faction.get("name")
                self._faction_names[faction.get("side")] = faction.get("name")
                for key in (faction.get("id"), faction.get("side")):
                    if key:
                        self._owner_sides[key] = faction.get("side")
            for organization in (
                getattr(self.preset, "organizations", ()) or ()
            ):
                self._organization_names[organization.get("id")] = (
                    organization.get("name")
                )
                if organization.get("id"):
                    self._owner_sides[organization.get("id")] = (
                        organization.get("side")
                    )
        self.tab_buttons = [
            Button(
                (56 + index * 210, 108, 200, 40),
                label,
                app.font_small,
                lambda value=key: self.set_tab(value),
            )
            for index, (key, label) in enumerate(TABS)
        ]
        self.back_button = Button(
            (1090, 630, 140, 40),
            "Назад",
            app.font_body,
            app.manager.pop,
            backdrop="menus/codex_back",
            backdrop_alpha=45,
        )
        self.buttons = self.tab_buttons + [self.back_button]
        logger.info(
            "Кодекс кампании: персонажей=%d, автоматов=%d",
            len(self.characters),
            len(self.automata),
        )

    @property
    def rows(self):
        return self.characters if self.tab == "characters" else self.automata

    def set_tab(self, tab):
        if tab not in ("characters", "automata"):
            return
        self.tab = tab
        self.action_message = ""
        logger.debug("Кодекс: вкладка %s", tab)

    def _visible_rows(self):
        return max(1, (LIST_RECT.height - 12) // ROW_H)

    def select(self, index):
        if index < 0 or index >= len(self.rows):
            return
        if index != self.selected[self.tab]:
            self.action_message = ""
        self.selected[self.tab] = index

    def scroll_by(self, amount):
        maximum = max(0, len(self.rows) - self._visible_rows())
        self.scroll[self.tab] = max(
            0,
            min(maximum, self.scroll[self.tab] + int(amount)),
        )

    def _row_label(self, index, item):
        if self.tab == "characters":
            faction = self._faction_names.get(item.get("faction_id"), "")
            flags = ""
            if item.get("is_player"):
                flags = " (вы)"
            elif item.get("is_faction_leader"):
                flags = " (лидер)"
            text = "%s%s — %s" % (
                item.get("name", "?"),
                flags,
                faction or item.get("side", "?"),
            )
            post = item.get("post")
            if post:
                text += " · %s" % post
            return text
        kind = KIND_LABELS.get(item.get("kind"), item.get("kind", "?"))
        owner = (
            self._faction_names.get(item.get("owner_id"))
            or self._organization_names.get(item.get("owner_id"))
            or item.get("side", "")
        )
        text = "%s · %s" % (item.get("name", "?"), kind)
        if owner:
            text += " · %s" % owner
        return text

    def _player_side(self):
        return getattr(self.campaign, "player_side", None)

    def _slots_label(self):
        if self.campaign is None:
            return "слоты —"
        slots = self.campaign.slot_state(self._player_side())
        return "слоты %d/%d" % (slots["used"], slots["slots"])

    def _item_side(self, item):
        """Сторона записи: явное поле или владелец из пресета."""
        if item is None:
            return ""
        side = str(item.get("side") or "")
        if side:
            return side
        for key in (
            item.get("owner_id"),
            item.get("faction_id"),
            item.get("organization_id"),
        ):
            if key and key in self._owner_sides:
                return str(self._owner_sides.get(key) or "")
        return ""

    def _selected_item(self):
        index = self.selected[self.tab]
        if index < 0 or index >= len(self.rows):
            return None
        return self.rows[index]

    def _player_owned(self, item):
        if item is None or self.campaign is None:
            return False
        side = self._item_side(item)
        return bool(side) and side == self._player_side()

    def _is_player_character(self, item):
        return bool(item and item.get("is_player"))

    def update(self, dt):
        """Кампания идёт в реальном времени и в кодексе."""
        if self.campaign is None:
            return
        before = self.campaign.turn
        self.campaign.advance_realtime(dt, snapshot=False)
        if self.campaign.turn != before:
            self._sync_storyline()

    def _live_character(self, item):
        if not self._player_owned(item):
            return None
        character = self.campaign.character(
            self._player_side(), item.get("id")
        )
        if character is None:
            return None
        faction = self.campaign.faction(self._player_side())
        return faction.character_snapshot(character) if faction else None

    def _organ_id(self, item):
        if self.campaign is None or self.tab != "automata":
            return None
        if item is None or item.get("kind") != "organ":
            return None
        if not self._player_owned(item):
            return None
        organ_id = str(item.get("organ_id") or "")
        if not organ_id:
            return None
        organ = self.campaign.organ(self._player_side(), organ_id)
        return organ.id if organ is not None else None

    def _live_organ(self, item):
        organ_id = self._organ_id(item)
        if organ_id is None:
            return None
        return self.campaign.organ(self._player_side(), organ_id)

    def _action_options(self):
        item = self._selected_item()
        if item is None or self.campaign is None:
            return []
        if not self._player_owned(item):
            return []
        if self.tab == "characters":
            # Действия с выбором цели (перевод) живут в экране сети:
            # в кодексе нет выбора органа-цели.
            return [
                option
                for option in self.campaign.character_interaction_options(
                    self._player_side(), item.get("id")
                )
                if option.get("target") != "organ"
            ]
        organ_id = self._organ_id(item)
        if organ_id is None:
            return []
        return self.campaign.organ_interaction_options(
            self._player_side(), organ_id
        )

    def _action_layout(self):
        options = self._action_options()[:4]
        if not options:
            return []
        item = self._selected_item()
        if self.tab == "characters":
            kind, owner_id = "character", item.get("id")
        else:
            kind, owner_id = "organ", self._organ_id(item)
        width = (
            DETAIL_RECT.width - 36 - ACTION_COL_GAP
        ) // 2
        top = DETAIL_RECT.bottom - ACTION_AREA_H + 26
        layout = []
        for index, option in enumerate(options):
            column = index % 2
            row = index // 2
            rect = pygame.Rect(
                DETAIL_RECT.x + 18 + column * (width + ACTION_COL_GAP),
                top + row * (ACTION_ROW_H + 2),
                width,
                ACTION_ROW_H,
            )
            preview = None
            try:
                preview = _interaction_preview(
                    self.campaign,
                    kind,
                    owner_id,
                    option.get("interaction"),
                )
            except Exception:
                preview = None
            layout.append((rect, kind, owner_id, option, preview))
        return layout

    def _sync_storyline(self):
        interp = getattr(self.app, "storyline_interpreter", None)
        if interp is None or self.campaign is None:
            return
        interp.state["automata"] = self.campaign.snapshot()

    def apply_action(self, kind, owner_id, interaction_id):
        """Применить действие из кодекса, не покидая экран."""
        if self.campaign is None:
            self.action_message = "Кампания не запущена."
            return None
        option = next(
            (
                item
                for item in self._action_options()
                if item["id"] == str(interaction_id)
            ),
            None,
        )
        if option is None:
            self.action_message = "Действие недоступно."
            return None
        if not option.get("enabled"):
            self.action_message = (
                option.get("reason") or "Действие недоступно."
            )
            return None
        self.campaign.ensure_clock()
        if kind == "character":
            result = self.campaign.perform_character_interaction(
                self._player_side(), owner_id, interaction_id
            )
        else:
            result = self.campaign.perform_organ_interaction(
                self._player_side(), owner_id, interaction_id
            )
        result = dict(result)
        self.last_action_result = result
        if not result.get("ok"):
            self.action_message = (
                result.get("reason") or "Действие не выполнено."
            )
            return result
        if result.get("started"):
            slots = result.get("executor_slots") or result.get(
                "slots"
            ) or self.campaign.slot_state(self._player_side())
            who = result.get("executor_name") or slots.get(
                "character_name", ""
            )
            self.action_message = (
                "%s%s: начато · %s · слоты %d/%d"
                % (
                    ("%s " % who) if who else "",
                    result.get("label", "действие"),
                    self.campaign.duration_label(
                        float(result.get("duration", 0.0))
                    ),
                    slots.get("used", 0),
                    slots.get("slots", 0),
                )
            )
            self._sync_storyline()
            return result
        if kind == "character":
            self.action_message = "%s: %s; %s" % (
                result.get("character_name", "персонаж"),
                result.get("label", "действие"),
                delta_phrase(
                    "мораль",
                    result.get("morale_before", 0.0),
                    result.get("morale_after", 0.0),
                    scale=100.0,
                ),
            )
        else:
            self.action_message = "%s: %s; %s" % (
                result.get("organ_name", "орган"),
                result.get("label", "действие"),
                delta_phrase(
                    "целостность",
                    result.get("integrity_before", 0.0),
                    result.get("integrity_after", 0.0),
                ),
            )
        self._sync_storyline()
        slots = self.campaign.slot_state(self._player_side())
        logger.info(
            "Кодекс: %s → %s; слоты %d/%d",
            result.get("character_name") or result.get("organ_name", "?"),
            result.get("interaction_id", "?"),
            slots["used"],
            slots["slots"],
        )
        return result

    def handle_event(self, event):
        if event.type == pygame.MOUSEWHEEL:
            pos = pygame.mouse.get_pos()
            if LIST_RECT.collidepoint(pos):
                self.scroll_by(-event.y)
            elif DETAIL_RECT.collidepoint(pos):
                self.scroll_by(-event.y)
            return
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_DOWN):
                step = -1 if event.key == pygame.K_UP else 1
                self.select(self.selected[self.tab] + step)
                self._ensure_visible()
                return
            if event.key == pygame.K_PAGEUP:
                self.scroll_by(-self._visible_rows())
                return
            if event.key == pygame.K_PAGEDOWN:
                self.scroll_by(self._visible_rows())
                return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if LIST_RECT.collidepoint(pos):
                row = (pos[1] - LIST_RECT.y - 6) // ROW_H
                index = self.scroll[self.tab] + row
                self.select(index)
                return
            for entry in self._action_layout():
                rect = entry[0]
                if rect.collidepoint(pos):
                    _rect, kind, owner_id, option, _preview = entry
                    self.apply_action(kind, owner_id, option["id"])
                    return
        for button in self.buttons:
            if button.handle_event(event):
                return

    def _ensure_visible(self):
        index = self.selected[self.tab]
        start = self.scroll[self.tab]
        visible = self._visible_rows()
        if index < start:
            self.scroll[self.tab] = index
        elif index >= start + visible:
            self.scroll[self.tab] = index - visible + 1

    def _draw_tabs(self, screen):
        for button in self.tab_buttons:
            active = (
                button.text == dict(TABS)[self.tab]
            )
            pygame.draw.rect(
                screen,
                ACCENT if active else (46, 86, 138),
                button.rect,
                border_radius=6,
            )
            screen.blit(
                backdrop_surface(
                    "menus/codex_tab_%s" % button.text,
                    button.rect.size,
                    45,
                ),
                button.rect.topleft,
            )
            pygame.draw.rect(
                screen, (58, 70, 92), button.rect, 2, border_radius=6
            )
            surf = self.app.font_small.render(button.text, True, TEXT)
            screen.blit(surf, surf.get_rect(center=button.rect.center))

    def _draw_list(self, screen):
        pygame.draw.rect(screen, (16, 21, 31), LIST_RECT, border_radius=8)
        pygame.draw.rect(
            screen, (58, 70, 92), LIST_RECT, 2, border_radius=8
        )
        visible = self._visible_rows()
        start = self.scroll[self.tab]
        selected = self.selected[self.tab]
        old_clip = screen.get_clip()
        screen.set_clip(LIST_RECT.inflate(-4, -4))
        for offset in range(visible):
            index = start + offset
            if index >= len(self.rows):
                break
            item = self.rows[index]
            rect = pygame.Rect(
                LIST_RECT.x + 6,
                LIST_RECT.y + 6 + offset * ROW_H,
                LIST_RECT.width - 12,
                ROW_H - 2,
            )
            if self.tab == "automata":
                screen.blit(
                    backdrop_surface(
                        "automata/%s" % item.get("id", ""),
                        rect.size,
                        35,
                    ),
                    rect.topleft,
                )
            if index == selected:
                pygame.draw.rect(screen, (34, 48, 68), rect, border_radius=4)
                pygame.draw.rect(
                    screen, ACCENT, rect, 1, border_radius=4
                )
            label = self._row_label(index, item)
            surf = self.app.font_tiny.render(
                fit_line(
                    self.app.font_tiny, label, rect.width - 16
                ),
                True,
                TEXT if index == selected else MUTED,
            )
            screen.blit(
                surf,
                (rect.x + 8, rect.centery - surf.get_height() // 2),
            )
        screen.set_clip(old_clip)
        total = len(self.rows)
        if total > visible:
            counter = "%d–%d / %d" % (
                start + 1,
                min(total, start + visible),
                total,
            )
            screen.blit(
                self.app.font_tiny.render(counter, True, DIM),
                (LIST_RECT.x + 10, LIST_RECT.bottom + 12),
            )
            screen.blit(
                self.app.font_tiny.render(
                    "Колесо мыши — прокрутка", True, DIM
                ),
                (LIST_RECT.right - 170, LIST_RECT.bottom + 12),
            )

    def _draw_character(self, screen, character):
        x = DETAIL_RECT.x + 18
        y = DETAIL_RECT.y + 16
        width = DETAIL_RECT.width - 36
        portrait = pygame.Rect(
            DETAIL_RECT.right - 84, DETAIL_RECT.y + 12, 66, 66
        )
        live = self._live_character(character) or {}
        draw_portrait(
            screen,
            live.get("portrait")
            or character.get("portrait")
            or "characters/%s" % character.get("id", ""),
            character.get("name", ""),
            portrait,
        )
        screen.blit(
            self.app.font_small.render("ПЕРСОНАЖ", True, MUTED), (x, y)
        )
        y += 24
        screen.blit(
            self.app.font_body.render(
                character.get("name", "?"), True, TEXT
            ),
            (x, y),
        )
        y += 30
        faction = self._faction_names.get(
            character.get("faction_id"), character.get("side", "?")
        )
        flags = []
        if character.get("is_player"):
            flags.append("игрок")
        if character.get("is_faction_leader"):
            flags.append("лидер фракции")
        goal = dict((live or {}).get("goal") or {})
        goal_label = goal.get("label") or goal.get("kind") or ""
        goal_target = goal.get("target_name") or goal.get("target") or ""
        meta = "%s · %s" % (faction, character.get("post", "должность"))
        if flags:
            meta += " · " + ", ".join(flags)
        if goal_label:
            meta += " · цель: %s%s" % (
                goal_label,
                (" — " + goal_target) if goal_target else "",
            )
        screen.blit(
            self.app.font_tiny.render(meta, True, ACCENT), (x, y)
        )
        y += 22
        if live:
            morale = float(live.get("morale", 0.0))
            agency = dict(live.get("agency") or {})
            screen.blit(
                self.app.font_tiny.render(
                    "%s · %s · %s · %s"
                    % (
                        metric_phrase("мораль", morale, high=100.0),
                        self._slots_label(),
                        metric_phrase(
                            "доверие", agency.get("trust", 0.5)
                        ),
                        metric_phrase(
                            "обида", agency.get("grievance", 0.0)
                        ),
                    ),
                    True,
                    GOOD if morale >= 50.0 else WARN,
                ),
                (x, y),
            )
            y += 18
        biography = str(character.get("biography") or "")
        draw_fitted(
            screen,
            [self.app.font_small, self.app.font_tiny],
            biography,
            (x, y, width, 110),
            (205, 212, 224),
        )
        y += 118
        screen.blit(
            self.app.font_small.render("Черты характера", True, MUTED),
            (x, y),
        )
        y += 22
        personality = dict(
            live.get("personality") or character.get("personality") or {}
        )
        top_traits = sorted(
            personality.items(), key=lambda item: float(item[1]), reverse=True
        )[:6]
        trait_text = " · ".join(
            metric_phrase(_trait_label(key), float(value))
            for key, value in top_traits
        )
        for line in wrap_text(self.app.font_tiny, trait_text, width)[:2]:
            screen.blit(
                self.app.font_tiny.render(line, True, TEXT), (x, y)
            )
            y += 16
        y += 8
        screen.blit(
            self.app.font_small.render("Ведущие потребности", True, MUTED),
            (x, y),
        )
        y += 22
        urgency = dict(
            live.get("needs") or character.get("urgency") or {}
        )
        top_needs = sorted(
            urgency.items(), key=lambda item: float(item[1]), reverse=True
        )[:5]
        for key, value in top_needs:
            screen.blit(
                icon_surface(need_icon_name(key, value), (13, 13)),
                (x, y + 1),
            )
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny,
                        need_phrase(key, value),
                        width - 20,
                    ),
                    True,
                    TEXT,
                ),
                (x + 20, y),
            )
            y += 16

    def _draw_automaton(self, screen, item):
        x = DETAIL_RECT.x + 18
        y = DETAIL_RECT.y + 16
        width = DETAIL_RECT.width - 36
        automaton = dict(item.get("automaton") or {})
        kind = KIND_LABELS.get(item.get("kind"), item.get("kind", "?"))
        screen.blit(
            self.app.font_small.render(
                "АВТОМАТ · %s" % kind.upper(), True, MUTED
            ),
            (x, y),
        )
        y += 24
        screen.blit(
            self.app.font_body.render(
                item.get("name") or automaton.get("name", "?"), True, TEXT
            ),
            (x, y),
        )
        y += 30
        owner = (
            self._faction_names.get(item.get("owner_id"))
            or self._organization_names.get(item.get("owner_id"))
            or item.get("owner_id", "")
        )
        if owner:
            screen.blit(
                self.app.font_tiny.render(
                    "Владелец: %s" % owner, True, ACCENT
                ),
                (x, y),
            )
            y += 20
        organ = self._live_organ(item)
        if organ is not None:
            screen.blit(
                self.app.font_tiny.render(
                    "Состояние: %s · %s · %s"
                    % (
                        organ.status(),
                        metric_phrase("целостность", organ.integrity),
                        self._slots_label(),
                    ),
                    True,
                    GOOD if organ.integrity >= 0.65 else WARN,
                ),
                (x, y),
            )
            y += 20
        description = str(
            automaton.get("description")
            or automaton.get("name")
            or "Описание не задано."
        )
        draw_fitted(
            screen,
            [self.app.font_small, self.app.font_tiny],
            description,
            (x, y, width, 62),
            (205, 212, 224),
        )
        y += 68
        states = list(automaton.get("states") or ())
        transitions = list(automaton.get("transitions") or ())
        screen.blit(
            self.app.font_small.render(
                "Состояния (%d)" % len(states), True, MUTED
            ),
            (x, y),
        )
        y += 22
        names = {str(state.get("id")): state.get("name") for state in states}
        state_text = " · ".join(
            "%s%s"
            % (
                state.get("name", state.get("id", "?")),
                " (старт)" if state.get("initial") else "",
            )
            for state in states
        )
        for line in wrap_text(self.app.font_tiny, state_text, width)[:2]:
            screen.blit(
                self.app.font_tiny.render(line, True, TEXT), (x, y)
            )
            y += 16
        y += 8
        screen.blit(
            self.app.font_small.render(
                "Переходы (%d)" % len(transitions), True, MUTED
            ),
            (x, y),
        )
        y += 22
        for transition in transitions[:5]:
            source = names.get(
                str(transition.get("source")),
                transition.get("source", "?"),
            )
            target = names.get(
                str(transition.get("target")),
                transition.get("target", "?"),
            )
            event = str(transition.get("event") or "")
            line = "%s -> %s" % (source, target)
            if event:
                line += ": %s" % event
            for wrapped in wrap_text(
                self.app.font_tiny, line, width
            )[:2]:
                screen.blit(
                    self.app.font_tiny.render(wrapped, True, TEXT),
                    (x, y),
                )
                y += 15
            y += 2
        if len(transitions) > 5:
            screen.blit(
                self.app.font_tiny.render(
                    "…и ещё %d" % (len(transitions) - 5), True, DIM
                ),
                (x, y),
            )

    def _draw_detail(self, screen):
        pygame.draw.rect(screen, (16, 21, 31), DETAIL_RECT, border_radius=8)
        pygame.draw.rect(
            screen, (58, 70, 92), DETAIL_RECT, 2, border_radius=8
        )
        index = self.selected[self.tab]
        if index >= len(self.rows):
            return
        item = self.rows[index]
        old_clip = screen.get_clip()
        screen.set_clip(DETAIL_RECT.inflate(-6, -6))
        if self.tab == "characters":
            self._draw_character(screen, item)
        else:
            self._draw_automaton(screen, item)
        screen.set_clip(old_clip)

    def _draw_preview_line(
        self, screen, rect, preview
    ):
        """Одна строка превью под кнопкой действия."""
        if preview is None:
            text = "эффект: legacy-контент без template"
            color = DIM
        else:
            plan, report_ok, _report_fail = preview
            parts = [
                "форма: %s" % plan.form,
                "объём: %s" % amount_phrase(plan.amount),
            ]
            if report_ok is not None:
                parts.append(
                    efficiency_phrase(report_ok.efficiency or 0.0)
                )
                effect = _projection_text(report_ok.projections)
                if not effect:
                    effect = _effect_to_text(report_ok.effect)
                if effect:
                    parts.append(effect)
            text = " · ".join(parts)
            color = ACCENT
        old_clip = screen.get_clip()
        screen.set_clip(rect.inflate(-6, 0))
        surf = self.app.font_tiny.render(text, True, color)
        screen.blit(
            surf,
            (
                rect.x + 4,
                rect.bottom - surf.get_height() - 2,
            ),
        )
        screen.set_clip(old_clip)

    def _draw_actions(self, screen):
        area = pygame.Rect(
            DETAIL_RECT.x,
            DETAIL_RECT.bottom - ACTION_AREA_H,
            DETAIL_RECT.width,
            ACTION_AREA_H,
        )
        pygame.draw.rect(screen, (16, 21, 31), area)
        pygame.draw.line(
            screen,
            (58, 70, 92),
            (area.x + 14, area.y),
            (area.right - 14, area.y),
            1,
        )
        item = self._selected_item()
        if self.campaign is None:
            heading = "ДЕЙСТВИЯ · кампания не запущена"
        else:
            heading = "ДЕЙСТВИЯ · %s" % self._slots_label()
        screen.blit(
            self.app.font_tiny.render(heading, True, MUTED),
            (area.x + 18, area.y + 5),
        )
        layout = self._action_layout()
        if not layout:
            if self.campaign is None:
                note = "Доступен только просмотр пресета."
            elif item is not None and not self._player_owned(item):
                note = "Это чужая фракция: действия недоступны."
            else:
                note = "Нет доступных действий для выбранной записи."
            screen.blit(
                self.app.font_tiny.render(note, True, DIM),
                (area.x + 18, area.y + 30),
            )
        for entry in layout:
            rect, kind, owner_id, option, preview = entry
            enabled = bool(option.get("enabled"))
            pygame.draw.rect(
                screen,
                (46, 86, 138) if enabled else (26, 32, 44),
                rect,
                border_radius=5,
            )
            screen.blit(
                backdrop_surface(
                    "%s/%s" % (kind, option.get("id", "")),
                    rect.size,
                    35,
                ),
                rect.topleft,
            )
            pygame.draw.rect(
                screen,
                ACCENT if enabled else PANEL_BORDER,
                rect,
                1,
                border_radius=5,
            )
            label = str(option.get("label") or option.get("id"))
            if not enabled:
                label += " · %s" % (
                    option.get("reason") or "недоступно"
                )
            surf = self.app.font_tiny.render(
                fit_line(
                    self.app.font_tiny,
                    label,
                    rect.width - 14,
                ),
                True,
                TEXT if enabled else DIM,
            )
            screen.blit(
                surf,
                (rect.x + 7, rect.y + 4),
            )
            self._draw_preview_line(screen, rect, preview)
        if self.action_message:
            old_clip = screen.get_clip()
            screen.set_clip(area.inflate(-28, 0))
            surf = self.app.font_tiny.render(
                self.action_message, True, WARN
            )
            screen.blit(surf, (area.x + 18, area.bottom - 18))
            screen.set_clip(old_clip)

    def draw(self, screen):
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 170))
        screen.blit(dim, (0, 0))
        self.panel.draw(screen)
        title = self.app.font_title.render(
            "Кодекс кампании", True, (224, 228, 236)
        )
        screen.blit(title, (56, 54))
        preset_title = (
            getattr(self.preset, "title", "") if self.preset else ""
        )
        if not preset_title:
            preset_title = "Пресет не загружен"
        screen.blit(
            self.app.font_small.render(preset_title, True, MUTED),
            (56, 90),
        )
        self._draw_tabs(screen)
        self._draw_list(screen)
        self._draw_detail(screen)
        self._draw_actions(screen)
        counts = "персонажей: %d · автоматов: %d" % (
            len(self.characters),
            len(self.automata),
        )
        if self.campaign is not None:
            counts += " · время %s · %s" % (
                self.campaign.time_label(),
                self.campaign.speed_label(),
            )
        screen.blit(
            self.app.font_tiny.render(counts, True, DIM),
            (56, 660),
        )
        self.back_button.draw(screen)


__all__ = ["CampaignCodexScreen", "KIND_LABELS", "TABS"]
