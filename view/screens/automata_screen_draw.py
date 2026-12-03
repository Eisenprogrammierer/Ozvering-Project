"""Отрисовка automata-кампании: хроника, лента и главный кадр.

Вынесено из ``automata_screen.py`` после W4. Миксин ставится до
``BaseScreen`` в MRO, чтобы его ``draw`` перекрывал базовую заглушку.
"""

from __future__ import annotations

import math
import time

import pygame

from ..ui.placeholders import icon_surface
from ..ui.text_layout import fit_line, wrap_text
from view.support.log_journal import get_logger
from view.support.metrics import (
    chance_phrase,
    cost_phrase,
    delta_phrase,
    metric_phrase,
    need_alerts,
    progress_phrase,
)
from .automata_screen_support import *  # noqa: F401,F403


logger = get_logger("view.automata.draw")


class AutomataDrawMixin:

    def _chronicle_entries(self):
        """Эпизоды хроники, собранные из журнала симуляции."""

        records = getattr(self.campaign, "narrative", []) or []
        if not records:
            return []
        last = records[-1]
        key = (len(records), last.get("turn"), last.get("elapsed"))
        if self._chronicle_cache is not None and self._chronicle_key == key:
            return self._chronicle_cache
        from campaign.chronicle import chronicle, labels_for

        player = self._player()
        labels = labels_for(
            (getattr(player, "record", {}) or {}) if player else {}
        )
        entries = chronicle(records, limit=6, labels=labels)
        for entry in entries:
            entry["effects"] = {}
            entry["visible"] = True
            entry["requires_choice"] = False
        self._chronicle_cache = entries
        self._chronicle_key = key
        return entries

    def _story_feed(self, limit=None):
        """Хроника и вести для главного экрана, без требующих выбора.

        Хроника собирается из ``campaign.narrative``: это факты
        симуляции, а не заранее написанные сцены. Фоновые доклады и
        новости добавляются к ней, дубликаты схлопываются.
        """
        feed = list(self._chronicle_entries())
        for entry in self.campaign.story_events:
            if entry.get("visible") is False:
                continue
            if entry.get("requires_choice"):
                continue
            if str(entry.get("category") or "") == "report":
                continue
            release_at = entry.get("release_at")
            if release_at is not None:
                try:
                    if float(self.campaign.elapsed) + 1e-9 < float(release_at):
                        continue
                except (TypeError, ValueError):
                    pass
            feed.append(entry)
        feed.sort(
            key=lambda item: (
                int(item.get("turn") or 0),
                str(item.get("id") or ""),
            )
        )
        unique = []
        seen = set()
        for entry in feed:
            key = (
                str(entry.get("category") or ""),
                str(entry.get("title") or ""),
                str(entry.get("text") or ""),
            )
            if key in seen:
                continue
            seen.add(key)
            unique.append(entry)
        if limit is None or int(limit) <= 0:
            return unique
        return unique[-int(limit):]

    def _map_view_rect(self):
        """Внутренняя область карты: заголовок и подпись не перекрываются."""
        return pygame.Rect(
            MAP_RECT.x + 10,
            MAP_RECT.y + 30,
            MAP_RECT.width - 20,
            MAP_RECT.height - 62,
        )

    def _map_layout_local(self):
        """Разложить известный граф по кольцам вокруг игрока.

        Возвращает смещения от центра карты. Это проекция для экрана,
        а не данные: в кампании нет ``x/y``. Кольцо — кратчайшее число
        рёбер от игрока, угол — порядок узла.
        """
        intel = getattr(self.campaign, "intel", None)
        if intel is None:
            return {}
        known = list(intel.known_ids())
        if not known:
            return {}
        adjacency = {node: [] for node in known}
        for edge in intel.edges():
            if edge.source in adjacency:
                adjacency[edge.source].append(edge.target)
            if edge.target in adjacency:
                adjacency[edge.target].append(edge.source)
        start = str(self.campaign.player_side)
        if start not in adjacency:
            start = known[0]
        rings = {start: 0}
        queue = [start]
        while queue:
            node = queue.pop(0)
            for neighbor in sorted(adjacency.get(node, ())):
                if neighbor in rings:
                    continue
                rings[neighbor] = rings[node] + 1
                queue.append(neighbor)
        outer = max(rings.values(), default=0) + 1
        for node in known:
            rings.setdefault(node, outer)
        buckets = {}
        for node, ring in rings.items():
            buckets.setdefault(ring, []).append(node)
        positions = {}
        for ring, nodes in sorted(buckets.items()):
            nodes = sorted(nodes)
            if ring == 0 and len(nodes) == 1:
                positions[nodes[0]] = (0.0, 0.0)
                continue
            radius_x = 46.0 + 56.0 * ring
            radius_y = 24.0 + 34.0 * ring
            for index, node in enumerate(nodes):
                angle = (
                    -math.pi / 2.0
                    + 2.0 * math.pi * index / max(1, len(nodes))
                    + 0.35 * ring
                )
                positions[node] = (
                    math.cos(angle) * radius_x,
                    math.sin(angle) * radius_y,
                )
        return positions

    def _map_layout(self):
        """Спроецировать локальную раскладку с учётом масштаба и сдвига."""
        local = self._map_layout_local()
        if not local:
            return {}
        center = self._map_view_rect().center
        zoom = float(getattr(self, "map_zoom", 1.0) or 1.0)
        pan = getattr(self, "map_pan", (0.0, 0.0))
        return {
            node: (
                int(round(center[0] + dx * zoom + pan[0])),
                int(round(center[1] + dy * zoom + pan[1])),
            )
            for node, (dx, dy) in local.items()
        }

    def _map_node_radius(self, selected=False):
        zoom = float(getattr(self, "map_zoom", 1.0) or 1.0)
        scale = max(0.75, min(1.45, zoom ** 0.5))
        base = 18 if selected else 15
        return max(10, int(round(base * scale)))

    def _draw_map(self, screen):
        _panel(screen, MAP_RECT)
        screen.blit(
            self.app.font_small.render("КАРТА МИРА", True, MUTED),
            (MAP_RECT.x + 12, MAP_RECT.y + 10),
        )
        zoom = float(getattr(self, "map_zoom", 1.0) or 1.0)
        hint = "колесо · перетаскивание · %d%%" % int(
            round(zoom * 100.0)
        )
        hint_surface = self.app.font_tiny.render(hint, True, DIM)
        screen.blit(
            hint_surface,
            (
                MAP_RECT.right - hint_surface.get_width() - 12,
                MAP_RECT.y + 12,
            ),
        )
        intel = getattr(self.campaign, "intel", None)
        if intel is None:
            screen.blit(
                self.app.font_tiny.render(
                    "Сведений о мире пока нет.", True, DIM
                ),
                (MAP_RECT.x + 12, MAP_RECT.y + 40),
            )
            return
        positions = self._map_layout()
        view = self._map_view_rect()
        old_clip = screen.get_clip()
        screen.set_clip(view)
        self._map_hitboxes = {}
        for edge in intel.edges():
            start = positions.get(edge.source)
            end = positions.get(edge.target)
            if start is None or end is None:
                continue
            pygame.draw.line(screen, PANEL_BORDER, start, end, 2)
            midpoint = (
                (start[0] + end[0]) // 2,
                (start[1] + end[1]) // 2,
            )
            label = self.app.font_tiny.render(
                "%.1f" % float(edge.length), True, DIM
            )
            screen.blit(
                label,
                (
                    midpoint[0] - label.get_width() // 2,
                    midpoint[1] - label.get_height() // 2,
                ),
            )
        selected = str(self.selected_map_node or self.campaign.player_side)
        for node_id, point in positions.items():
            is_player = node_id == self.campaign.player_side
            is_selected = node_id == selected
            radius = self._map_node_radius(is_selected)
            color = ACCENT if is_player else TEXT
            pygame.draw.circle(screen, (24, 30, 43), point, radius)
            pygame.draw.circle(
                screen, color, point, radius, 3 if is_selected else 2
            )
            label = intel.label(node_id)
            text = self.app.font_tiny.render(
                fit_line(self.app.font_tiny, label, 96), True, TEXT
            )
            screen.blit(
                text,
                (
                    point[0] - text.get_width() // 2,
                    point[1] + radius + 2,
                ),
            )
            self._map_hitboxes[node_id] = pygame.Rect(
                point[0] - radius,
                point[1] - radius,
                radius * 2,
                radius * 2,
            )
        screen.set_clip(old_clip)
        if len(positions) <= 1:
            screen.blit(
                self.app.font_tiny.render(
                    "Другие фракции появятся после вестей.", True, DIM
                ),
                (MAP_RECT.x + 12, MAP_RECT.bottom - 54),
            )
        line = intel.label(selected)
        distance = intel.distance(self.campaign.player_side, selected)
        if selected == self.campaign.player_side:
            line += " · ваша фракция"
        elif distance is not None:
            line += " · путь %.1f" % float(distance)
        screen.blit(
            self.app.font_tiny.render(
                fit_line(self.app.font_tiny, line, MAP_RECT.width - 24),
                True,
                ACCENT if selected == self.campaign.player_side else MUTED,
            ),
            (MAP_RECT.x + 12, MAP_RECT.bottom - 24),
        )

    def _draw_metrics(self, screen):
        _panel(screen, METRICS_RECT)
        self._draw_button(
            screen, self._needs_rect(), "ПОТРЕБНОСТИ", enabled=True
        )
        intel = getattr(self.campaign, "intel", None)
        if intel is None:
            screen.blit(
                self.app.font_small.render("СВЕДЕНИЯ", True, MUTED),
                (METRICS_RECT.x + 12, METRICS_RECT.y + 10),
            )
            screen.blit(
                self.app.font_tiny.render(
                    "Прочитайте доклад, чтобы обновить метрику.", True, DIM
                ),
                (METRICS_RECT.x + 12, METRICS_RECT.y + 40),
            )
            self._draw_need_alerts(screen)
            return
        side = str(self.selected_map_node or self.campaign.player_side)
        if not intel.knows(side):
            side = str(self.campaign.player_side)
        title = "СВЕДЕНИЯ · %s" % intel.label(side)
        screen.blit(
            self.app.font_small.render(
                fit_line(self.app.font_small, title, METRICS_RECT.width - 154),
                True,
                MUTED,
            ),
            (METRICS_RECT.x + 12, METRICS_RECT.y + 10),
        )
        dispatch = getattr(self.campaign, "dispatch", None)
        assets = list(getattr(dispatch, "assets", ()) or ())
        labels = dict(getattr(dispatch, "asset_labels", {}) or {})
        labels.update(_asset_labels(self.campaign.faction(side)))
        known = intel.metrics_for(side)
        for asset in known:
            if asset not in assets:
                assets.append(asset)
        y = METRICS_RECT.y + 38
        for asset in assets[:7]:
            label = labels.get(asset, asset)
            item = known.get(asset)
            if item is None:
                text = "%s — нет донесений" % label
                color = DIM
            else:
                text = "%s — «%s»" % (label, item.band)
                color = TEXT
            icon = icon_surface("metrics/%s" % asset, (14, 14))
            screen.blit(icon, (METRICS_RECT.x + 12, y + 1))
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny, text, METRICS_RECT.width - 44
                    ),
                    True,
                    color,
                ),
                (METRICS_RECT.x + 32, y),
            )
            y += 22
        if not known:
            screen.blit(
                self.app.font_tiny.render(
                    "Прочитайте доклад, чтобы обновить метрику.", True, DIM
                ),
                (METRICS_RECT.x + 12, METRICS_RECT.bottom - 42),
            )
        self._draw_need_alerts(screen)

    def _need_alert_items(self):
        """Иконки только тех нужд героя, что вышли из спокойной полосы."""
        hero = self.campaign.avatar_character()
        return need_alerts(getattr(hero, "needs", {}) or {})

    def _draw_need_alerts(self, screen):
        alerts = self._need_alert_items()
        if not alerts:
            return
        colors = {
            "strained": WARN,
            "urgent": (235, 150, 80),
            "critical": BAD,
        }
        y = METRICS_RECT.bottom - 24
        x = METRICS_RECT.x + 12
        screen.blit(
            self.app.font_tiny.render("нужды:", True, DIM),
            (x, y),
        )
        x += 54
        for item in alerts[:3]:
            screen.blit(
                icon_surface(item["icon"], (13, 13)),
                (x, y + 1),
            )
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny,
                        item["label"],
                        66,
                    ),
                    True,
                    colors.get(item["band"], MUTED),
                ),
                (x + 17, y),
            )
            x += 86
        if len(alerts) > 3:
            screen.blit(
                self.app.font_tiny.render(
                    "+%d" % (len(alerts) - 3), True, WARN
                ),
                (x, y),
            )

    def _draw_header(self, screen):
        player = self._player()
        title = self.campaign.title
        # Шапка разбита на две зоны. Слева — название, время и лидер,
        # справа под кнопками — цель, курс и прогресс. Раньше цель
        # рисовалась на одной строке с кнопками «ДОКЛАДЫ» и «В РАБОТЕ»,
        # поэтому длинный текст уходил под них.
        header_width = self._reports_rect().x - 40
        screen.blit(
            self.app.font_title.render(
                fit_line(self.app.font_title, title, header_width), True, TEXT
            ),
            (24, 4),
        )
        slots = self.campaign.slot_state()
        status = "время %s · скорость %s · цикл %d · слоты %d/%d" % (
            self.campaign.time_label(),
            self.campaign.speed_label(),
            self.campaign.turn,
            slots["used"],
            slots["slots"],
        )
        if self.campaign.outcome:
            status += " · исход: %s" % self.campaign.outcome
        screen.blit(
            self.app.font_small.render(
                fit_line(self.app.font_small, status, 400), True, MUTED
            ),
            (24, 48),
        )
        if player is not None:
            subtitle = "%s · %s" % (
                player.name,
                player.record.get("role_title", "лидер"),
            )
            screen.blit(
                self.app.font_small.render(
                    fit_line(self.app.font_small, subtitle, 400), True, ACCENT
                ),
                (24, 68),
            )
        goal = self._goal_text()
        if goal:
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(self.app.font_tiny, goal, 826), True, MUTED
                ),
                (430, 56),
            )
        course = self._course_label()
        if course:
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(self.app.font_tiny, course, 826), True, ACCENT
                ),
                (430, 71),
            )
        progress = self._progress_text()
        if progress:
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(self.app.font_tiny, progress, 826), True, DIM
                ),
                (430, 86),
            )
        risk = self._risk_text()
        if risk:
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(self.app.font_tiny, risk, 400), True, WARN
                ),
                (24, 88),
            )
        self._draw_progress_bar(screen)

    def _draw_top_buttons(self, screen):
        self._draw_button(
            screen,
            self._chat_rect(),
            "СВЯЗЬ",
            enabled=True,
            accent=True,
        )
        ongoing = self.campaign.ongoing_processes(
            self.campaign.player_side
        )
        self._draw_button(
            screen,
            self._processes_rect(),
            (
                "В РАБОТЕ · %d" % len(ongoing)
                if ongoing
                else "В РАБОТЕ"
            ),
            enabled=True,
            accent=bool(ongoing),
        )
        reports = self.campaign.pending_reports(self.campaign.player_side)
        intercepts = self.campaign.available_interceptions(
            self.campaign.player_side
        )
        attention = len(reports) + len(intercepts)
        self._draw_button(
            screen,
            self._reports_rect(),
            "ДОКЛАДЫ · %d" % attention if attention else "ДОКЛАДЫ",
            enabled=True,
            accent=bool(attention),
        )
        self._draw_button(
            screen,
            self._emulation_rect(),
            "ЭМУЛЯЦИЯ",
            enabled=not self.campaign.finished,
        )

    def _draw_work_panel(self, screen):
        _panel(screen, MID_RECT)
        screen.blit(
            self.app.font_small.render("РАБОТЫ ВАШЕЙ ФРАКЦИИ", True, MUTED),
            (MID_RECT.x + 12, MID_RECT.y + 12),
        )
        screen.blit(
            self.app.font_tiny.render(
                "Клик — выбрать, затем «Начать». Работа идёт во времени.",
                True,
                DIM,
            ),
            (MID_RECT.x + 12, MID_RECT.y + 36),
        )
        options = self._options()
        if not options:
            screen.blit(
                self.app.font_small.render(
                    "Нет доступных работ: организация распалась.", True, BAD
                ),
                (MID_RECT.x + 12, MID_RECT.y + 68),
            )
        for rect, option in self._action_rows():
            action = option["action"]
            selected = option["id"] == self.selected_action_id
            enabled = bool(option.get("enabled"))
            background = (34, 48, 68) if selected else (24, 30, 43)
            pygame.draw.rect(screen, background, rect, border_radius=6)
            pygame.draw.rect(
                screen,
                ACCENT if selected else PANEL_BORDER,
                rect,
                2,
                border_radius=6,
            )
            color = TEXT if enabled else DIM
            screen.blit(
                self.app.font_small.render(
                    fit_line(
                        self.app.font_small,
                        str(action.get("label") or option["id"]),
                        rect.width - 20,
                    ),
                    True,
                    color,
                ),
                (rect.x + 10, rect.y + 4),
            )
            target = _target_name(self.campaign, action)
            cost = option.get("cost") or action.get("cost") or {}
            cost_text = ", ".join(
                cost_phrase(ASSET_LABELS.get(key, key), float(value))
                for key, value in cost.items()
            )
            organ = str(action.get("organ") or action.get("organ_id") or "")
            detail = "цель: %s" % target
            if organ:
                detail = "орган: %s · %s" % (organ, detail)
            course = option.get("course") or {}
            if course.get("aligned"):
                detail += " · курс: %s" % str(
                    course.get("label") or course.get("id") or ""
                )
            if cost_text:
                detail += " · цена: %s" % cost_text
            active_process = self.campaign.process_for_action(
                self.campaign.player_side, option["id"]
            )
            if active_process is not None:
                duration = max(
                    1e-6, float(active_process.get("duration", 0.0))
                )
                left = max(0.0, float(active_process.get("remaining", 0.0)))
                progress = 1.0 - min(1.0, left / duration)
                detail += " · %s" % progress_phrase(progress)
            if not enabled:
                detail += " · %s" % option.get("reason", "недоступно")
            for line_number, line in enumerate(
                wrap_text(self.app.font_tiny, detail, rect.width - 20)[:2]
            ):
                screen.blit(
                    self.app.font_tiny.render(line, True, DIM),
                    (rect.x + 10, rect.y + 23 + line_number * 11),
                )

    def _draw_selected_work(self, screen):
        description_rect = self._description_rect()
        pygame.draw.rect(
            screen, (16, 21, 31), description_rect, border_radius=6
        )
        pygame.draw.rect(
            screen, PANEL_BORDER, description_rect, 2, border_radius=6
        )
        screen.blit(
            self.app.font_tiny.render(
                "ВЫБРАННАЯ РАБОТА", True, MUTED
            ),
            (description_rect.x + 10, description_rect.y + 8),
        )
        selected_option = self._selected_option()
        if selected_option is None:
            hint = (
                "Выберите работу в списке — здесь появятся её описание, "
                "орган-исполнитель, цель и ожидаемый эффект."
            )
            for line_number, line in enumerate(
                wrap_text(
                    self.app.font_tiny,
                    hint,
                    description_rect.width - 20,
                )[:3]
            ):
                screen.blit(
                    self.app.font_tiny.render(line, True, DIM),
                    (
                        description_rect.x + 10,
                        description_rect.y + 30 + line_number * 16,
                    ),
                )
        else:
            action = selected_option["action"]
            organ_id = str(action.get("organ_id") or "")
            organ = (
                self._player().organ(organ_id)
                if self._player() is not None
                else None
            )
            meta = "цель: %s" % _target_name(
                self.campaign, action
            )
            if organ is not None:
                meta = "орган: %s · %s · %s" % (
                    organ.name,
                    metric_phrase("целостность", organ.integrity),
                    meta,
                )
            screen.blit(
                self.app.font_small.render(
                    fit_line(
                        self.app.font_small,
                        str(action.get("label") or selected_option["id"]),
                        description_rect.width - 20,
                    ),
                    True,
                    TEXT,
                ),
                (description_rect.x + 10, description_rect.y + 24),
            )
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny,
                        meta,
                        description_rect.width - 20,
                    ),
                    True,
                    ACCENT,
                ),
                (description_rect.x + 10, description_rect.y + 44),
            )
            description = str(
                action.get("description")
                or "Описание работы не задано."
            )
            y_text = description_rect.y + 62
            for line in wrap_text(
                self.app.font_tiny,
                description,
                description_rect.width - 20,
            )[:3]:
                screen.blit(
                    self.app.font_tiny.render(line, True, MUTED),
                    (description_rect.x + 10, y_text),
                )
                y_text += 14
            routes = selected_option.get("routes") or []
            if routes:
                for route in routes[:2]:
                    marker = (
                        "›"
                        if str(route.get("id"))
                        == str(self.selected_route_id)
                        else " "
                    )
                    text = "%s %s: %s" % (
                        marker,
                        route.get("label") or route.get("id"),
                        route.get("duration_label") or "",
                    )
                    skipped = route.get("skipped") or []
                    if skipped:
                        text += " · пропущено %d" % len(skipped)
                    screen.blit(
                        self.app.font_tiny.render(
                            fit_line(
                                self.app.font_tiny,
                                text,
                                description_rect.width - 20,
                            ),
                            True,
                            GOOD
                            if marker == "›"
                            else DIM,
                        ),
                        (description_rect.x + 10, y_text),
                    )
                    y_text += 12
                screen.blit(
                    self.app.font_tiny.render(
                        "R — сменить маршрут", True, DIM
                    ),
                    (description_rect.x + 10, y_text),
                )
                y_text += 12
            preview = None
            try:
                preview = _preview_report(self.campaign, action)
            except Exception:
                preview = None
            self._draw_preview(
                screen, description_rect, action, preview, y_text + 4
            )

    def _draw_events_panel(self, screen):
        y = self._draw_event_status(screen)
        self._draw_feed(screen, y)

    def _draw_event_status(self, screen):
        _panel(screen, RIGHT_RECT)
        pending = self.campaign.pending_decisions(
            self.campaign.player_side
        )
        heading = "СОБЫТИЯ"
        if pending:
            heading += " · ЖДЁТ РЕШЕНИЯ"
        screen.blit(
            self.app.font_small.render(heading, True, MUTED),
            (RIGHT_RECT.x + 12, RIGHT_RECT.y + 12),
        )
        y = RIGHT_RECT.y + 40
        if pending:
            first = pending[0]
            demand = "Требует решения: %s — %s" % (
                first.get("source_name") or "источник",
                first.get("title") or "сообщение",
            )
            for line in wrap_text(
                self.app.font_tiny, demand, RIGHT_RECT.width - 24
            )[:2]:
                screen.blit(
                    self.app.font_tiny.render(line, True, WARN),
                    (RIGHT_RECT.x + 12, y),
                )
                y += 16
            need = str(first.get("kind") or "") == "need"
            hint = (
                "Откройте «ПОТРЕБНОСТИ» и закройте нужду либо "
                "проигнорируйте."
                if need
                else "Откройте «ДОКЛАДЫ» и примите решение."
            )
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny,
                        hint,
                        RIGHT_RECT.width - 24,
                    ),
                    True,
                    WARN,
                ),
                (RIGHT_RECT.x + 12, y),
            )
            y += 22
        if self.message:
            for line in wrap_text(
                self.app.font_tiny, self.message, RIGHT_RECT.width - 24
            )[:2]:
                screen.blit(
                    self.app.font_tiny.render(line, True, WARN),
                    (RIGHT_RECT.x + 12, y),
                )
                y += 16
            y += 6
        y = self._draw_last_result(screen, y)
        y = self._draw_briefing(screen, y)
        return y

    def _draw_last_result(self, screen, y):
        if self.last_result:
            result = self.last_result
            outcome_color = GOOD if result.get("success") else BAD
            header = "%s -> %s · %s" % (
                result.get("actor_name", "?"),
                result.get("target_name", "?"),
                result.get("label", "работа"),
            )
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny, header, RIGHT_RECT.width - 24
                    ),
                    True,
                    TEXT,
                ),
                (RIGHT_RECT.x + 12, y),
            )
            y += 16
            outcome = "%s · %s" % (
                "успех" if result.get("success") else "провал",
                chance_phrase(result.get("chance", 0.0)),
            )
            screen.blit(
                self.app.font_tiny.render(outcome, True, outcome_color),
                (RIGHT_RECT.x + 12, y),
            )
            y += 16
            deltas = result.get("asset_deltas") or {}
            for scope, prefix in (
                ("self", "вы"),
                ("target", "цель"),
            ):
                items = deltas.get(scope) or {}
                if not items:
                    continue
                parts = [
                    delta_phrase(ASSET_LABELS.get(key, key), 0.0, value)
                    for key, value in items.items()
                ]
                line = "%s: %s" % (prefix, "; ".join(parts))
                for wrapped in wrap_text(
                    self.app.font_tiny, line, RIGHT_RECT.width - 24
                )[:2]:
                    screen.blit(
                        self.app.font_tiny.render(wrapped, True, MUTED),
                        (RIGHT_RECT.x + 12, y),
                    )
                    y += 14
            text = str(result.get("text") or "")
            for line in wrap_text(
                self.app.font_tiny, text, RIGHT_RECT.width - 24
            )[:2]:
                screen.blit(
                    self.app.font_tiny.render(line, True, MUTED),
                    (RIGHT_RECT.x + 12, y),
                )
                y += 15
            y += 8
        return y

    def _draw_briefing(self, screen, y):
        briefing = self.campaign.staff_briefing(
            self.campaign.player_side
        )
        if briefing.get("lines") and y < RIGHT_RECT.bottom - 120:
            header = "ШТАБ · %s" % (
                briefing.get("chief") or "начальник штаба"
            )
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny,
                        header,
                        RIGHT_RECT.width - 24,
                    ),
                    True,
                    DIM,
                ),
                (RIGHT_RECT.x + 12, y),
            )
            y += 16
            for line in briefing.get("lines")[:3]:
                for wrapped in wrap_text(
                    self.app.font_tiny,
                    str(line),
                    RIGHT_RECT.width - 24,
                )[:1]:
                    screen.blit(
                        self.app.font_tiny.render(wrapped, True, MUTED),
                        (RIGHT_RECT.x + 12, y),
                    )
                    y += 14
            y += 4
        return y

    def _draw_feed(self, screen, y):
        feed = self._story_feed()
        total = len(feed)
        offset = min(self.log_scroll, max(0, total - 1))
        self.log_scroll = offset
        shown = total - offset
        header = "ЛЕНТА"
        if total:
            header += " · %d/%d" % (shown, total)
            if offset:
                header += " · колесо ↑ — старее"
        screen.blit(
            self.app.font_tiny.render(
                fit_line(
                    self.app.font_tiny, header, RIGHT_RECT.width - 24
                ),
                True,
                DIM,
            ),
            (RIGHT_RECT.x + 12, y),
        )
        y += 18
        if not feed:
            for line in wrap_text(
                self.app.font_tiny,
                "Пока событий нет. Источники пришлют вести, когда "
                "появится повод.",
                RIGHT_RECT.width - 24,
            )[:3]:
                screen.blit(
                    self.app.font_tiny.render(line, True, MUTED),
                    (RIGHT_RECT.x + 12, y),
                )
                y += 15
        for entry in reversed(feed[:shown]):
            if y > RIGHT_RECT.bottom - 24:
                break
            label = str(
                entry.get("title")
                or entry.get("category")
                or "Событие"
            )
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny, label, RIGHT_RECT.width - 24
                    ),
                    True,
                    ACCENT,
                ),
                (RIGHT_RECT.x + 12, y),
            )
            y += 15
            for line in wrap_text(
                self.app.font_tiny,
                str(entry.get("text") or ""),
                RIGHT_RECT.width - 24,
            )[:2]:
                if y > RIGHT_RECT.bottom - 20:
                    break
                screen.blit(
                    self.app.font_tiny.render(line, True, MUTED),
                    (RIGHT_RECT.x + 12, y),
                )
                y += 14
            y += 6

    def _draw_bottom_panel(self, screen):
        _panel(screen, BOTTOM_RECT)
        self._draw_button(
            screen,
            self._execute_rect(),
            "Начать · 1 слот",
            enabled=self.selected_action_id is not None
            and self.campaign.slot_state()["free"] > 0
            and not self.campaign.finished,
        )
        self._draw_button(
            screen,
            self._speed_up_rect(),
            (
                "Максимум"
                if not self.campaign.can_speed_up()
                else "Ускорить · %s" % self.campaign.speed_label()
            ),
            enabled=not self.campaign.finished
            and self.campaign.can_speed_up(),
            accent=self.campaign.can_speed_up(),
        )
        self._draw_button(
            screen,
            self._slow_down_rect(),
            (
                "Медленнее · %s" % self.campaign.speed_label()
                if self.campaign.can_slow_down()
                else "Минимум · %s" % self.campaign.speed_label()
            ),
            enabled=not self.campaign.finished
            and self.campaign.can_slow_down(),
        )
        self._draw_button(
            screen,
            self._network_rect(),
            "Сеть",
            enabled=True,
        )
        self._draw_button(
            screen,
            self._codex_rect(),
            "Кодекс",
            enabled=True,
        )
        if self.campaign.finished:
            self._draw_button(
                screen,
                self._finish_rect(),
                "Принять исход",
                accent=True,
            )
        else:
            active = self.campaign.active_processes(self.campaign.player_side)
            settling = self.campaign.settling_processes(
                self.campaign.player_side
            )
            slots = self.campaign.slot_state()
            if active:
                hint = "В работе %d · эффектов %d · слоты %d/%d" % (
                    len(active),
                    len(settling),
                    slots["used"],
                    slots["slots"],
                )
            elif settling:
                hint = (
                    "Эффектов %d · свободно слотов %d"
                    % (len(settling), slots["free"])
                )
            else:
                hint = "Свободно слотов %d · выбрано: %s" % (
                    slots["free"],
                    self.selected_action_id or "ничего",
                )
            screen.blit(
                self.app.font_tiny.render(
                    fit_line(
                        self.app.font_tiny,
                        hint,
                        self._execute_rect().x - BOTTOM_RECT.x - 20,
                    ),
                    True,
                    DIM,
                ),
                (BOTTOM_RECT.x + 10, BOTTOM_RECT.y + 20),
            )

    def draw(self, screen):
        self._draw_header(screen)
        self._draw_top_buttons(screen)

        self._draw_map(screen)
        self._draw_metrics(screen)

        self._draw_work_panel(screen)
        self._draw_selected_work(screen)
        self._draw_events_panel(screen)
        self._draw_bottom_panel(screen)
