"""Канон перечислений живёт в одном месте и не расходится с модулями."""

import json
import pathlib

from campaign import canon, identity, roles
from campaign.world_support import (
    CHARACTER_CIRCLES,
    DOMAIN_SKILLS,
    SKILL_ORDER,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORLD_CONFIGS = ROOT / "configs" / "worlds"


def _worlds():
    for path in sorted(WORLD_CONFIGS.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            yield path, data


def test_identity_and_roles_share_canonical_enums():
    assert identity.ENTITY_KINDS is canon.ENTITY_KINDS
    assert identity.SOCIAL_LAYERS is canon.SOCIAL_LAYERS
    assert identity.IDENTITY_SECTIONS is canon.IDENTITY_SECTIONS
    assert roles.ENTITY_KINDS is canon.ENTITY_KINDS
    assert roles.SOCIAL_LAYERS is canon.SOCIAL_LAYERS


def test_world_support_reexports_canonical_skills_and_circles():
    assert CHARACTER_CIRCLES is canon.CHARACTER_CIRCLES
    assert SKILL_ORDER is canon.SKILL_ORDER
    assert DOMAIN_SKILLS is canon.DOMAIN_SKILLS


def test_canonical_enums_have_unique_nonempty_values():
    for values in (
        canon.ENTITY_KINDS,
        canon.SOCIAL_LAYERS,
        canon.IDENTITY_SECTIONS,
        canon.SKILL_ORDER,
    ):
        assert values
        assert len(values) == len(set(values))
        assert all(str(value).strip() for value in values)
    assert all(value.strip() for value in canon.CHARACTER_CIRCLES)


def test_domain_skills_reference_known_skills():
    known = set(SKILL_ORDER)
    for domain, skills in DOMAIN_SKILLS.items():
        assert domain
        assert skills
        assert set(skills) <= known


def test_bdi_needs_come_from_data_and_keep_canonical_names():
    """Состав потребностей задаёт конфиг BDI, код проверяет имена."""
    import bdi
    from organizations import needs

    config = bdi.load_bdi()
    assert set(config.needs) == set(bdi.NEEDS)
    assert set(needs.NEEDS) == set(bdi.NEEDS)
    assert set(needs.NEEDS_RU) == set(bdi.NEEDS)
    assert needs.NEEDS_RU == {
        key: definition.label for key, definition in config.needs.items()
    }


def test_world_configs_use_canonical_circles_and_skills():
    """Конфиги миров не расширяют канон навыков и кругов молча."""
    known_skills = set(SKILL_ORDER)
    known_circles = set(CHARACTER_CIRCLES)
    known_domains = set(DOMAIN_SKILLS)
    for path, data in _worlds():
        label = path.name
        assert set(data.get("skill_labels") or {}) <= known_skills, label
        for character in data.get("characters") or ():
            circle = character.get("circle", "acquaintance")
            assert circle in known_circles, (label, character.get("id"))
            assert set(character.get("skills") or {}) <= known_skills, (
                label,
                character.get("id"),
            )
        for action in data.get("character_actions") or ():
            assert set(action.get("circles") or ()) <= known_circles, (
                label,
                action.get("id"),
            )
        for domain in data.get("domains") or ():
            assert domain.get("id") in known_domains, (label, domain.get("id"))
