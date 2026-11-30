"""Приказы в диалоге: свободная фраза доходит до работы кампании."""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
ACTIONS = ROOT / "configs" / "dialogue" / "actions.json"
LORE = ROOT / "configs" / "campaigns" / "base" / "lore_factions.json"
TEMPLATE = ROOT / "configs" / "campaigns" / "empire_campaign.json"


def _actions():
    return json.loads(ACTIONS.read_text(encoding="utf-8"))


def _lore():
    return json.loads(LORE.read_text(encoding="utf-8"))


def _bridge(side):
    from campaign.dialogue.bridge import ActionBridge

    return ActionBridge(
        SimpleNamespace(actions=_actions()), campaign=object(), side=side
    )


@pytest.mark.parametrize(
    "side,text,expected",
    (
        ("red", "Начать наступление на республику", "panzer_breakthrough"),
        ("red", "Атакуй Республику", "panzer_breakthrough"),
        ("blue", "Начать наступление на империю", "tank_raid"),
        ("green", "Начать наступление", "knights_patrol"),
        ("amber", "Начать наступление", "mercenary_contract"),
        ("red", "Укрепи гарнизон", "garrison_network"),
        ("blue", "Проведи мобилизацию", "general_mobilization"),
        ("red", "Разверни госпитали", "field_medicine"),
        ("red", "Проведи показательную бомбардировку", "terror_bombing"),
        ("red", "Осади узел", "siege_operation"),
        ("blue", "Нанеси точный удар", "precision_strike"),
        ("blue", "Опубликуй утечку", "cyber_leak"),
        ("blue", "Созови суд по правам человека", "human_rights_court"),
        ("blue", "Проведи конституционную реформу", "constitutional_reform"),
        ("blue", "Предложи переговоры", "negotiation_offer"),
        ("green", "Проведи обряд Земли", "earth_ritual"),
        ("green", "Расскажи о мученике", "martyr_narrative"),
        ("green", "Запусти подпольную типографию", "underground_printing"),
        ("green", "Собери катакомбный архив", "catacomb_archive"),
        ("amber", "Объяви эмбарго", "embargo"),
        ("amber", "Дай кредит", "credit_offer"),
        ("blue", "Проведи парламентские слушания", "parliament_debate"),
        ("amber", "Купи чиновника", "bribe_official"),
        ("amber", "Запусти страховку", "insurance_scheme"),
        ("amber", "Собери складские резервы", "warehouse_reserves"),
        ("amber", "Наложи санкции на канал", "close_channel"),
    ),
)
def test_order_phrase_maps_to_side_action(side, text, expected):
    sem = _bridge(side).match_order(text)
    assert sem == {"kind": "order", "action": expected}


@pytest.mark.parametrize(
    "text",
    (
        "Что ты думаешь о Республике?",
        "С кем ты воюешь?",
        "Расскажи о наступлении",
    ),
)
def test_question_is_not_an_order(text):
    assert _bridge("red").match_order(text) is None


def test_unmatched_order_is_recognised_as_order():
    bridge = _bridge("red")
    assert bridge.match_order("Начни что-нибудь непонятное") is None
    assert bridge.looks_like_order("Начни что-нибудь непонятное") is True
    assert bridge.looks_like_order("Что ты думаешь о Республике?") is False


def test_every_order_action_exists_for_its_side():
    lore = _lore()
    by_side = {
        side: {str(item.get("id")) for item in faction.get("actions") or ()}
        for side, faction in lore["factions"].items()
    }
    for order in _actions().get("orders") or ():
        for side, action_id in (order.get("actions") or {}).items():
            assert action_id in by_side[side], (
                "приказ %s: %s не существует у %s"
                % (order.get("id"), action_id, side)
            )


def test_every_action_is_reachable_from_dialogue():
    lore = _lore()
    actions = _actions()
    direct = {
        str(item.get("id"))
        for item in actions.get("actions") or ()
        if isinstance(item, dict)
    }
    ordered = {
        str(action_id)
        for order in actions.get("orders") or ()
        for action_id in (order.get("actions") or {}).values()
        if action_id
    }
    missing = [
        "%s:%s" % (side, item.get("id"))
        for side, faction in lore["factions"].items()
        for item in faction.get("actions") or ()
        if item.get("id") not in direct | ordered
    ]
    assert missing == []


def test_order_lint_rejects_action_missing_for_side():
    from types import SimpleNamespace

    from campaign.dialogue.lint_mid import _order_map_problems

    catalog = SimpleNamespace(
        actions={
            "orders": [
                {
                    "id": "bad",
                    "phrases": ["начни"],
                    "actions": {"red": "no_such_action"},
                }
            ],
            "order_words": ["начни"],
        }
    )
    problems = _order_map_problems(catalog)
    assert any("no_such_action" in item for item in problems)


def _chat_screen(turns=3):
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pytest.importorskip("pygame")
    from campaign.automata import AutomataCampaign
    from campaign.preset import CampaignPresetGenerator
    from campaign.roles import RoleCatalog
    from view.app import App
    from view.screens.dialogue_chat import DialogueChatScreen

    generator = CampaignPresetGenerator(
        catalog=RoleCatalog.load(ROOT / "configs" / "roles"),
        template_path=TEMPLATE,
    )
    app = App()
    campaign = AutomataCampaign(generator.generate(seed=13), seed=13)
    app.automata_campaign = campaign
    for _ in range(turns):
        campaign.advance()
    return DialogueChatScreen(app, side="red")


def _send(screen, text):
    screen.input_text = text
    screen._send()
    return screen._history()[-1]


def test_chat_executes_natural_order():
    screen = _chat_screen()
    entry = _send(screen, "Начать наступление на республику")
    assert entry["kind"] == "action"
    assert "Приказ исполнен" in entry["text"]
    assert "Прорвать фронт" in entry["text"]


def test_chat_unknown_order_lists_available_orders():
    screen = _chat_screen()
    entry = _send(screen, "Начни что-нибудь непонятное")
    assert entry["kind"] == "unknown"
    assert "приказ" in entry["text"].casefold()
    assert "можно отдать" in entry["text"].casefold()


def test_chat_question_stays_a_question():
    screen = _chat_screen()
    entry = _send(screen, "Что ты думаешь о Республике?")
    assert entry["kind"] != "action"
    assert "Не вышло" not in entry["text"]
    assert "Республик" in entry["text"]
