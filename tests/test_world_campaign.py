"""Адаптер дневного мира к кампании автоматов.

Первый срез единого 4-2-1-пути: ``agora_world.json`` превращается в
данные кампании в памяти. Тесты используют production-контент явными
путями, потому что общий ``conftest`` подменяет каталоги на фикстуры.
"""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs"
WORLDS = CONFIGS / "worlds"


@pytest.fixture
def world():
    from campaign.world import load_world

    return load_world(WORLDS / "agora_world.json")


def _profile(archetype_id="street_musician", name="Лира"):
    return {
        "name": name,
        "archetype_id": archetype_id,
        "summary": "Торговый дом · Свобода",
        "traits": ["Творчество"],
    }


def _start(world):
    return {
        "node_id": "agora_street",
        "office_id": "street_musician",
    }


def test_adapter_builds_campaign_data_from_production_world(world):
    from campaign.world_campaign import (
        FREE_AVATAR_ID,
        FREE_SIDE,
        world_campaign_data,
    )

    start = _start(world)
    data = world_campaign_data(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )

    scenario = data["scenario"]
    assert scenario["player_side"] == FREE_SIDE
    assert scenario["free_avatar"] is True
    assert data["player_faction_id"] == FREE_SIDE
    assert data["player_character_id"] == FREE_AVATAR_ID

    polity_ids = {item["id"] for item in world["polities"]}
    faction_sides = {item["side"] for item in data["factions"]}
    assert polity_ids <= faction_sides
    assert FREE_SIDE in faction_sides

    free_faction = next(
        item for item in data["factions"] if item["side"] == FREE_SIDE
    )
    assert [organ["id"] for organ in free_faction["organs"]] == [
        start["node_id"]
    ]
    assert free_faction["organs"][0]["links"] == []
    assert free_faction["actions"], "свободный житель должен иметь работы"

    avatar = next(
        item
        for item in data["characters"]
        if item["id"] == FREE_AVATAR_ID
    )
    assert avatar["side"] == FREE_SIDE
    assert avatar["name"] == "Лира"
    assert avatar["post_id"] == start["office_id"]
    assert avatar["scene_id"] == start["node_id"]

    node_ids = {item["id"] for item in world["nodes"]}
    for faction in data["factions"]:
        organ_ids = {organ["id"] for organ in faction["organs"]}
        assert organ_ids <= node_ids
        for organ in faction["organs"]:
            assert set(organ["links"]) <= organ_ids, (
                faction["side"],
                organ["id"],
            )


def test_adapter_campaign_starts_and_advances(world):
    from campaign.world_campaign import (
        FREE_AVATAR_ID,
        FREE_SIDE,
        build_world_campaign,
    )

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )

    assert campaign.free_avatar is True
    assert campaign.player_side == FREE_SIDE
    assert campaign.player is not None
    assert campaign.player.side == FREE_SIDE
    assert campaign.avatar is not None
    assert campaign.avatar.character_id == FREE_AVATAR_ID
    assert campaign.avatar.faction_id == FREE_SIDE
    assert campaign.avatar_character() is not None
    assert campaign.player.organs
    assert campaign.avatar_character().campaign_post_id == start["office_id"]

    options = campaign.action_options(FREE_SIDE)
    assert options, "у свободной стороны должны быть доступные работы"
    assert any(item["id"] == "inspect" for item in options)

    before = campaign.turn
    campaign.advance()
    assert campaign.turn >= before
    assert campaign.save_snapshot()["free_avatar"] is True


def test_free_side_is_not_auto_played(world):
    from campaign.world_campaign import (
        FREE_SIDE,
        build_world_campaign,
    )

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    hero = campaign.avatar_character()
    assert hero is not None
    assert hero.campaign_is_player is True
    used_before = dict(campaign.player.action_uses)

    campaign.advance()

    assert campaign.player.side == FREE_SIDE
    assert dict(campaign.player.action_uses) == used_before


def test_adapter_snapshot_roundtrip_keeps_free_avatar(world):
    from campaign.world_campaign import (
        FREE_SIDE,
        build_world_campaign,
    )

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    campaign.advance()
    snapshot = campaign.save_snapshot()

    from campaign.automata import AutomataCampaign

    restored = AutomataCampaign(campaign.data, seed=7)
    restored.load_snapshot(snapshot)

    assert restored.free_avatar is True
    assert restored.player_side == FREE_SIDE
    assert restored.avatar_character() is not None
    assert restored.turn == campaign.turn
    assert restored.avatar_actions_left() == campaign.avatar_actions_left()


def test_adapter_rejects_unknown_start_node(world):
    from campaign.world_campaign import world_campaign_data

    with pytest.raises(ValueError):
        world_campaign_data(
            world,
            profile=_profile(),
            node_id="missing_node",
            office_id="street_musician",
        )


def test_adapter_starts_every_archetype_from_free_storyline(world):
    import json

    from campaign.world_campaign import build_world_campaign

    data = json.loads(
        (CONFIGS / "storylines" / "agora_campaign.json").read_text(
            encoding="utf-8"
        )
    )
    entries = data.get("free_start") or {}
    assert entries
    for archetype_id, entry in entries.items():
        campaign = build_world_campaign(
            world,
            profile=_profile(archetype_id=archetype_id),
            node_id=entry["node_id"],
            office_id=entry["office_id"],
            seed=7,
        )
        hero = campaign.avatar_character()
        assert hero is not None, archetype_id
        assert hero.campaign_post_id == entry["office_id"], archetype_id
        assert campaign.player.organs, archetype_id


def test_mapped_action_keeps_static_world_chance(world):
    from campaign.world_campaign import FREE_SIDE, build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    result = campaign.perform(FREE_SIDE, "inspect")
    assert result["ok"] is True, result
    # У ``inspect`` в мире success_chance = 0.78; адаптер переносит его
    # в логистический ``base`` без наклона, поэтому шанс не меняется.
    assert result["chance"] == pytest.approx(0.78)
    assert isinstance(result["success"], bool)


def test_polity_factions_act_during_simulation(world):
    """Мир живёт сам, а свободный житель ждёт решений игрока."""
    from campaign.world_campaign import FREE_SIDE, build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    polity = campaign.faction("agora")
    assert polity is not None
    assert polity.actions, "у политии должны быть работы мира"
    assert campaign.rival_of("agora") == "veren"

    free_before = dict(campaign.player.action_uses)
    campaign.advance_simulation(86400 * 4, tick=True)

    acted = {
        side
        for side, faction in campaign.factions.items()
        if faction.action_uses and side != FREE_SIDE
    }
    assert acted, "политии должны действовать в симуляции"
    assert FREE_SIDE not in acted
    assert dict(campaign.player.action_uses) == free_before


def test_free_avatar_has_daily_action_budget(world):
    """Дневной бюджет свободного жителя живёт на общем CampaignActor."""
    from campaign.world_campaign import FREE_SIDE, build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    per_day = int(world.get("actions_per_day") or 3)
    assert campaign.avatar_actions_left() == per_day

    for _ in range(per_day):
        result = campaign.perform(FREE_SIDE, "inspect")
        assert result["ok"] is True, result
    assert campaign.avatar_actions_left() == 0

    blocked = campaign.perform(FREE_SIDE, "inspect")
    assert blocked["ok"] is False
    assert "исчерпаны" in blocked["reason"]
    options = campaign.action_options(FREE_SIDE)
    assert all(
        "исчерпаны" in item["reason"]
        for item in options
        if item["id"] == "inspect"
    )

    campaign.advance()
    assert campaign.faction(FREE_SIDE).dissolved is False
    assert campaign.avatar_actions_left() == per_day
    assert campaign.perform(FREE_SIDE, "inspect")["ok"] is True

    # Снимок хранит бюджет и день, поэтому загрузка не выдаёт лишние
    # действия.
    campaign.perform(FREE_SIDE, "inspect")
    restored = type(campaign)(campaign.data, seed=7)
    restored.load_snapshot(campaign.save_snapshot())
    assert restored.avatar_actions_left() == campaign.avatar_actions_left()


def test_adapter_exposes_world_scenes(world):
    from campaign.world_campaign import world_campaign_data

    start = _start(world)
    data = world_campaign_data(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    scenes = {item["id"]: item for item in data["scenes"]}
    assert len(scenes) == len(world["nodes"])
    street = scenes[start["node_id"]]
    assert street["name"]
    assert street["polity"]
    assert street["parent"] in scenes or street["parent"] == ""
    for scene in scenes.values():
        assert set(scene["children"]) <= set(scenes)
        assert scene["parent"] in scenes or scene["parent"] == ""


def test_campaign_scene_catalog_and_avatar_move(world):
    from campaign.world_campaign import build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    assert len(campaign.scene_catalog()) == len(world["nodes"])
    assert campaign.scene(start["node_id"])["id"] == start["node_id"]
    assert campaign.scene("missing") is None

    other = next(
        item["id"]
        for item in campaign.scene_catalog()
        if item["id"] != start["node_id"]
    )
    campaign.move_avatar(other)
    assert campaign.avatar.scene_id == other
    assert campaign.avatar_character().scene_id == other
    assert campaign.snapshot()["avatar"]["scene_id"] == other


def test_free_campaign_from_storyline_resolves_every_archetype(world):
    import json

    from campaign.world_campaign import free_campaign_from_storyline

    storyline = json.loads(
        (CONFIGS / "storylines" / "agora_campaign.json").read_text(
            encoding="utf-8"
        )
    )
    for archetype_id, entry in storyline["free_start"].items():
        campaign = free_campaign_from_storyline(
            storyline,
            world,
            profile=_profile(archetype_id=archetype_id),
        )
        assert campaign.avatar.scene_id == entry["node_id"], archetype_id
        assert campaign.avatar.office_id == entry["office_id"], archetype_id
        assert campaign.scene(entry["node_id"]) is not None


def test_adapter_builds_office_posts_without_holders(world):
    from campaign.world_campaign import FREE_SIDE, world_campaign_data

    start = _start(world)
    data = world_campaign_data(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    node_ids = {item["id"] for item in world["nodes"]}
    for faction in data["factions"]:
        posts = faction["posts"]
        assert posts, faction["side"]
        post_ids = [item["id"] for item in posts]
        assert len(post_ids) == len(set(post_ids)), faction["side"]
        organ_ids = {item["id"] for item in faction["organs"]}
        for post in posts:
            assert post["title"], (faction["side"], post["id"])
            assert post["office_id"]
            assert post["organ_id"] in node_ids
            assert post["organ_id"] in organ_ids, (
                faction["side"],
                post["id"],
            )

    free = next(
        item for item in data["factions"] if item["side"] == FREE_SIDE
    )
    start_post = next(
        item
        for item in free["posts"]
        if item["id"] == start["office_id"]
    )
    assert start_post["organ_id"] == start["node_id"]
    assert start_post["office_id"] == start["office_id"]


def test_free_avatar_occupies_start_post_and_can_move(world):
    from campaign.world_campaign import FREE_SIDE, build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    assert campaign.avatar_post()["id"] == start["office_id"]
    assert campaign.post(FREE_SIDE, start["office_id"])["title"]

    vacancies = {
        row["post_id"]
        for row in campaign.vacancy_board(FREE_SIDE)
    }
    assert start["office_id"] not in vacancies

    free_posts = campaign.faction(FREE_SIDE).record["posts"]
    other_id = next(
        item["id"]
        for item in free_posts
        if item["id"] != start["office_id"]
    )
    campaign.assign_avatar_office(other_id)
    assert campaign.avatar.office_id == other_id
    assert campaign.avatar_post()["id"] == other_id
    assert campaign.avatar_character().campaign_post_id == other_id

    vacancies = {
        row["post_id"]
        for row in campaign.vacancy_board(FREE_SIDE)
    }
    assert other_id not in vacancies
    assert start["office_id"] in vacancies
    assert campaign.snapshot()["avatar"]["office_id"] == other_id


def test_polity_posts_are_vacant_catalog(world):
    from campaign.world_campaign import build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    posts = campaign.faction("agora").record["posts"]
    assert posts
    post = posts[0]
    assert campaign.post("agora", post["id"])["title"] == post["title"]
    vacancies = {
        row["post_id"]
        for row in campaign.vacancy_board("agora")
    }
    # Привязки персонаж→должность в контенте нет, поэтому пост остаётся
    # вакансией, а не выдуманно занятым.
    assert post["id"] in vacancies


def test_free_avatar_resign_clears_post(world):
    from campaign.world_campaign import FREE_SIDE, build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    result = campaign.perform(FREE_SIDE, "resign")
    assert result["ok"] is True
    assert result["career"]["kind"] == "resign"
    assert result["career"]["from"] == start["office_id"]
    assert campaign.avatar.office_id == ""
    assert campaign.avatar_post() is None
    assert campaign.avatar_character().campaign_post_id == ""
    assert start["office_id"] in {
        row["post_id"] for row in campaign.vacancy_board(FREE_SIDE)
    }


def test_free_career_promotion_moves_to_higher_authority_post(world):
    from campaign.world_campaign import FREE_SIDE, build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    before = campaign.avatar_post()
    assert before["id"] == start["office_id"]
    outcome = campaign._apply_free_career("seek_promotion", FREE_SIDE)
    assert outcome["kind"] == "promotion"
    assert outcome["from"] == before["id"]
    after = campaign.avatar_post()
    assert after["id"] == outcome["to"]
    assert after["organ_id"] == before["organ_id"]
    assert after["authority"] > before["authority"]
    assert after["rank"] < before["rank"]
    vacancies = {
        row["post_id"] for row in campaign.vacancy_board(FREE_SIDE)
    }
    assert after["id"] not in vacancies
    assert before["id"] in vacancies
    assert campaign.avatar_character().campaign_post_id == after["id"]


def test_career_does_not_touch_polity_posts(world):
    from campaign.world_campaign import FREE_SIDE, build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    assert campaign._apply_free_career("seek_promotion", "agora") == {}
    assert campaign._apply_free_career("resign", "agora") == {}
    assert campaign.avatar.office_id == start["office_id"]
    assert campaign.avatar.office_id == start["office_id"]


def test_free_life_actions_without_cost_are_executable(world):
    from campaign.world_campaign import FREE_SIDE, build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    # Улица, учёба и ремесло не стоят активов, но должны собираться как
    # работа: иначе основной цикл свободной жизни недоступен.
    for action_id in ("perform", "study", "craft"):
        result = campaign.perform(FREE_SIDE, action_id)
        assert result["ok"] is True, (action_id, result.get("reason"))


def test_free_career_survives_snapshot(world):
    from campaign.world_campaign import FREE_SIDE, build_world_campaign

    start = _start(world)
    campaign = build_world_campaign(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    outcome = campaign._apply_free_career("seek_promotion", FREE_SIDE)
    target = outcome["to"]

    restored = type(campaign)(campaign.data, seed=7)
    restored.load_snapshot(campaign.save_snapshot())
    assert restored.avatar.office_id == target
    assert restored.avatar_post()["id"] == target
    assert restored.avatar_character().campaign_post_id == target
    assert target not in {
        row["post_id"] for row in restored.vacancy_board(FREE_SIDE)
    }


def test_scenes_keep_world_relations(world):
    from campaign.world_campaign import _scenes_from_world

    nodes = [dict(node) for node in world["nodes"]]
    source = nodes[0]["id"]
    nodes[0]["relations"] = {"agora_watch": 0.3}
    nodes[0]["relation_axes"] = {
        "agora_watch": {"affinity": 0.3, "trust": 0.2}
    }

    scenes = {scene["id"]: scene for scene in _scenes_from_world(nodes)}
    scene = scenes[source]
    assert scene["relations"] == {"agora_watch": 0.3}
    assert scene["relation_axes"]["agora_watch"]["trust"] == 0.2


def test_campaign_seeds_node_relations_into_shared_store(world):
    import copy

    from campaign.world_campaign import build_world_campaign

    config = copy.deepcopy(world)
    for node in config["nodes"]:
        if node["id"] == "agora_street":
            node["relations"] = {"agora_watch": 0.4}
            node["relation_axes"] = {
                "agora_watch": {"affinity": 0.4, "trust": 0.25}
            }
    start = _start(config)
    campaign = build_world_campaign(
        config,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )

    axes = campaign.relations.axes_for("agora_street", "agora_watch")
    assert axes["affinity"] == pytest.approx(0.4)
    assert axes["trust"] == pytest.approx(0.25)


def test_adapter_carries_items_and_limit(world):
    from campaign.world_campaign import world_campaign_data

    start = _start(world)
    data = world_campaign_data(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    assert len(data["items"]) == len(world["items"])
    assert {item["id"] for item in data["items"]} == {
        item["id"] for item in world["items"]
    }
    assert data["max_items"] == world.get("max_items", 6)


def test_adapter_carries_character_content_and_relations(world):
    from campaign.world_campaign import world_campaign_data

    start = _start(world)
    data = world_campaign_data(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    by_world_id = {
        item.get("world_id"): item
        for item in data["characters"]
        if item.get("world_id")
    }
    # Персонажи из ``world["characters"]`` и локальная публика сцен.
    assert "mira_svet" in by_world_id
    assert "street_piper" in by_world_id

    mira = by_world_id["mira_svet"]
    source = next(
        item for item in world["characters"] if item["id"] == "mira_svet"
    )
    assert mira["circle"] == source["circle"]
    assert mira["tags"] == source["tags"]
    assert mira["description"] == source["description"]
    assert mira["scene_id"] == source["node_id"]
    for axis in world["relation_axes"]:
        if axis in source:
            assert mira["relations"][axis] == pytest.approx(
                source[axis]
            )

    piper = by_world_id["street_piper"]
    scene_source = next(
        person
        for scene in world["scenes"]
        for person in scene.get("public") or ()
        if person["id"] == "street_piper"
    )
    assert piper["circle"] == scene_source["circle"]
    assert piper["scene_id"] == scene_source["node_id"]


def test_adapter_carries_world_relation_model(world):
    from campaign.world_campaign import world_campaign_data

    start = _start(world)
    data = world_campaign_data(
        world,
        profile=_profile(),
        node_id=start["node_id"],
        office_id=start["office_id"],
        seed=7,
    )
    model = data["scenario"]["relation_model"]
    assert set(model["axes"]) == set(world["relation_axes"])
    assert model["effect_weights"] == world["relation_effect_weights"]
