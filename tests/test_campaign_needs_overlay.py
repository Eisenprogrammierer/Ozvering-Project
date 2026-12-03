"""Вкладка потребностей: полный список героя и только личная забота."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

pygame = pytest.importorskip("pygame")

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGNS = ROOT / "configs" / "campaigns"


@pytest.fixture(autouse=True)
def _reset_audio():
    yield
    try:
        if pygame.mixer.get_init():
            pygame.mixer.quit()
    except Exception:
        pass


def _preset(seed=11):
    from campaign.preset import CampaignPresetGenerator
    from campaign.roles import RoleCatalog

    return CampaignPresetGenerator(
        catalog=RoleCatalog.load(ROOT / "configs" / "roles"),
        template_path=CAMPAIGNS / "empire_campaign.json",
    ).generate(seed=seed)


def _app_with_campaign():
    from campaign.automata import AutomataCampaign
    from view.app import App

    preset = _preset()
    campaign = AutomataCampaign(preset, seed=11)
    app = App()
    app.storyline_interpreter = None
    app.campaign_preset = preset
    app.automata_campaign = campaign
    return app, campaign


def test_needs_overlay_shows_all_hero_needs_without_numbers():
    from view.screens.campaign_needs import NeedsOverlay

    app, campaign = _app_with_campaign()
    hero = campaign.avatar_character()
    assert hero is not None
    hero.needs["hunger"] = 0.9
    overlay = NeedsOverlay(app, campaign)
    items = overlay._need_items()
    assert {item["key"] for item in items} == set(hero.needs)
    assert items[0]["key"] == "hunger"
    assert all("value" in item for item in items)
    assert all(
        item["band"] in {"calm", "strained", "urgent", "critical"}
        for item in items
    )

    surface = pygame.Surface((1280, 720))
    overlay.draw(surface)
    app.quit()


def test_overlay_offers_only_self_care():
    from view.screens.campaign_needs import NeedsOverlay

    app, campaign = _app_with_campaign()
    hero = campaign.avatar_character()
    hero.needs["hunger"] = 0.9
    faction = campaign.faction(campaign.player_side)
    faction.add_asset("supply", 0.2)
    overlay = NeedsOverlay(app, campaign)
    options = overlay._care_options()
    assert {option["id"] for option in options} == {"feed", "rest", "treat"}
    assert all(option["target_is_self"] for option in options)

    feed = next(option for option in options if option["id"] == "feed")
    assert feed["enabled"] is True
    overlay._perform(feed)
    assert "взято в работу" in overlay.message
    app.quit()


def test_other_characters_have_no_personal_care():
    from campaign.automata import AutomataCampaign

    campaign = AutomataCampaign(_preset(), seed=11)
    other = next(
        item
        for item in campaign.character_options(campaign.player_side)
        if not item.get("is_player")
    )
    options = campaign.character_interaction_options(
        campaign.player_side, other["id"]
    )
    assert not any(
        option["interaction"].get("self_only") for option in options
    )
