"""Экран automata-кампании: состояние, действия и отрисовка.

Отрисовка вынесена в ``automata_screen_draw``, общие константы и
текстовые помощники — в ``automata_screen_support``.
"""

from __future__ import annotations

import time

import pygame

from ..ui.screen_manager import BaseScreen
from ..ui.text_layout import fit_line, wrap_text
from ozvering_i18n import tr
from view.support.log_journal import get_logger
from view.support.metrics import (
    amount_phrase,
    efficiency_phrase,
)
from .automata_screen_draw import AutomataDrawMixin
from .automata_screen_support import *  # noqa: F401,F403


class AutomataScreen(AutomataDrawMixin, BaseScreen):

    escape_action = "none"

    def __init__(self, app, campaign):
        super().__init__(app)
        self.campaign = campaign
        self.campaign.ensure_clock()
        self.selected_action_id = None
        self.selected_route_id = "standard"
        self.action_scroll = 0
        self.log_scroll = 0
        self.selected_map_node = campaign.player_side
        self._map_hitboxes = {}
        self.map_zoom = 1.0
        self.map_pan = [0.0, 0.0]
        self._map_dragging = False
        self._map_drag_origin = None
        self._map_drag_pan = (0.0, 0.0)
        self.message = ""
        self.last_result = None
        self._options_cache = None
        self._options_cache_at = 0.0
        self._chronicle_cache = None
        self._chronicle_key = None
        self._dead_end_checked_at = 0.0
        self._sync_storyline()
        self._note_dead_end(force=True)
        slots = campaign.slot_state(campaign.player_side)
        logger.info(
            "Экран автоматов: фракций=%d, цикл=%d, "
            "личные слоты=%d/%d, игрок=%s",
            len(campaign.factions),
            campaign.turn,
            slots["used"],
            slots["slots"],
            campaign.player_side,
        )

    def _sync_storyline(self):
        interp = getattr(self.app, "storyline_interpreter", None)
        if interp is None:
            return
        snapshot = self.campaign.snapshot()
        interp.state["automata"] = snapshot
        interp.set_variable("automata_turn", snapshot["turn"])
        interp.set_variable(
            "automata_max_turns",
            snapshot.get("cycle_limit", snapshot.get("max_turns")),
        )
        slots = self.campaign.slot_state(self.campaign.player_side)
        interp.set_variable("automata_slots", slots["slots"])
        interp.set_variable("automata_slots_used", slots["used"])
        interp.set_variable("automata_slots_free", slots["free"])
        interp.set_variable("automata_outcome", snapshot["outcome"])
        interp.set_variable("automata_elapsed", snapshot["elapsed"])
        interp.set_variable("automata_speed", snapshot["speed"])
        for side, faction in snapshot["factions"].items():
            for key, value in (faction.get("assets") or {}).items():
                interp.set_variable(
                    "automata_%s_%s" % (side, key), value
                )

    def update(self, dt):
        """Реальное время: кампания идёт, пока открыт её экран."""
        self._note_dead_end()
        if self.campaign.finished:
            return
        before = self.campaign.turn
        used_before = self.campaign.slot_state(
            self.campaign.player_side
        )["used"]
        self.campaign.advance_realtime(dt, snapshot=False)
        used_after = self.campaign.slot_state(
            self.campaign.player_side
        )["used"]
        if (
            self.campaign.turn != before
            or used_after != used_before
            or self.campaign.finished
        ):
            self._invalidate_options()
            self._sync_storyline()
        if self.campaign.finished:
            self._check_storyline_outcome()

    def _goal_text(self):
        """Цель и пороги из ``scenario.outcome`` в одну строку."""

        rules = getattr(self.campaign, "outcome_rules", None) or {}
        parts = []
        rival = self.campaign.rival
        basis = str(rules.get("score_basis") or "assets")
        basis_label = (
            tr("прогрессу", "progress")
            if basis == "progress"
            else tr("взвешенной оценке", "weighted score")
        )
        if rival is not None and rules.get("score_margin") is not None:
            parts.append(
                "цель: превзойти %s по %s" % (rival.name, basis_label)
            )
        after = rules.get("score_after")
        if after:
            parts.append("проверка после %d циклов" % int(after))
        streak = rules.get("score_streak")
        if streak:
            parts.append("держать %d циклов" % int(streak))
        defeat = (rules.get("defeat") or {}).get(
            self.campaign.player_side
        ) or {}
        labels = _asset_labels(self._player())
        limits = [
            "%s <= %.2f" % (labels.get(str(key), key), float(value))
            for key, value in defeat.items()
        ]
        if limits:
            parts.append("провал: %s" % ", ".join(limits))
        return " · ".join(parts)

    def _course_label(self):
        """Курс правящей подфракции — вычисляется из её доли и активов."""

        from campaign.chronicle import subfaction_goal

        player = self._player()
        if player is None:
            return ""
        return subfaction_goal(player)

    def _risk_text(self):
        """Предупреждение, если актив подошёл к порогу поражения."""

        from campaign.chronicle import risk_warning

        return risk_warning(self.campaign)

    def _progress_text(self):
        """Строка прогресса: на главном экране не рисуется.

        Оставлена как API — используется докладами и снимками, но с
        главного экрана плашка «прогресс» убрана.
        """

        rules = getattr(self.campaign, "outcome_rules", None) or {}
        if rules.get("score_margin") is None:
            return ""
        player = self.campaign.player
        rival = self.campaign.rival
        if player is None or rival is None:
            return ""
        return "прогресс: вы %.2f · %s %.2f" % (
            player.progress(),
            rival.name,
            rival.progress(),
        )

    def _draw_progress_bar(self, screen):
        """Полоса баланса прогресса: без текста, только состояние."""

        rules = getattr(self.campaign, "outcome_rules", None) or {}
        if rules.get("score_margin") is None:
            return
        from campaign.chronicle import score_share

        share = score_share(self.campaign)
        width = 826
        height = 2
        x, y = 430, 102
        pygame.draw.rect(
            screen, PANEL_BORDER, (x, y, width, height), border_radius=2
        )
        filled = int(round(width * share))
        if filled > 0:
            pygame.draw.rect(
                screen, ACCENT, (x, y, filled, height), border_radius=2
            )
        pygame.draw.line(
            screen,
            MUTED,
            (x + width // 2, y - 2),
            (x + width // 2, y + height + 1),
        )

    def _player(self):
        return self.campaign.faction(self.campaign.player_side)

    def _note_dead_end(self, force=False):
        """Проверить тупик не чаще двух раз в секунду и записать метрику."""
        now = time.monotonic()
        if (
            not force
            and now - getattr(self, "_dead_end_checked_at", 0.0) < 0.5
        ):
            return
        self._dead_end_checked_at = now
        try:
            from view.support.playability import automata_dead_end
            from view.support.product_metrics import dead_end

            dead_end("automata", automata_dead_end(self.campaign))
        except Exception:
            pass

    def _invalidate_options(self):
        self._options_cache = None
        self._options_cache_at = 0.0

    def _options(self, force=False):
        """Список работ с коротким кешем.

        Производные активы фракции считаются по BDI всех персонажей,
        поэтому запрашивать их несколько раз за кадр слишком дорого.
        Кеш на треть секунды сохраняет отзывчивость кнопок и убирает
        сотни лишних пересчётов в секунду.
        """
        now = time.monotonic()
        if (
            not force
            and self._options_cache is not None
            and now - self._options_cache_at < OPTIONS_TTL
        ):
            return self._options_cache
        options = self.campaign.action_options(
            self.campaign.player_side
        )
        self._options_cache = options
        self._options_cache_at = now
        return options

    def _visible_actions(self):
        return max(
            1,
            (MID_RECT.height - 58 - DESCRIPTION_H - 14)
            // ACTION_ROW_H,
        )

    def _action_rows(self):
        options = self._options()
        visible = self._visible_actions()
        start = max(0, min(self.action_scroll, len(options) - visible))
        rows = []
        for index, option in enumerate(options[start : start + visible]):
            rect = pygame.Rect(
                MID_RECT.x + 10,
                MID_RECT.y + 58 + index * ACTION_ROW_H,
                MID_RECT.width - 20,
                ACTION_ROW_H - 4,
            )
            rows.append((rect, option))
        return rows

    def _selected_option(self):
        if self.selected_action_id is None:
            return None
        return next(
            (
                item
                for item in self._options()
                if item["id"] == self.selected_action_id
            ),
            None,
        )

    def _cycle_route(self):
        """Переключить маршрут выбранной работы: полный или обход."""
        option = self._selected_option()
        if option is None:
            return
        routes = [
            item
            for item in (option.get("routes") or ())
            if item.get("id")
        ]
        if not routes:
            self.message = "У этой работы нет выбора маршрута."
            return
        ids = [str(item["id"]) for item in routes]
        try:
            index = ids.index(self.selected_route_id)
        except ValueError:
            index = 0
        self.selected_route_id = ids[(index + 1) % len(ids)]
        self.message = "Маршрут: %s" % next(
            (
                item.get("label") or item["id"]
                for item in routes
                if str(item["id"]) == self.selected_route_id
            ),
            self.selected_route_id,
        )

    def _description_rect(self):
        return pygame.Rect(
            MID_RECT.x + 10,
            MID_RECT.bottom - DESCRIPTION_H - 8,
            MID_RECT.width - 20,
            DESCRIPTION_H,
        )

    def _map_node_at(self, pos):
        for node_id, rect in self._map_hitboxes.items():
            if rect.collidepoint(pos):
                return node_id
        return None

    def _clamp_map_pan(self):
        """Не дать графу уехать за пределы карты при сдвиге и масштабе."""
        local = self._map_layout_local()
        if not local:
            self.map_pan[:] = [0.0, 0.0]
            return
        view = self._map_view_rect()
        center = view.center
        zoom = float(self.map_zoom)
        xs = [point[0] for point in local.values()]
        ys = [point[1] for point in local.values()]
        margin = 24

        def axis(values, start, size, pan, center_value):
            low_value = min(values)
            high_value = max(values)
            span = (high_value - low_value) * zoom
            if span + 2 * margin >= size:
                # Граф больше окна: не показывать пустоту за его краем.
                low = start + size - margin - center_value - high_value * zoom
                high = start + margin - center_value - low_value * zoom
            else:
                # Граф меньше окна: держать его целиком внутри.
                low = start + margin - center_value - low_value * zoom
                high = start + size - margin - center_value - high_value * zoom
            return max(low, min(high, pan))

        self.map_pan[0] = axis(
            xs, view.left, view.width, self.map_pan[0], center[0]
        )
        self.map_pan[1] = axis(
            ys, view.top, view.height, self.map_pan[1], center[1]
        )

    def _zoom_map(self, direction, anchor=None):
        """Изменить масштаб карты, сохраняя точку под курсором."""
        view = self._map_view_rect()
        anchor = anchor or view.center
        old = float(self.map_zoom)
        new = max(
            MAP_MIN_ZOOM,
            min(MAP_MAX_ZOOM, old * (MAP_ZOOM_STEP ** direction)),
        )
        if abs(new - old) < 1e-6:
            return
        center = view.center
        local_x = (anchor[0] - center[0] - self.map_pan[0]) / old
        local_y = (anchor[1] - center[1] - self.map_pan[1]) / old
        self.map_zoom = new
        self.map_pan[0] = anchor[0] - center[0] - local_x * new
        self.map_pan[1] = anchor[1] - center[1] - local_y * new
        self._clamp_map_pan()

    def _reset_map_view(self):
        self.map_zoom = 1.0
        self.map_pan = [0.0, 0.0]
        self._map_dragging = False

    def _execute_selected(self):
        if self.selected_action_id is None:
            self.message = "Сначала выберите работу."
            return
        if self.campaign.finished:
            return
        action_id = self.selected_action_id
        option = next(
            (item for item in self._options() if item["id"] == action_id),
            None,
        )
        if option is None or not option.get("enabled"):
            self.message = (
                option.get("reason") if option else "Работа недоступна."
            )
            logger.info("Работа отклонена: %s (%s)", action_id, self.message)
            return
        routes = option.get("routes") or []
        route = self.selected_route_id if routes else None
        result = self.campaign.start_action(
            self.campaign.player_side,
            action_id,
            prefer_player=True,
            route=route,
        )
        self._invalidate_options()
        self._sync_storyline()
        if not result.get("ok"):
            self.message = result.get("reason") or "Работа не начата."
            logger.info("Работа отклонена: %s (%s)", action_id, self.message)
            return
        try:
            from view.support.product_metrics import first_decision

            first_decision("automata")
        except Exception:
            pass
        process = result.get("process") or {}
        self.selected_action_id = None
        self.last_result = result
        route_label = str(process.get("route_label") or "")
        self.message = (
            "Работа начата: %s · %s%s."
            % (
                process.get("label") or action_id,
                self.campaign.duration_label(
                    float(process.get("duration", 0.0))
                ),
                (" · %s" % route_label) if route_label else "",
            )
        )
        logger.info(
            "Работа автомата начата: %s → %s; слоты=%d/%d; "
            "длительность=%.1f с; цикл=%d",
            process.get("label") or action_id,
            process.get("target_name", "?"),
            result.get("slots", {}).get("used", 0),
            result.get("slots", {}).get("slots", 0),
            float(process.get("duration", 0.0)),
            self.campaign.turn,
        )
        if self.campaign.finished:
            self._check_storyline_outcome()

    def _increase_speed(self):
        if self.campaign.finished:
            return
        before = self.campaign.speed
        self.campaign.speed_up()
        if self.campaign.speed != before:
            self.message = (
                "Скорость времени: %s."
                % self.campaign.speed_label()
            )
        else:
            self.message = (
                "Достигнута максимальная скорость: %s."
                % self.campaign.speed_label()
            )
        logger.info(
            "Скорость кампании: %s (время %s)",
            self.campaign.speed_label(),
            self.campaign.time_label(),
        )

    def _decrease_speed(self):
        """Отменить одно ускорение, но не опускаться ниже ``1×``."""
        if self.campaign.finished:
            return
        before = self.campaign.speed
        self.campaign.slow_down()
        if self.campaign.speed != before:
            self.message = (
                "Ускорение отменено: скорость %s."
                % self.campaign.speed_label()
            )
        else:
            self.message = (
                "Минимальная скорость: %s." % self.campaign.speed_label()
            )
        logger.info(
            "Скорость кампании: %s (время %s)",
            self.campaign.speed_label(),
            self.campaign.time_label(),
        )

    def _check_storyline_outcome(self):
        interp = getattr(self.app, "storyline_interpreter", None)
        if interp is None or self.campaign.outcome is None:
            return
        if interp.check_lose_conditions():
            self.app.finish_storyline_outcome("lose")
        elif interp.check_win_conditions():
            self.app.finish_storyline_outcome("win")

    def _accept_outcome(self):
        if not self.campaign.finished:
            return
        outcome = self.campaign.outcome
        if outcome not in ("win", "lose"):
            outcome = "lose"
        self.app.finish_storyline_outcome(outcome)
        logger.info("Принят исход кампании автоматов: %s", outcome)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION and self._map_dragging:
            buttons = getattr(event, "buttons", (1, 0, 0))
            if buttons and not buttons[0]:
                self._map_dragging = False
            else:
                origin = self._map_drag_origin or event.pos
                self.map_pan[0] = (
                    self._map_drag_pan[0] + event.pos[0] - origin[0]
                )
                self.map_pan[1] = (
                    self._map_drag_pan[1] + event.pos[1] - origin[1]
                )
                self._clamp_map_pan()
            return
        if (
            event.type == pygame.MOUSEBUTTONUP
            and event.button == 1
            and self._map_dragging
        ):
            self._map_dragging = False
            return
        if event.type == pygame.MOUSEWHEEL:
            pos = pygame.mouse.get_pos()
            if MAP_RECT.collidepoint(pos):
                self._zoom_map(event.y, pos)
            elif MID_RECT.collidepoint(pos):
                total = len(self._options())
                self.action_scroll = max(
                    0,
                    min(
                        max(0, total - self._visible_actions()),
                        self.action_scroll - event.y,
                    ),
                )
            elif RIGHT_RECT.collidepoint(pos):
                # Колесо вверх (+y) уводит ленту в прошлое: смещение
                # считает, сколько свежих записей пропустить.
                total = len(self._story_feed())
                limit = max(0, total - 1)
                self.log_scroll = max(
                    0,
                    min(limit, self.log_scroll + int(event.y)),
                )
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            self._cycle_route()
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_n:
            self._open_needs()
            return
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        pos = event.pos
        if self._chat_rect().collidepoint(pos):
            self._open_chat()
            return
        if self._processes_rect().collidepoint(pos):
            self._open_processes()
            return
        if self._reports_rect().collidepoint(pos):
            self._open_reports()
            return
        if self._emulation_rect().collidepoint(pos):
            self._open_emulation()
            return
        if self._execute_rect().collidepoint(pos):
            self._execute_selected()
            return
        if self._speed_up_rect().collidepoint(pos):
            self._increase_speed()
            return
        if self._slow_down_rect().collidepoint(pos):
            self._decrease_speed()
            return
        if self._network_rect().collidepoint(pos):
            self._open_network()
            return
        if self._codex_rect().collidepoint(pos):
            self._open_codex()
            return
        if self._needs_rect().collidepoint(pos):
            self._open_needs()
            return
        if self._need_alerts_rect().collidepoint(pos):
            self._open_needs()
            return
        if self.campaign.finished and self._finish_rect().collidepoint(pos):
            self._accept_outcome()
            return
        if self._map_view_rect().collidepoint(pos):
            self._map_dragging = True
            self._map_drag_origin = pos
            self._map_drag_pan = (self.map_pan[0], self.map_pan[1])
            node_id = self._map_node_at(pos)
            if node_id is not None:
                self.selected_map_node = node_id
                self.message = ""
            return
        for rect, option in self._action_rows():
            if rect.collidepoint(pos):
                if option.get("enabled"):
                    self.selected_action_id = option["id"]
                    self.selected_route_id = "standard"
                    self.message = ""
                    logger.debug("Выбрана работа: %s", option["id"])
                else:
                    self.message = str(
                        option.get("reason") or "Работа недоступна."
                    )
                return

    def _execute_rect(self):
        return pygame.Rect(
            MID_RECT.x + 10,
            BOTTOM_RECT.y + 7,
            200,
            40,
        )

    def _speed_up_rect(self):
        return pygame.Rect(
            MID_RECT.x + 220,
            BOTTOM_RECT.y + 7,
            130,
            40,
        )

    def _slow_down_rect(self):
        return pygame.Rect(
            MID_RECT.x + 360,
            BOTTOM_RECT.y + 7,
            130,
            40,
        )

    def _network_rect(self):
        return pygame.Rect(
            BOTTOM_RECT.x + 864,
            BOTTOM_RECT.y + 7,
            80,
            40,
        )

    def _codex_rect(self):
        return pygame.Rect(
            BOTTOM_RECT.x + 954,
            BOTTOM_RECT.y + 7,
            80,
            40,
        )

    def _needs_rect(self):
        """Вкладка личных потребностей героя в панели сведений."""
        return pygame.Rect(
            METRICS_RECT.right - 126,
            METRICS_RECT.y + 6,
            112,
            24,
        )

    def _need_alerts_rect(self):
        """Строка тревожных нужд внизу панели сведений."""
        if not self._need_alert_items():
            return pygame.Rect(0, 0, 0, 0)
        return pygame.Rect(
            METRICS_RECT.x + 6,
            METRICS_RECT.bottom - 29,
            METRICS_RECT.width - 12,
            26,
        )

    def _open_needs(self):
        from .campaign_needs import NeedsOverlay

        logger.info("Открытие вкладки потребностей героя")
        self.app.manager.push(NeedsOverlay(self.app, self.campaign))

    def _chat_rect(self):
        """Кнопка «СВЯЗЬ»: свободная область сверху справа."""
        return CHAT_RECT

    def _processes_rect(self):
        """Кнопка отдельного списка текущих процессов."""
        return pygame.Rect(820, 14, 150, 40)

    def _reports_rect(self):
        """Кнопка очереди докладов источников."""
        return pygame.Rect(660, 14, 150, 40)

    def _emulation_rect(self):
        """Кнопка запуска эмуляции времени."""
        return pygame.Rect(980, 14, 146, 40)

    def _open_reports(self):
        from .campaign_reports import ReportsOverlay

        logger.info("Открытие очереди докладов кампании")
        self.app.manager.push(ReportsOverlay(self.app, self.campaign))

    def _open_processes(self):
        from .campaign_overlays import ProcessesOverlay

        logger.info("Открытие списка процессов кампании")
        self.app.manager.push(ProcessesOverlay(self.app, self.campaign))

    def _open_emulation(self):
        from .campaign_overlays import TimeEmulationOverlay

        logger.info("Открытие эмуляции времени")
        self.app.manager.push(TimeEmulationOverlay(self.app, self.campaign))

    def _open_network(self):
        from .automata_network import AutomataNetworkScreen

        self.app.manager.push(
            AutomataNetworkScreen(self.app, self.campaign)
        )

    def _open_codex(self):
        from .campaign_codex import CampaignCodexScreen

        self.app.manager.push(CampaignCodexScreen(self.app))

    def _open_chat(self):
        """Открыть чат: выбор собеседника и стиля — внутри экрана чата."""

        from .dialogue_chat import DialogueChatScreen

        logger.info("Открытие чата из экрана автоматов")
        self.app.manager.push(DialogueChatScreen(self.app))

    def _finish_rect(self):
        return pygame.Rect(
            BOTTOM_RECT.right - 188,
            BOTTOM_RECT.y + 7,
            180,
            40,
        )

    def _draw_button(self, surface, rect, label, enabled=True, accent=False):
        if not enabled:
            color = (46, 50, 62)
        elif accent:
            color = (142, 96, 54)
        else:
            color = (46, 86, 138)
        pygame.draw.rect(surface, color, rect, border_radius=7)
        pygame.draw.rect(surface, PANEL_BORDER, rect, 2, border_radius=7)
        text = self.app.font_small.render(
            fit_line(self.app.font_small, label, rect.width - 16),
            True,
            TEXT if enabled else DIM,
        )
        surface.blit(text, text.get_rect(center=rect.center))

    def _draw_preview(self, screen, rect, action, preview, y):
        """Отрисовать превью эффекта в блоке «Выбранная работа».

        Если ``preview`` есть — показывает ожидаемый отчёт обработчика
        на текущем снимке: форму, объём и эффект. Иначе — честную
        пометку, что контент без ``template`` и превью legacy.
        """
        if preview is None:
            line = (
                "эффект: legacy-контент без template "
                "(превью приблизительно)"
            )
            for text in wrap_text(
                self.app.font_tiny, line, rect.width - 20
            )[:1]:
                screen.blit(
                    self.app.font_tiny.render(text, True, DIM),
                    (rect.x + 10, y),
                )
            return y + 14
        plan, report_ok, report_fail = preview
        header = "форма: %s · объём: %s" % (
            plan.form,
            amount_phrase(plan.amount),
        )
        if report_ok is not None:
            header += " · %s" % efficiency_phrase(
                report_ok.efficiency or 0.0
            )
        screen.blit(
            self.app.font_tiny.render(header, True, ACCENT),
            (rect.x + 10, y),
        )
        y += 16
        ok_text = _projection_text(
            report_ok.projections if report_ok is not None else {}
        )
        if not ok_text and report_ok is not None:
            ok_text = _effect_to_text(report_ok.effect)
        if ok_text:
            for text in wrap_text(
                self.app.font_tiny,
                "при успехе: %s" % ok_text,
                rect.width - 20,
            )[:2]:
                screen.blit(
                    self.app.font_tiny.render(text, True, GOOD),
                    (rect.x + 10, y),
                )
                y += 14
        fail_text = _projection_text(
            report_fail.projections if report_fail is not None else {}
        )
        if not fail_text and report_fail is not None:
            fail_text = _effect_to_text(report_fail.effect)
        if fail_text:
            for text in wrap_text(
                self.app.font_tiny,
                "при провале: %s" % fail_text,
                rect.width - 20,
            )[:2]:
                screen.blit(
                    self.app.font_tiny.render(text, True, BAD),
                    (rect.x + 10, y),
                )
                y += 14
        if not ok_text and not fail_text:
            screen.blit(
                self.app.font_tiny.render(
                    "эффект: обработчик не дал проекций", True, DIM
                ),
                (rect.x + 10, y),
            )
            y += 14
        return y
