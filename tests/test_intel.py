"""Разведка игрока: метрики из прочитанных докладов и карта из вестей.

Проверяется главный инвариант: симуляция знает всё, а экран игрока —
только прочитанное. Доклад не меняет метрику в момент выпуска; карта
не открывает узел раньше срока новости; стартовая точка — собственная
фракция.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGNS = ROOT / "configs" / "campaigns"


def _preset(template_id="empire_campaign", seed=11):
    from campaign.preset import CampaignPresetGenerator
    from campaign.roles import RoleCatalog

    return CampaignPresetGenerator(
        catalog=RoleCatalog.load(ROOT / "configs" / "roles"),
        template_path=CAMPAIGNS / ("%s.json" % template_id),
    ).generate(seed=seed)


def _campaign(seed=11):
    from campaign.automata import AutomataCampaign

    campaign = AutomataCampaign(_preset(seed=seed), seed=seed)
    campaign.dispatch.rumor_enabled = False
    return campaign


def test_preset_carries_world_map_without_coordinates():
    preset = _preset()
    world = preset.as_dict()["map"]
    assert world["model"] == "metric_graph"
    assert "x" not in world
    assert "y" not in world
    campaign = _campaign()
    assert campaign.world_map.nodes == (
        "amber",
        "blue",
        "green",
        "red",
    )
    assert campaign.world_map.distance("red", "blue") == 2.0


def test_initial_metrics_cover_only_own_faction():
    campaign = _campaign()
    player = campaign.faction(campaign.player_side)
    known = campaign.intel.metrics_for(player.side)
    assert set(known) == set(campaign.dispatch.assets)
    assert all(item.value is not None for item in known.values())
    for side in campaign.factions:
        if side == player.side:
            continue
        assert not campaign.intel.metrics_for(side)
        assert not campaign.intel.knows(side)


def test_unread_report_does_not_change_metrics():
    campaign = _campaign()
    report = campaign.dispatch.issue()
    assert report is not None
    side = report["side"]
    asset = report["asset"]
    other = next(
        key for key in campaign.dispatch.assets if key != asset
    )
    untouched = campaign.intel.metric(side, other)
    campaign.intel.metrics[side].pop(asset, None)
    assert campaign.intel.metric(side, asset) is None
    campaign.refresh_intel()
    assert campaign.intel.metric(side, asset) is None
    assert campaign.mark_report_read(report["id"]) is True
    knowledge = campaign.intel.metric(side, asset)
    assert knowledge is not None
    assert knowledge.report_id == report["id"]
    assert knowledge.band == report["band_label"]
    assert knowledge.value == report["perceived"]
    # Доклад об одном активе не трогает остальные сведения.
    assert campaign.intel.metric(side, other) == untouched


def test_read_report_updates_only_its_asset():
    campaign = _campaign()
    report = campaign.dispatch.issue()
    assert report is not None
    side = report["side"]
    before = {
        asset: item.as_dict()
        for asset, item in campaign.intel.metrics_for(side).items()
    }
    assert campaign.mark_report_read(report["id"]) is True
    after = campaign.intel.metrics_for(side)
    for asset, item in before.items():
        if asset == report["asset"]:
            continue
        assert after[asset].as_dict() == item
    assert after[report["asset"]].report_id == report["id"]
    # Повторное чтение не сдвигает метрику.
    assert campaign.mark_report_read(report["id"]) is False
    assert after[report["asset"]].as_dict() == (
        campaign.intel.metric(side, report["asset"]).as_dict()
    )


def test_news_reveals_map_node_only_after_release():
    campaign = _campaign()
    news = {
        "id": "news-1",
        "category": "news",
        "subject_side": "blue",
        "release_at": 100.0,
        "visible": True,
    }
    assert campaign.intel.observe_news(news, elapsed=99.0) is False
    assert not campaign.intel.knows("blue")
    assert campaign.intel.observe_news(news, elapsed=100.0) is True
    assert campaign.intel.knows("blue")
    assert campaign.intel.distance("red", "blue") == 2.0


def test_news_known_by_faction_id_resolves_to_side():
    campaign = _campaign()
    news = {
        "id": "news-2",
        "category": "news",
        "faction_id": "faction_republic",
        "source_name": "Городская сводка",
        "release_at": 0.0,
        "visible": True,
    }
    assert campaign.intel.observe_news(news, elapsed=0.0) is True
    assert campaign.intel.knows("blue")
    # Заголовок вести не должен подменять имя узла карты.
    assert campaign.intel.label("blue") == campaign.map_labels["blue"]


def test_news_unknown_node_is_ignored():
    campaign = _campaign()
    news = {
        "id": "news-3",
        "category": "news",
        "subject_side": "unknown",
        "release_at": 0.0,
        "visible": True,
    }
    assert campaign.intel.observe_news(news, elapsed=0.0) is False
    assert not campaign.intel.knows("unknown")


def test_reading_report_does_not_open_map_node():
    campaign = _campaign()
    campaign.intel.observe_report(
        {
            "id": "report-x",
            "side": "blue",
            "asset": "legitimacy",
            "band_label": "шатко",
            "perceived": 0.4,
        },
        elapsed=0.0,
    )
    assert campaign.intel.metric("blue", "legitimacy") is not None
    assert not campaign.intel.knows("blue")


def test_intel_survives_snapshot():
    campaign = _campaign()
    report = campaign.dispatch.issue()
    assert report is not None
    campaign.mark_report_read(report["id"])
    campaign.intel.observe_news(
        {
            "id": "news-4",
            "category": "news",
            "subject_side": "green",
            "release_at": 0.0,
            "visible": True,
        },
        elapsed=0.0,
    )
    saved = campaign.save_snapshot()
    from campaign.automata import AutomataCampaign

    restored = AutomataCampaign(_campaign_preset(), seed=11, snapshot=saved)
    assert restored.intel.known_ids() == campaign.intel.known_ids()
    assert restored.intel.metrics_for(campaign.player_side) == (
        campaign.intel.metrics_for(campaign.player_side)
    )


def test_old_snapshot_without_intel_seeds_own_metrics():
    campaign = _campaign()
    saved = campaign.save_snapshot()
    saved.pop("intel", None)
    from campaign.automata import AutomataCampaign

    restored = AutomataCampaign(_campaign_preset(), seed=11, snapshot=saved)
    assert restored.intel.known_ids() == (campaign.player_side,)
    assert set(restored.intel.metrics_for(campaign.player_side)) == set(
        restored.dispatch.assets
    )


def _campaign_preset(seed=11):
    return _preset(seed=seed)
