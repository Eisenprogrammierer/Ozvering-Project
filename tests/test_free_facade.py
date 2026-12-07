"""Фасад свободного режима: привычный API поверх кампании.

Тесты сверяют статический срез с production-``WorldEngine``, а состояние
проверяют на самой кампании: день, бюджет, работы, посты и снимок.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs"
WORLDS = CONFIGS / "worlds"
STORYLINES = CONFIGS / "storylines"

NODE_ID = "agora_street"
OFFICE_ID = "street_musician"


@pytest.fixture
def world():
    from campaign.world import load_world

    return load_world(WORLDS / "agora_world.json")


@pytest.fixture
def storyline():
    return json.loads(
        (STORYLINES / "agora_campaign.json").read_text(encoding="utf-8")
    )


def _profile(archetype_id="street_musician", name="Лира"):
    return {
        "name": name,
        "archetype_id": archetype_id,
        "summary": "Торговый дом · Свобода",
        "traits": ["Творчество"],
    }


def _facade(world, **kwargs):
    from campaign.free_facade import FreeWorldFacade

    options = {
        "profile": _profile(),
        "node_id": NODE_ID,
        "office_id": OFFICE_ID,
        "seed": 7,
    }
    options.update(kwargs)
    return FreeWorldFacade(world, **options)


def _engine(world, node_id=NODE_ID, office_id=OFFICE_ID):
    from campaign.world import WorldEngine

    return WorldEngine(
        world,
        profile=_profile(),
        node_id=node_id,
        office_id=office_id,
        seed=7,
    )


def test_facade_static_surface_matches_world_engine(world):
    facade = _facade(copy.deepcopy(world))
    engine = _engine(copy.deepcopy(world))

    assert facade.day == engine.day == 1
    assert facade.attached is True and engine.attached is True
    assert facade.player_node_id == engine.player_node_id == NODE_ID
    assert facade.player_office_id == engine.player_office_id == OFFICE_ID
    assert facade.actions_per_day == engine.actions_per_day
    assert facade.actions_left == engine.actions_left
    assert facade.seconds_per_day == engine.seconds_per_day
    assert facade.max_offline_days == engine.max_offline_days
    assert facade.time_speeds == engine.time_speeds
    assert facade.node_order == engine.node_order
    assert [node["id"] for node in facade.sorted_nodes()] == [
        node["id"] for node in engine.sorted_nodes()
    ]
    assert set(facade.nodes) == set(engine.nodes)
    assert set(facade.actions) == set(engine.actions)
    assert facade.node(NODE_ID)["name"] == engine.node(NODE_ID)["name"]


def test_facade_office_and_posts(world):
    facade = _facade(world)

    office = facade.player_office()
    assert office["id"] == OFFICE_ID
    assert office["node_id"] == NODE_ID
    assert office["node_name"] == "Улица Агоры"
    assert office["domain_label"] == "Статус"
    assert office["level_label"] == "Дом"
    assert 0.0 <= office["authority"] <= 1.0
    assert facade.player_post()["id"] == OFFICE_ID
    vacancies = {row["post_id"] for row in facade.vacancies()}
    assert OFFICE_ID not in vacancies
    assert vacancies


def test_facade_execute_spends_budget_and_end_day_restores(world):
    facade = _facade(world)
    before = facade.actions_left
    day = facade.day

    result = facade.execute("perform")
    assert result["ok"] is True
    assert result["outcome"] in ("success", "failure")
    assert result["text"]
    assert facade.actions_left == before - 1

    ended = facade.end_day()
    assert ended["ok"] is True
    assert facade.day == day + 1
    assert facade.actions_left == facade.actions_per_day


def test_facade_blocks_action_beyond_daily_budget(world):
    facade = _facade(world)
    for action_id in ("perform", "study", "craft"):
        assert facade.execute(action_id)["ok"] is True
    assert facade.actions_left == 0

    blocked = facade.execute("inspect")
    assert blocked["ok"] is False
    assert "исчерпан" in blocked["reason"]


def test_facade_preview_uses_content_chance(world):
    facade = _facade(world)
    content = facade.actions["perform"]

    preview = facade.preview("perform")
    assert preview["enabled"] is True
    assert preview["target_label"] == "Улица Агоры"
    assert preview["success_chance"] == pytest.approx(
        content["success"]["chance"]
    )
    assert preview["success_text"] == content["success"]["text"]
    assert preview["failure_chance"] == pytest.approx(
        1.0 - content["success"]["chance"]
    )
    assert preview["success_effects_map"] == content["success"]["effects"]


def test_facade_career_resign_and_promotion(world):
    facade = _facade(world)

    resigned = facade.execute("resign")
    assert resigned["ok"] is True
    assert resigned["career"]["kind"] == "resign"
    assert facade.attached is False
    assert facade.player_office()["id"] == ""
    assert OFFICE_ID in {row["post_id"] for row in facade.vacancies()}

    promoted = _facade(world)
    outcome = promoted.campaign._apply_free_career(
        "seek_promotion", promoted.campaign.player_side
    )
    assert outcome["kind"] == "promotion"
    assert promoted.player_office()["id"] == outcome["to"]
    assert promoted.player_office()["authority"] > 0.08


def test_facade_scenes_and_move(world):
    facade = _facade(world)
    target = next(
        node_id for node_id in facade.node_order if node_id != NODE_ID
    )

    assert facade.current_scene()["id"] == NODE_ID
    facade.move_to(target)
    assert facade.player_node_id == target
    assert facade.current_scene()["id"] == target
    assert facade.move_to("missing") is None
    assert facade.player_node_id == target


def test_facade_organization_categories_match_engine(world):
    facade = _facade(
        copy.deepcopy(world),
        node_id="agora_government",
        office_id="state_secretary",
    )
    engine = _engine(
        copy.deepcopy(world),
        node_id="agora_government",
        office_id="state_secretary",
    )

    for node_id in facade.node_order:
        assert facade.organization_category(node_id) == (
            engine.organization_category(node_id)
        ), node_id

    assert facade.organization_category("agora_watch") == "allied"
    assert facade.organization_category("agora_government") == "allied"
    groups = facade.organization_groups()
    assert set(groups) == {"allied", "hostile", "neutral"}
    assert "agora_watch" in {node["id"] for node in groups["allied"]}
    assert "agora_watch" not in {
        node["id"] for node in groups["neutral"]
    }


def test_facade_relations_drive_organization_verdicts(world):
    from campaign.free_facade import FreeWorldFacade

    facade = _facade(world)
    facade.campaign.relations.set(
        NODE_ID, "agora_watch", {"affinity": 0.5}
    )
    facade.campaign.relations.set(
        NODE_ID, "veren_crown", {"affinity": -0.5}
    )

    assert facade.relation(NODE_ID, "agora_watch") == pytest.approx(0.5)
    assert facade.organization_category("agora_watch") == "allied"
    assert facade.organization_category("veren_crown") == "hostile"
    assert facade.node_depth("agora_watch") > 0
    assert facade.node_path("agora_watch")[0]["id"] == "agora_government"

    restored = FreeWorldFacade(
        world,
        profile=_profile(),
        node_id=NODE_ID,
        office_id=OFFICE_ID,
        seed=7,
        snapshot=facade.to_dict(),
    )
    assert restored.relation(NODE_ID, "agora_watch") == pytest.approx(0.5)
    assert restored.organization_category("veren_crown") == "hostile"


def test_facade_from_storyline_resolves_archetypes(world, storyline):
    from campaign.free_facade import FreeWorldFacade

    for archetype_id, entry in storyline["free_start"].items():
        facade = FreeWorldFacade.from_storyline(
            storyline,
            world,
            profile=_profile(archetype_id=archetype_id),
        )
        assert facade.player_node_id == entry["node_id"]
        assert facade.player_office_id == entry["office_id"]
        assert facade.player_post()["title"]


def test_facade_snapshot_roundtrip_keeps_day_budget_and_post(world):
    from campaign.free_facade import FreeWorldFacade

    facade = _facade(world)
    facade.execute("perform")
    facade.end_day()
    post = facade.player_office()["id"]

    restored = FreeWorldFacade(
        world,
        profile=_profile(),
        node_id=NODE_ID,
        office_id=OFFICE_ID,
        seed=7,
        snapshot=facade.to_dict(),
    )
    assert restored.day == facade.day
    assert restored.actions_left == facade.actions_left
    assert restored.player_node_id == facade.player_node_id
    assert restored.player_office()["id"] == post
    assert restored.player_post()["id"] == post


def test_facade_items_match_engine_on_available_posts(world):
    for node_id, office_id in (
        (NODE_ID, OFFICE_ID),
        ("agora_government", "state_secretary"),
    ):
        facade = _facade(
            copy.deepcopy(world), node_id=node_id, office_id=office_id
        )
        engine = _engine(
            copy.deepcopy(world), node_id=node_id, office_id=office_id
        )
        assert facade.attached is engine.attached is True
        assert [item["id"] for item in facade.player_items()] == [
            item["id"] for item in engine.player_items()
        ]


def test_facade_items_follow_scene_and_profile(world):
    facade = _facade(world)
    ids = {item["id"] for item in facade.player_items()}
    assert "street_lute" in ids
    assert "charter_draft" not in ids

    # Домен сцены важнее навыка: в правительстве хартия доступна и так.
    facade.move_to("agora_government")
    assert "charter_draft" in {
        item["id"] for item in facade.player_items()
    }

    # А на улице — только по навыку из профиля.
    skilled = _facade(
        world,
        profile={
            "name": "Лира",
            "skills": {"administration": 0.5},
        },
    )
    assert "charter_draft" in {
        item["id"] for item in skilled.player_items()
    }


def test_facade_item_grants_survive_snapshot_and_consumption(world):
    from campaign.free_facade import FreeWorldFacade

    facade = _facade(world)
    assert facade.grant_item("charter_draft") is True
    assert facade.grant_item("missing") is False
    assert "charter_draft" in {
        item["id"] for item in facade.player_items()
    }

    assert facade.consume_item("charter_draft") is True
    assert "charter_draft" not in {
        item["id"] for item in facade.player_items()
    }
    assert facade.consume_item("charter_draft") is False

    restored = FreeWorldFacade(
        world,
        profile=_profile(),
        node_id=NODE_ID,
        office_id=OFFICE_ID,
        seed=7,
        snapshot=facade.to_dict(),
    )
    assert "charter_draft" not in {
        item["id"] for item in restored.player_items()
    }
    assert "charter_draft" in restored.campaign.avatar_actor.consumed_items

    assert restored.grant_item("charter_draft") is True
    assert "charter_draft" in {
        item["id"] for item in restored.player_items()
    }


def test_facade_journal_uses_campaign_events(world):
    facade = _facade(world)
    assert facade.log_view(limit=5) == []

    result = facade.execute("perform")
    entries = facade.log_view(limit=5)
    assert entries[-1]["kind"] == "work"
    assert entries[-1]["day"] == facade.day
    assert entries[-1]["text"] == result["text"]

    facade.end_day()
    entries = facade.log_view(limit=5)
    assert entries[-1]["kind"] == "day"
    assert entries[-1]["day"] == facade.day
    assert "Мир сделал ход" in entries[-1]["text"]
    assert facade.log_summary()
    assert facade.log_digest()["total"] >= 2
    assert facade.log_stats()["total"] >= 2
    assert facade.critical_pause_reason() == ""


def test_facade_characters_match_engine(world):
    facade = _facade(copy.deepcopy(world))
    engine = _engine(copy.deepcopy(world))

    assert set(facade.characters) == set(engine.characters)
    assert list(facade.characters) == list(engine.characters)
    for character_id in engine.characters:
        expected = engine.character(character_id)
        actual = facade.character(character_id)
        assert actual is not None, character_id
        for key in (
            "id",
            "name",
            "circle",
            "node_id",
            "role",
            "description",
            "tags",
            "alive",
        ):
            assert actual[key] == expected[key], (character_id, key)
        assert facade.character_circle_label(actual["circle"]) == (
            engine.character_circle_label(expected["circle"])
        )
        assert actual["portrait"] == "characters/%s" % character_id
        for axis in engine.relation_axis_ids:
            assert actual[axis] == pytest.approx(expected[axis]), (
                character_id,
                axis,
            )


def test_facade_characters_by_circle_match_engine(world):
    facade = _facade(copy.deepcopy(world))
    engine = _engine(copy.deepcopy(world))

    for circle in ("close", "companion", "acquaintance"):
        assert {
            item["id"] for item in facade.characters_by_circle(circle)
        } == {
            item["id"] for item in engine.characters_by_circle(circle)
        }
        assert [
            item["id"] for item in facade.characters_by_circle(circle)
        ] == [
            item["id"] for item in engine.characters_by_circle(circle)
        ]


def test_facade_character_relations_share_one_store(world):
    facade = _facade(world)
    relations = facade.character_relations("mira_svet")

    assert relations["character_to_player"]["affinity"] == pytest.approx(
        facade.character("mira_svet")["affinity"]
    )
    assert relations["player_to_character"]["affinity"] == pytest.approx(
        facade.player_relation("mira_svet")
    )


def test_facade_character_options_match_engine(world):
    facade = _facade(copy.deepcopy(world))
    engine = _engine(copy.deepcopy(world))

    for character_id in ("mira_svet", "street_piper", "temple_keeper"):
        expected = {
            item["id"]: item
            for item in engine.character_action_options(character_id)
        }
        actual = {
            item["id"]: item
            for item in facade.character_action_options(character_id)
        }
        assert set(actual) == set(expected), character_id
        for action_id, item in expected.items():
            assert actual[action_id]["enabled"] is item["enabled"], (
                character_id,
                action_id,
            )
            assert actual[action_id]["chance"] == pytest.approx(
                item["chance"]
            ), (character_id, action_id)


def test_facade_character_preview_matches_content(world):
    facade = _facade(world)
    content = facade.character_actions["heart_to_heart"]

    preview = facade.character_preview("heart_to_heart", "mira_svet")
    assert preview["enabled"] is True
    assert preview["target_label"] == "Мира Свет"
    assert preview["success_text"] == content["success"]["text"]
    assert preview["failure_text"] == content["failure"]["text"]
    assert preview["success_effects_map"] == content["success"]["effects"]
    assert preview["failure_effects_map"] == content["failure"]["effects"]


def test_facade_character_execution_matches_engine(world, tmp_path):
    from campaign.handlers import HandlerRegistry

    facade = _facade(copy.deepcopy(world))
    engine = _engine(copy.deepcopy(world))
    # Разговоры в ``agora`` описаны ветками действий, а обработчики
    # ``world.json`` их дублируют. Тестовые фикстуры подменяют каталог
    # обработчиков урезанными правилами, поэтому сверяем механику с
    # откатом на ветки — тем же путём, что и в production.
    engine.world_handlers = HandlerRegistry(tmp_path / "handlers")

    for action_id, character_id in (
        ("heart_to_heart", "mira_svet"),
        ("offer_help", "mira_svet"),
        ("ask_favor", "temple_keeper"),
    ):
        expected = engine.execute_character_action(action_id, character_id)
        actual = facade.execute_character_action(action_id, character_id)
        assert actual["ok"] is expected["ok"]
        if not expected["ok"]:
            continue
        for key in ("outcome", "chance", "roll", "text", "day"):
            assert actual[key] == pytest.approx(expected[key]), (
                action_id,
                key,
            )
        assert actual["changes"] == [
            (label, pytest.approx(amount))
            for label, amount in expected["changes"]
        ]

    for character_id in engine.characters:
        expected = engine.character(character_id)
        actual = facade.character(character_id)
        for axis in engine.relation_axis_ids:
            assert actual[axis] == pytest.approx(expected[axis]), (
                character_id,
                axis,
            )
    assert facade.player_resources == pytest.approx(engine.player_resources)


def test_facade_character_snapshot_keeps_history_and_resources(world):
    from campaign.free_facade import FreeWorldFacade

    facade = _facade(world)
    facade.execute_character_action("heart_to_heart", "mira_svet")
    before = facade.character("mira_svet")["affinity"]
    resources = facade.player_resources

    restored = FreeWorldFacade(
        copy.deepcopy(world),
        profile=_profile(),
        node_id=NODE_ID,
        office_id=OFFICE_ID,
        seed=7,
        snapshot=facade.to_dict(),
    )
    assert restored.character("mira_svet")["affinity"] == pytest.approx(
        before
    )
    assert restored.player_resources == pytest.approx(resources)
    actor = restored.campaign.avatar_actor
    assert actor.character_action_count == 1
    assert restored.log_view(limit=1)[-1]["kind"] == "success"
