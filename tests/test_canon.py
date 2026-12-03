"""Канон перечислений живёт в одном месте и не расходится с модулями."""

from campaign import canon, identity, roles


def test_identity_and_roles_share_canonical_enums():
    assert identity.ENTITY_KINDS is canon.ENTITY_KINDS
    assert identity.SOCIAL_LAYERS is canon.SOCIAL_LAYERS
    assert identity.IDENTITY_SECTIONS is canon.IDENTITY_SECTIONS
    assert roles.ENTITY_KINDS is canon.ENTITY_KINDS
    assert roles.SOCIAL_LAYERS is canon.SOCIAL_LAYERS


def test_canonical_enums_have_unique_nonempty_values():
    for values in (
        canon.ENTITY_KINDS,
        canon.SOCIAL_LAYERS,
        canon.IDENTITY_SECTIONS,
    ):
        assert values
        assert len(values) == len(set(values))
        assert all(str(value).strip() for value in values)
