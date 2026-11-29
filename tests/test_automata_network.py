"""Экран сети автоматов и влияние на органы."""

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


def _preset(template_id="empire_campaign", seed=11):
    from campaign.preset import CampaignPresetGenerator
    from campaign.roles import RoleCatalog

    return CampaignPresetGenerator(
        catalog=RoleCatalog.load(ROOT / "configs" / "roles"),
        template_path=CAMPAIGNS / ("%s.json" % template_id),
    ).generate(seed=seed)


def test_network_screen_draws_graph_and_applies_interaction():
    from campaign.automata import AutomataCampaign
    from view.app import App
    from view.screens.automata_network import AutomataNetworkScreen

    preset = _preset()
    campaign = AutomataCampaign(preset, seed=11)
    app = App()
    app.storyline_interpreter = None
    app.campaign_preset = preset
    screen = AutomataNetworkScreen(app, campaign)
    surface = pygame.Surface((1280, 720))
    screen.draw(surface)

    assert screen.selected_organ_id
    assert screen.organ_rect(screen.selected_organ_id) is not None

    assert screen.select_faction("blue") is False
    assert screen.selected_faction_side == campaign.player_side
    assert screen._organ() is not None
    screen.select_faction("red")

    organ = campaign.player.organs[0]
    screen.select_organ(organ.id)
    option = next(
        item
        for item in screen._interaction_options()
        if item["enabled"]
    )
    before_turn = campaign.turn
    screen.select_interaction(option["id"])
    screen.apply_interaction()

    assert campaign.turn == before_turn
    slots = campaign.slot_state(campaign.player_side)
    assert slots["used"] == 1
    assert screen.last_result
    assert screen.last_result["ok"] is True
    assert screen.last_result["started"] is True
    assert screen.last_result["target_id"] == organ.id
    screen.draw(surface)
    app.quit()


def test_network_screen_selects_character_and_applies_character_action():
    from campaign.automata import AutomataCampaign
    from view.app import App
    from view.screens.automata_network import AutomataNetworkScreen

    preset = _preset()
    campaign = AutomataCampaign(preset, seed=11)
    app = App()
    app.storyline_interpreter = None
    screen = AutomataNetworkScreen(app, campaign)
    surface = pygame.Surface((1280, 720))

    mode_event = pygame.event.Event(
        pygame.MOUSEBUTTONDOWN,
        pos=screen._characters_tab_rect.center,
        button=1,
    )
    screen.handle_event(mode_event)
    assert screen.mode == "characters"
    character = screen._characters()[1]
    assert screen.select_character(character["id"]) is True
    option = next(
        item
        for item in screen._character_interaction_options()
        if item["enabled"] and item.get("target") != "organ"
    )
    screen.select_character_interaction(option["id"])
    before_turn = campaign.turn
    screen.apply_character_interaction()
    assert campaign.turn == before_turn
    assert screen.last_result
    assert screen.last_result["ok"] is True
    assert screen.last_result["started"] is True
    assert screen.last_result["target_id"] == character["id"]
    screen.draw(surface)
    app.quit()


def test_action_rows_do_not_fall_through_to_character_list():
    from campaign.automata import AutomataCampaign
    from view.app import App
    from view.screens.automata_network import AutomataNetworkScreen

    preset = _preset()
    campaign = AutomataCampaign(preset, seed=11)
    app = App()
    app.storyline_interpreter = None
    app.campaign_preset = preset
    screen = AutomataNetworkScreen(app, campaign)
    surface = pygame.Surface((1280, 720))
    screen.draw(surface)

    # «АВТОМАТЫ»: клик по строке команды не должен открывать персонал.
    assert screen.mode == "automata"
    automaton_rows = screen._interaction_rows()
    assert automaton_rows
    automaton_rect, automaton_option = automaton_rows[0]
    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=automaton_rect.center,
            button=1,
        )
    )
    assert screen.mode == "automata"
    assert (
        screen.selected_automaton_interaction_id
        == automaton_option["id"]
    )

    # «ВЛИЯНИЕ»: та же геометрия, но теперь выбирается усиление органа.
    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=screen._organs_tab_rect.center,
            button=1,
        )
    )
    assert screen.mode == "organs"
    organ_rows = screen._interaction_rows()
    reinforce_rect, reinforce = next(
        (rect, option)
        for rect, option in organ_rows
        if option["id"] == "reinforce"
    )
    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=reinforce_rect.center,
            button=1,
        )
    )
    assert screen.mode == "organs"
    assert screen.selected_interaction_id == reinforce["id"]
    app.quit()


def test_clicking_organ_from_characters_filters_its_personnel():
    """В «ПЕРСОНАЛЕ» клик по узлу показывает людей этого автомата."""
    from campaign.automata import AutomataCampaign
    from view.app import App
    from view.screens.automata_network import AutomataNetworkScreen

    preset = _preset()
    campaign = AutomataCampaign(preset, seed=11)
    app = App()
    app.storyline_interpreter = None
    app.campaign_preset = preset
    screen = AutomataNetworkScreen(app, campaign)
    surface = pygame.Surface((1280, 720))
    screen.draw(surface)

    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=screen._characters_tab_rect.center,
            button=1,
        )
    )
    assert screen.mode == "characters"

    organ = campaign.player.organs[0]
    rect = screen.organ_rect(organ.id)
    assert rect is not None
    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=rect.center,
            button=1,
        )
    )
    assert screen.mode == "characters"
    assert screen.selected_organ_id == organ.id
    assert all(
        str(item.get("organ_id") or "") == str(organ.id)
        for item in screen._characters()
    )

    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=screen._organs_tab_rect.center,
            button=1,
        )
    )
    assert screen.mode == "organs"
    option = next(
        item
        for item in screen._interaction_options()
        if item["id"] == "reinforce"
    )
    assert option["enabled"] is True
    screen.select_interaction("reinforce")
    screen.apply_current()
    assert screen.last_result is not None
    assert screen.last_result["ok"] is True
    assert screen.last_result["organ_id"] == organ.id
    screen.draw(surface)
    app.quit()


def test_automata_screen_selects_description_and_opens_network():
    from campaign.automata import AutomataCampaign
    from view.app import App
    from view.screens.automata_screen import AutomataScreen
    from view.screens.automata_network import AutomataNetworkScreen

    preset = _preset()
    campaign = AutomataCampaign(preset, seed=11)
    app = App()
    app.storyline_interpreter = None
    screen = AutomataScreen(app, campaign)
    action_id = campaign.available_actions(campaign.player_side)[0]
    screen.selected_action_id = action_id
    selected = screen._selected_option()
    assert selected is not None
    assert selected["action"]["description"]
    surface = pygame.Surface((1280, 720))
    screen.draw(surface)

    buttons = [
        screen._execute_rect(),
        screen._speed_up_rect(),
        screen._slow_down_rect(),
        screen._network_rect(),
        screen._codex_rect(),
        screen._finish_rect(),
    ]
    for index, first in enumerate(buttons):
        for second in buttons[index + 1 :]:
            assert not first.colliderect(second), (
                "кнопки нижней панели пересекаются: %s и %s"
                % (first, second)
            )

    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=screen._network_rect().center,
            button=1,
        )
    )
    assert isinstance(app.manager.current, AutomataNetworkScreen)
    app.manager.current.draw(surface)
    app.quit()


def test_speed_buttons_cancel_acceleration_without_going_below_one():
    from campaign.automata import AutomataCampaign
    from view.app import App
    from view.screens.automata_network import AutomataNetworkScreen

    campaign = AutomataCampaign(_preset(), seed=11)
    app = App()
    app.storyline_interpreter = None
    screen = AutomataNetworkScreen(app, campaign)
    surface = pygame.Surface((1280, 720))

    campaign.speed_up()
    campaign.speed_up()
    assert campaign.speed == 4
    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=screen._slow_down_rect.center,
            button=1,
        )
    )
    assert campaign.speed == 2
    assert "Ускорение отменено" in screen.message
    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=screen._slow_down_rect.center,
            button=1,
        )
    )
    assert campaign.speed == 1
    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=screen._slow_down_rect.center,
            button=1,
        )
    )
    assert campaign.speed == 1
    assert "Минимальная скорость" in screen.message
    screen.draw(surface)
    app.quit()


def test_personnel_tab_filters_by_organ_and_reports_empty():
    """«ПЕРСОНАЛ» показывает людей выбранного автомата или плашку."""
    from campaign.automata import AutomataCampaign
    from view.app import App
    from view.screens.automata_network import AutomataNetworkScreen

    preset = _preset()
    campaign = AutomataCampaign(preset, seed=11)
    app = App()
    app.storyline_interpreter = None
    app.campaign_preset = preset
    screen = AutomataNetworkScreen(app, campaign)
    surface = pygame.Surface((1280, 720))

    screen.mode = "characters"
    screen.select_organ("imperial_staff")
    staff = screen._characters()
    assert staff
    assert all(
        str(item.get("organ_id") or "") == "imperial_staff"
        for item in staff
    )

    screen.select_organ("panzerwaffe")
    assert screen._characters() == []
    assert screen.selected_character_id is None
    screen.draw(surface)  # плашка «Персонал недоступен» не падает
    app.quit()


def test_portrait_placeholder_is_square_and_cached():
    from view.ui.portraits import portrait_surface

    first = portrait_surface("characters/missing", "Иван Тестов", 32)
    second = portrait_surface("characters/missing", "Иван Тестов", 32)
    assert first.get_size() == (32, 32)
    assert first is second


def test_network_screen_transfers_character_to_chosen_organ():
    from campaign.automata import AutomataCampaign
    from view.app import App
    from view.screens.automata_network import AutomataNetworkScreen

    preset = _preset()
    campaign = AutomataCampaign(preset, seed=13)
    app = App()
    app.storyline_interpreter = None
    app.campaign_preset = preset
    screen = AutomataNetworkScreen(app, campaign)
    surface = pygame.Surface((1280, 720))
    screen.draw(surface)

    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=screen._characters_tab_rect.center,
            button=1,
        )
    )
    assert screen.mode == "characters"
    assert screen.select_character("char_red_002") is True

    option = next(
        item
        for item in screen._character_interaction_options()
        if item["id"] == "transfer"
    )
    assert option["target"] == "organ"
    screen.select_character_interaction("transfer")
    assert "орган-цель" in screen.message.lower()

    rect = screen.organ_rect("justice")
    assert rect is not None
    screen.handle_event(
        pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            pos=rect.center,
            button=1,
        )
    )
    assert screen.selected_transfer_organ_id == "justice"
    screen.apply_character_interaction()

    assert screen.last_result is not None
    assert screen.last_result["ok"] is True
    assert screen.last_result["started"] is True
    assert screen.last_result["to_organ_id"] == "justice"
    screen.draw(surface)

    campaign.advance_time(screen.last_result["duration"] + 1)
    character = campaign.faction("red").character("char_red_002")
    assert character.campaign_organ_id == "justice"
    assert character.campaign_post_id == ""
    assert any(
        item["post_id"] == "chief_of_staff"
        for item in campaign.vacancy_board("red")
    )
    app.quit()
