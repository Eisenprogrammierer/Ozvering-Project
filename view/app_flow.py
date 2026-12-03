"""Исходы сюжета, журнал тика и оффлайн-догон мира."""

from __future__ import annotations

from .app_support import (
    logger,
)


class AppFlowMixin:

    def finish_storyline_outcome(self, outcome):
        if outcome not in ("win", "lose"):
            return False
        if self.storyline_interpreter is None:
            return False
        if self.pending_storyline_outcome is not None or getattr(
            self.storyline_interpreter, "finished", False
        ):
            return False
        self.pending_storyline_outcome = outcome
        self.storyline_interpreter.finished = True
        try:
            from .support.product_metrics import campaign_finished

            campaign_finished(outcome)
        except Exception:
            pass
        return True

    def check_storyline_end_of_day(self):
        if self.storyline_interpreter is None:
            return
        if getattr(self.storyline_interpreter, "finished", False):
            return
        lose = False
        win = False
        if hasattr(self.storyline_interpreter, "check_lose_conditions"):
            lose = self.storyline_interpreter.check_lose_conditions()
        if hasattr(self.storyline_interpreter, "check_win_conditions"):
            win = self.storyline_interpreter.check_win_conditions()
        if lose:
            self.finish_storyline_outcome("lose")
        elif win:
            self.finish_storyline_outcome("win")

    def open_turn_log(self):
        from .ui.overlays import TurnLogOverlay

        self.manager.push(TurnLogOverlay(self))
        logger.debug("Открыт оверлей лога тика")

    def process_pending_storyline_outcome(self):
        outcome = self.pending_storyline_outcome
        if outcome is None:
            return
        self.pending_storyline_outcome = None
        if outcome == "lose":
            self._show_lose_scene()
        elif outcome == "win":
            self._show_win_scene()

    def _apply_offline_progress(self, world_snapshot):
        """Ограниченный оффлайн-догон после загрузки (§7 №31).

        Догон идёт только для прикреплённого незавершённого мира, только при
        `offline_progress` в конфиге и только в пределах `max_offline_days`.
        Старый сейв без `saved_at`, время из будущего и сломанные часы
        дают ноль дней.
        """
        world = self.world
        if world is None or not world.attached or world.finished:
            return 0
        if not world.offline_progress:
            return 0
        saved_at = (world_snapshot or {}).get("saved_at")
        if saved_at is None:
            return 0
        from campaign.clock import CampaignClock, offline_days

        clock = CampaignClock(
            seconds_per_day=world.seconds_per_day,
            max_catchup_days=world.max_offline_days,
            paused=False,
        )
        days = offline_days(saved_at, clock=clock)
        if days <= 0:
            return 0
        results = world.advance_days(days, max_days=world.max_offline_days)
        logger.info(
            "Оффлайн-догон: %d дн.; день=%d, завершено=%s",
            len(results),
            world.day,
            world.finished,
        )
        return len(results)
