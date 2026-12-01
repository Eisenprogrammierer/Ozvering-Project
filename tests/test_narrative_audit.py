"""Аудит нарративного контента ловит разрывы с симуляцией."""

from __future__ import annotations

from campaign.narrative_audit import (
    audit_dispatch,
    audit_events,
    audit_story,
)
from systems.events import EventCatalog


def _codes(findings):
    return {item.code for item in findings}


def test_events_audit_flags_random_slots_and_missing_conditions():
    data = {
        "categories": {"life": {}},
        "events": [
            {
                "id": "birth",
                "category": "life",
                "templates": ["В {place} у {actor} родился {child}"],
            },
        ],
    }
    findings = audit_events(
        data,
        {"render_context": ["actor"], "interval_seconds": 43200},
    )
    codes = _codes(findings)

    assert "event.unconditional" in codes
    assert "event.repeats" in codes
    assert "event.random_slot" in codes
    assert not any(item.severity == "error" for item in findings)


def test_events_audit_rejects_unknown_slot():
    data = {
        "categories": {"x": {}},
        "events": [
            {
                "id": "x",
                "category": "x",
                "templates": ["{ghost} приходит"],
                "conditions": [{"kind": "alive"}],
            }
        ],
    }
    findings = audit_events(data, {"render_context": ["actor"]})

    assert any(
        item.code == "event.unknown_slot"
        and item.severity == "error"
        for item in findings
    )


def test_events_audit_flags_implicit_numeric_threshold_and_effects():
    data = {
        "categories": {"x": {}},
        "events": [
            {
                "id": "x",
                "category": "x",
                "templates": ["{actor}"],
                "conditions": [{"kind": "asset", "key": "legitimacy"}],
                "effects": {"force": -0.1},
                "cooldown": 12,
            }
        ],
    }
    findings = audit_events(data, {"render_context": ["actor"]})
    codes = _codes(findings)

    assert "event.implicit_threshold" in codes
    assert "event.effects_ignored" in codes
    assert "event.cooldown_units" in codes


def test_dispatch_audit_flags_unknown_post_asset_and_slot():
    data = {
        "dispatch": {
            "assets": ["supply"],
            "asset_labels": {},
            "source_by_asset": {"morale": ["ghost"]},
            "templates": {"neutral": ["{unknown_thing}"]},
        }
    }
    findings = audit_dispatch(data, posts={"intendant"})
    codes = _codes(findings)

    assert "dispatch.missing_label" in codes
    assert "dispatch.unknown_asset" in codes
    assert "dispatch.unknown_post" in codes
    assert "dispatch.unknown_slot" in codes


def test_story_audit_explains_derived_interval():
    findings = audit_story(
        {"interval_seconds": 0, "render_context": ["actor"]},
        default_interval=43200,
    )
    assert _codes(findings) == {"story.derived_interval"}


def test_event_cooldown_days_and_seconds_are_normalised():
    catalog = EventCatalog.from_data(
        {
            "categories": {"x": {}},
            "events": [
                {
                    "id": "days",
                    "category": "x",
                    "templates": ["x"],
                    "cooldown_days": 2,
                },
                {
                    "id": "seconds",
                    "category": "x",
                    "templates": ["y"],
                    "cooldown_seconds": 90,
                },
            ],
        }
    )
    assert catalog.event("days").cooldown == 2 * 86400
    assert catalog.event("seconds").cooldown == 90
