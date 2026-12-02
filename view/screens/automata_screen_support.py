from __future__ import annotations

import pygame

from view.support.log_journal import get_logger
from view.support.metrics import effect_phrase

logger = get_logger("view.automata")

WIDTH, HEIGHT = 1280, 720
TOP_H = 104
MAP_RECT = pygame.Rect(24, TOP_H, 344, 286)
METRICS_RECT = pygame.Rect(24, TOP_H + 294, 344, 226)
MID_RECT = pygame.Rect(388, TOP_H, 420, 520)
RIGHT_RECT = pygame.Rect(828, TOP_H, 428, 520)
BOTTOM_RECT = pygame.Rect(24, 646, 1232, 54)
CHAT_RECT = pygame.Rect(1136, 14, 120, 40)
ACTION_ROW_H = 52
DESCRIPTION_H = 184
OPTIONS_TTL = 0.35
MAP_MIN_ZOOM = 0.55
MAP_MAX_ZOOM = 2.8
MAP_ZOOM_STEP = 1.14
PANEL_BG = (18, 23, 33, 238)
PANEL_BORDER = (58, 70, 92)
TEXT = (225, 230, 238)
MUTED = (145, 158, 176)
DIM = (105, 116, 134)
ACCENT = (78, 155, 224)
GOOD = (100, 200, 150)
BAD = (226, 112, 112)
WARN = (230, 184, 96)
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


def _panel(surface, rect):
    shape = pygame.Surface(rect.size, pygame.SRCALPHA)
    shape.fill(PANEL_BG)
    surface.blit(shape, rect.topleft)
    pygame.draw.rect(surface, PANEL_BORDER, rect, 2, border_radius=8)


def _asset_labels(faction):
    labels = dict(ASSET_LABELS)
    labels.update(
        (getattr(faction, "record", {}) or {}).get("asset_labels") or {}
    )
    return labels


def _target_name(campaign, action):
    target = str(action.get("target") or "rival")
    if target == "self":
        return "себя"
    if target == "rival":
        faction = campaign.faction(campaign.rival_of(campaign.player_side))
    elif target in ("any", "all", "all_rivals", "other"):
        return "любую фракцию"
    elif target == "strongest":
        return "сильнейшего"
    elif target == "weakest":
        return "слабейшего"
    else:
        faction = campaign.faction(target)
        if faction is None:
            for item in campaign.factions.values():
                if target in (item.id, item.name):
                    faction = item
                    break
    return getattr(faction, "name", target)


def _effect_to_text(effect):
    """Плоский словарь эффекта в «ключ ±0.00 · ключ ±0.00»."""
    if not isinstance(effect, dict) or not effect:
        return ""
    parts = []
    for key, value in effect.items():
        try:
            number = float(value)
        except (TypeError, ValueError):
            parts.append("%s %s" % (ASSET_LABELS.get(key, key), value))
            continue
        label = ASSET_LABELS.get(key, key)
        parts.append(effect_phrase(label, number))
    return " · ".join(parts)


def _projection_text(projections):
    """Проекции ``{self: {...}, target: {...}}`` в читаемую строку."""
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


def _preview_report(campaign, action):
    """Симулировать обработчик на текущем снимке для превью эффекта.

    Строит ``WorkPlan`` через ``build_work`` и зовёт ``handlers.receive``
    с ``success=True`` и ``success=False``. Возвращает
    ``(plan, report_ok, report_fail)`` или ``None``, если ``template`` нет
    (legacy-контент). Ничего не применяет.
    """
    actor = campaign.faction(campaign.player_side)
    if actor is None:
        return None
    target_side = campaign._target_side(
        campaign.player_side, action
    )
    target = campaign.faction(target_side)
    if target is None:
        return None
    try:
        from campaign.work import build_work
        from campaign.handlers import receive as handler_receive
    except Exception:
        return None
    try:
        plan = build_work(action, actor, target, campaign)
    except Exception:
        plan = None
    if plan is None:
        return None
    work = plan.to_work()
    reports = {}
    for success in (True, False):
        try:
            reports[success] = handler_receive(
                work, plan, actor, target, campaign, success=success
            )
        except Exception:
            reports[success] = None
    if reports.get(True) is None and reports.get(False) is None:
        return None
    return plan, reports.get(True), reports.get(False)


__all__ = [
    'logger',
    'TOP_H',
    'MAP_RECT',
    'METRICS_RECT',
    'MID_RECT',
    'RIGHT_RECT',
    'BOTTOM_RECT',
    'CHAT_RECT',
    'ACTION_ROW_H',
    'DESCRIPTION_H',
    'OPTIONS_TTL',
    'MAP_MIN_ZOOM',
    'MAP_MAX_ZOOM',
    'MAP_ZOOM_STEP',
    'PANEL_BG',
    'PANEL_BORDER',
    'TEXT',
    'MUTED',
    'DIM',
    'ACCENT',
    'GOOD',
    'BAD',
    'WARN',
    'ASSET_LABELS',
    '_panel',
    '_asset_labels',
    '_target_name',
    '_effect_to_text',
    '_projection_text',
    '_preview_report',
]
