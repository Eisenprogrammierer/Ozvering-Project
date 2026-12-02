"""RL-предпочтения Soar: компилятор, обучение и сравнение."""

from __future__ import annotations

from pathlib import Path

import pytest

from campaign.automata import AutomataCampaign
from campaign.cognition.errors import BackendError, SoarError
from campaign.cognition.rl_compiler import (
    RlModel,
    check_policy,
    load_model,
    model_from_dict,
    render_policy,
)
from campaign.cognition.soar_rl import (
    RlEpisode,
    RlPreference,
    SoarRlPolicy,
    SoarRlTrainer,
    compare_episodes,
)
from campaign.preset import CampaignPresetGenerator
from campaign.roles import RoleCatalog

ROOT = Path(__file__).resolve().parents[1]


def _preset(seed=11):
    generator = CampaignPresetGenerator(
        catalog=RoleCatalog.load(ROOT / "configs" / "roles"),
        template_path=ROOT / "configs" / "campaigns" / "empire_campaign.json",
    )
    return generator.generate(seed=seed)


def _campaign(seed=11):
    return AutomataCampaign(_preset(seed), seed=seed)


def _episodes(count=24):
    result = []
    for index in range(count):
        chosen = "a" if index % 2 == 0 else "b"
        reward = 1.0 if chosen == "a" else -1.0
        result.append(RlEpisode("ctx", ("a", "b"), chosen, reward))
    return result


def test_rl_policy_matches_config():
    model = check_policy()
    assert isinstance(model, RlModel)
    assert model.digest()
    text = render_policy(load_model())
    assert "source_digest:" in text
    assert ":template" in text
    assert "rl*finish" in text


def test_rl_model_rejects_unknown_version():
    with pytest.raises(SoarError):
        model_from_dict({"version": 99})


def test_rl_episode_validates_candidates():
    with pytest.raises(BackendError):
        RlEpisode("ctx", (), "a", 0.0)
    with pytest.raises(BackendError):
        RlEpisode("ctx", ("a", "b"), "c", 0.0)
    with pytest.raises(BackendError):
        RlEpisode("ctx", ("a", "a"), "a", 0.0)


def test_trainer_learns_best_action():
    pytest.importorskip("soar_sml")
    episodes = _episodes(24)
    trainer = SoarRlTrainer(seed=3)
    try:
        assert trainer.train(episodes) == 24
        table = trainer.learn_policy(episodes)
        assert table == {"ctx": "a"}
        assert trainer.queries >= 25
        assert trainer.errors == 0
        report = trainer.report()
        assert report["trained"] == 24
        assert report["elapsed_ms"] >= 0.0
    finally:
        trainer.close()


def test_compare_episodes_passes_when_rl_beats_logged_choice():
    pytest.importorskip("soar_sml")
    report = compare_episodes(
        _episodes(40),
        config={
            "min_episodes": 10,
            "coverage_threshold": 0.5,
            "reward_tolerance": 0.0,
        },
    )
    assert report["available"] is True
    assert report["train"] == 28
    assert report["eval"] == 12
    assert report["policy"] == {"ctx": "a"}
    assert report["coverage"] == 1.0
    assert report["lift"] > 0.0
    assert report["passed"] is True
    assert report["ok"] is True


def test_compare_episodes_needs_enough_history():
    pytest.importorskip("soar_sml")
    report = compare_episodes(
        _episodes(6),
        config={"min_episodes": 20, "coverage_threshold": 0.5},
    )
    assert report["passed"] is False
    assert "эпизодов" in report["reason"]


def test_compare_episodes_without_soar_is_explicit(monkeypatch):
    import campaign.cognition.soar_rl as soar_rl

    monkeypatch.setattr(soar_rl, "soar_available", lambda: False)
    report = compare_episodes(_episodes(24))
    assert report["available"] is False
    assert report["unavailable"] is True
    assert report["ok"] is False


def test_policy_roundtrip_and_unknown_context():
    policy = SoarRlPolicy({"ctx": "a"})
    assert policy.choose("ctx", ["a", "b"]) == "a"
    assert policy.choose("ctx", ["b"]) is None
    assert policy.choose("other", ["a"]) is None
    restored = SoarRlPolicy.from_dict(policy.to_dict())
    assert restored.policy == policy.policy
    with pytest.raises(BackendError):
        SoarRlPolicy({}, version=99)


def test_rl_preference_learns_relative_advantage():
    table = RlPreference(min_visits=2, blend=0.5)
    for _ in range(3):
        table.observe("ctx", "a", 1.0)
        table.observe("ctx", "b", -1.0)
    preferences = table.preference("ctx", ["a", "b", "c"])
    assert preferences["a"] > 0.0 > preferences["b"]
    assert "c" not in preferences
    assert max(abs(value) for value in preferences.values()) <= 0.5
    report = table.report()
    assert report["contexts"] == 1
    assert report["actions"] == 2
    assert report["observations"] == 6
    restored = RlPreference.from_dict(table.to_dict())
    assert restored.to_dict() == table.to_dict()


def test_rl_preference_stays_quiet_until_enough_visits():
    table = RlPreference(min_visits=2, blend=0.5)
    table.observe("ctx", "a", 1.0)
    assert table.preference("ctx", ["a", "b"]) == {}
    for _ in range(2):
        table.observe("ctx", "a", 1.0)
        table.observe("ctx", "b", 1.0)
    assert table.preference("ctx", ["a", "b"]) == {}


def test_soar_preferences_shift_choice():
    pytest.importorskip("soar_sml")
    from campaign.cognition.soar_runtime import SoarNpcPolicy

    policy = SoarNpcPolicy()
    candidates = [("a", "food", 1.0), ("b", "food", 1.0)]
    # Легаси tie-break выбирает больший id, когда оценки равны.
    assert policy.choose(candidates, {"food": 0.5}) == "b"
    assert policy.choose(
        candidates,
        {"food": 0.5},
        preferences={"a": 1.0},
    ) == "a"


def test_campaign_rl_preferences_join_soar_context():
    campaign = _campaign(11)
    side = next(
        item for item in campaign.factions if item != campaign.player_side
    )
    leader = campaign._leader(side)
    assert leader is not None
    context = campaign._rl_context(
        side, leader, campaign._rl_satisfaction(leader)
    )
    table = campaign._rl_preferences()
    for _ in range(3):
        table.observe(context, "a", 1.0)
        table.observe(context, "b", -1.0)
    candidates = [("a", "food", 1.0), ("b", "food", 1.0)]
    preferences = campaign._rl_preferences_for(side, leader, candidates)
    assert preferences["a"] > 0.0 > preferences["b"]

    campaign.ai_model["npc_policy"]["rl"]["enabled"] = False
    assert campaign._rl_preferences_for(side, leader, candidates) == {}


def test_rl_enabled_by_default_and_can_be_disabled():
    campaign = _campaign(11)
    report = campaign.rl_episode_report()
    assert report["enabled"] is True
    assert report["episodes"] == 0
    assert report["ok"] is True
    assert campaign.npc_outcome_report()["rl"]["enabled"] is True

    campaign.ai_model["npc_policy"]["rl"] = {
        "enabled": False,
        "seed": 11,
    }
    report = campaign.rl_episode_report()
    assert report["enabled"] is False
    assert report["episodes"] == 0
    assert report["ok"] is True
    assert campaign.npc_outcome_report()["rl"]["enabled"] is False


def test_campaign_collects_rl_episodes_and_resets_on_snapshot():
    campaign = _campaign(11)
    campaign.ai_model["npc_policy"]["rl"] = {
        "enabled": True,
        "seed": 11,
        "min_episodes": 8,
        "max_episodes": 512,
    }
    campaign.run(turns=4)
    report = campaign.rl_episode_report()
    assert report["enabled"] is True
    assert report["episodes"] > 0
    assert report["contexts"] >= 1
    assert report["preference"]["observations"] > 0
    outcome = campaign.npc_outcome_report()
    assert outcome["rl"]["episodes"] == report["episodes"]
    assert outcome["rl"]["ok"] is True

    snapshot = campaign.save_snapshot()
    restored = AutomataCampaign(_preset(11), seed=11, snapshot=snapshot)
    assert restored.rl_episode_report()["enabled"] is True
    assert restored.rl_episode_report()["episodes"] == 0
    assert restored.rl_episode_report()["pending"] == report["pending"]
    assert restored.rl_episode_report()["preference"] == report["preference"]

    campaign.run(turns=2)
    restored.run(turns=2)
    assert restored.snapshot() == campaign.snapshot()
    assert restored.rl_episode_report()["preference"] == (
        campaign.rl_episode_report()["preference"]
    )
