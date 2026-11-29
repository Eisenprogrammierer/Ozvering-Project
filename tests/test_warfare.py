import json
import random

import character_traits as CT
import warfare_support as S
import warfare as W


INTENT_FOR_NEED = {
    "hunger": "rest",
    "thirst": "rest",
    "fatigue": "rest",
    "health": "rest",
    "fear": "hold",
    "anxiety": "hold",
    "loneliness": "hold",
    "reproduction": "fire",
    "knowledge": "fire",
    "creativity": "fire",
    "boredom": "fire",
    "status": "assault",
    "spirituality": "assault",
    "skill": "fire",
    "love": "hold",
    "friendship": "hold",
}

#: Ожидаемая BDI-суть намерения при нейтральных чертах и одной
#: предельно запущенной потребности.
ESSENCE_FOR_NEED = {
    "hunger": "eat",
    "thirst": "drink",
    "fatigue": "rest",
    "health": "rest",
    "fear": "defend",
    "anxiety": "defend",
    "loneliness": "defend",
    "reproduction": "reproduce",
    "knowledge": "learn",
    "creativity": "create",
    "boredom": "entertain",
    "status": "seek_status",
    "spirituality": "seek_meaning",
    "skill": "practice",
    "love": "court",
    "friendship": "befriend",
}


def _char(name, side="red", seed=0, archetype="rifleman"):
    return W.Character(name, side, seed=seed, archetype=archetype)


def _det(name, side="red", n=3, seed=0, archetype="rifleman", **kwargs):
    chars = [_char(f"{name}-{i}", side, seed + i, archetype) for i in range(n)]
    return W.Detachment(name, side, chars, **kwargs)


def test_sixteen_needs_exactly():
    assert len(W.NEEDS) == 16
    assert len(set(W.NEEDS)) == 16
    assert set(W.NEEDS) == {
        "hunger",
        "thirst",
        "fatigue",
        "health",
        "fear",
        "anxiety",
        "loneliness",
        "reproduction",
        "knowledge",
        "creativity",
        "boredom",
        "status",
        "spirituality",
        "skill",
        "love",
        "friendship",
    }
    assert set(W.NEEDS_RU) == set(W.NEEDS)


def test_character_has_bdi_and_needs_outside_canonical_state():
    c = _char("bdi", seed=5, archetype="veteran")

    assert isinstance(c.beliefs, list)
    assert set(c.needs) == set(W.NEEDS)
    intent = c.deliberate()
    assert isinstance(intent, W.Intention)
    assert intent.essence in c.bdi.config.essences
    assert intent.target
    assert c.intentions and c.intentions[-1] is intent
    assert set(c.desires) == set(W.NEEDS)

    assert "needs" not in c.state
    assert set(c.state) >= {"force", "energy_pool", "rest_units"}


def test_character_beliefs_are_triplets_and_intentions_are_duplets():
    c = _char("bdi-shapes", seed=2)

    belief = c.believe("bdi-shapes", "trusts", "Соратник")
    assert (belief.subject, belief.predicate, belief.object) == (
        "bdi-shapes",
        "trusts",
        "Соратник",
    )
    assert belief.as_dict() == {
        "subject": "bdi-shapes",
        "predicate": "trusts",
        "object": "Соратник",
        "value": 1.0,
        "confidence": 1.0,
        "source": "",
    }
    assert c.beliefs == [belief]

    intention = c.intend("Соратник", "befriend")
    assert intention.target == "Соратник"
    assert intention.essence == "befriend"
    assert intention.as_dict() == {
        "target": "Соратник",
        "essence": "befriend",
    }
    assert c.intentions[-1] is intention

    removed = c.forget("bdi-shapes", "trusts", "Соратник")
    assert len(removed) == 1
    assert removed[0].as_dict() == belief.as_dict()
    assert c.beliefs == []


def test_personality_seed_is_reproducible_and_mutable_by_archetype():
    a = W.Personality.from_seed(seed=42, archetype="rifleman")
    b = W.Personality.from_seed(seed=42, archetype="rifleman")
    assert a.as_dict() == b.as_dict()
    c = W.Personality.from_seed(seed=42, archetype="commissar")
    assert c["discipline"] >= a["discipline"]
    assert all(0.0 <= v <= 1.0 for v in c.as_dict().values())
    assert set(a.as_dict()) == set(W.TRAITS)


def test_traits_are_loaded_from_data_not_hardcoded():
    model = CT.load_traits()

    assert W.TRAIT_MODEL is model
    assert W.TRAITS == model.trait_names
    assert len(W.TRAITS) == 12
    assert W.TRAITS_RU == {
        key: definition.label.lower()
        for key, definition in model.traits.items()
    }
    assert set(model.archetypes) >= {
        "rifleman",
        "veteran",
        "conscript",
        "commissar",
        "chaplain",
        "medic",
        "scout",
        "machinegunner",
        "citizen",
    }
    for key in W.TRAITS:
        definition = model.definition(key)
        assert definition.label
        assert definition.summary
        assert 0.0 <= definition.base <= 1.0

    veteran = W.Personality.from_seed(seed=42, archetype="veteran")
    rifleman = W.Personality.from_seed(seed=42, archetype="rifleman")
    assert veteran.as_dict() == model.roll(seed=42, archetype="veteran")
    assert veteran["courage"] > rifleman["courage"]


def test_all_sixteen_needs_have_data_driven_intent_mapping():
    model = CT.load_traits()
    mapping = model.intent["need_intents"]

    assert set(mapping) == set(W.NEEDS)
    neutral = {name: 0.5 for name in W.TRAITS}
    for need, expected in INTENT_FOR_NEED.items():
        assert mapping[need], (
            "потребность %s не ведёт ни к одному действию" % need
        )
        kind, scores = model.choose_intent({need: 1.0}, neutral)
        assert kind == expected, "%s -> %s" % (need, kind)
        assert scores[expected] > 0.0


def test_character_deliberates_from_each_of_sixteen_needs():
    c = _char("needs", seed=0)
    c.personality.values = {name: 0.5 for name in W.TRAITS}

    for need, expected in ESSENCE_FOR_NEED.items():
        c.needs = {name: 0.0 for name in W.NEEDS}
        c.needs[need] = 1.0
        intent = c.deliberate()
        assert intent.essence == expected, "%s -> %s" % (
            need,
            intent.essence,
        )
        assert intent.target == need
        assert intent.need == need


def test_trait_values_change_intent_scores_and_need_growth():
    model = CT.load_traits()
    low = {name: 0.5 for name in W.TRAITS}
    high = dict(low)
    low["courage"] = 0.0
    high["courage"] = 1.0

    low_scores = model.intention_scores({"fear": 0.8}, low)
    high_scores = model.intention_scores({"fear": 0.8}, high)
    assert high_scores["assault"] > low_scores["assault"]
    assert high_scores["retreat"] < low_scores["retreat"]

    high["endurance"] = 1.0
    low["endurance"] = 0.0
    assert model.growth_factor("fatigue", high) < model.growth_factor(
        "fatigue", low
    )
    assert model.growth_factor("fear", high) < model.growth_factor(
        "fear", low
    )


def test_same_needs_with_different_traits_choose_different_actions():
    needs = {name: 0.0 for name in W.NEEDS}
    needs.update({"fear": 0.5, "status": 0.4})

    brave = _char("brave", seed=1)
    brave.personality.values = {
        name: 0.5 for name in W.TRAITS
    }
    brave.personality.values.update(
        {
            "courage": 1.0,
            "aggression": 0.9,
            "discipline": 0.3,
            "empathy": 0.1,
            "fanaticism": 0.4,
        }
    )
    brave.needs = dict(needs)

    cautious = _char("cautious", side="blue", seed=1)
    cautious.personality.values = {
        name: 0.5 for name in W.TRAITS
    }
    cautious.personality.values.update(
        {
            "courage": 0.0,
            "aggression": 0.1,
            "discipline": 0.95,
            "empathy": 0.9,
            "loyalty": 0.9,
            "endurance": 0.9,
        }
    )
    cautious.needs = dict(needs)

    assert brave.deliberate().essence == "attack"
    assert cautious.deliberate().essence == "defend"


def test_character_force_death_not_health_threshold():
    c = _char("doomed", seed=3)
    c.needs["health"] = 0.999
    c.tick_needs(seconds=1800, rng=random.Random(0))
    assert not c.dead
    assert not c.is_dead

    c.force = 0.0
    c.tick_needs(seconds=1800, rng=random.Random(0))
    assert c.dead
    assert c.is_dead

    assert c.satisfy({"health": 0.5}) == {}
    assert c.is_dead


def test_trait_data_can_change_behavior_without_code(tmp_path):
    data = json.loads(
        CT.default_traits_path().read_text(encoding="utf-8")
    )
    data["traits"]["courage"]["need_growth"]["fear"]["scale"] = -2.0
    data["traits"]["courage"]["intent_bias"]["retreat"]["scale"] = 0.0
    path = tmp_path / "traits.json"
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    model = CT.load_traits(path, use_cache=False)
    low = {name: 0.5 for name in W.TRAITS}
    high = dict(low)
    low["courage"] = 0.0
    high["courage"] = 1.0

    assert model.growth_factor("fear", high) < model.growth_factor(
        "fear", low
    )
    low_scores = model.intention_scores({"fear": 0.8}, low)
    high_scores = model.intention_scores({"fear": 0.8}, high)
    assert low_scores["retreat"] == high_scores["retreat"]


def test_detachment_trait_aggregates_drive_boldness_and_caution():
    bold_chars = []
    cautious_chars = []
    for index in range(3):
        bold = _char("bold-%d" % index, seed=index)
        bold.personality.values.update(
            {"aggression": 0.95, "courage": 0.95, "discipline": 0.10}
        )
        bold_chars.append(bold)

        cautious = _char("cautious-%d" % index, seed=index)
        cautious.personality.values.update(
            {
                "aggression": 0.10,
                "courage": 0.10,
                "discipline": 0.95,
                "empathy": 0.80,
                "loyalty": 0.90,
            }
        )
        cautious_chars.append(cautious)

    bold = W.Detachment("bold", "red", bold_chars)
    cautious = W.Detachment("cautious", "blue", cautious_chars)
    assert bold.boldness > cautious.boldness
    assert cautious.caution > bold.caution
    assert cautious._rest_score() > bold._rest_score()


def test_order_is_passive_and_modulates_targets_for_duration():
    det = _det("ord", n=2)
    order = W.Order(
        "Наступление",
        W.OrderSignal(aggression=0.2, morale=2.0, retreat_allowed=False),
        duration=2,
        targets=[det],
    )
    assert order.active
    mod = det.modulation()
    assert mod.aggression == 0.2
    assert mod.retreat_allowed is False
    assert all(
        mod.retreat_allowed is False
        for c in det.characters
        if (mod := c.modulation()) is not None
    )

    assert all(order in c.orders for c in det.characters)
    order.tick()
    assert order.active
    order.tick()
    assert not order.active
    assert det.modulation().retreat_allowed is True


def test_order_can_touch_character_directly():
    c = _char("solo")
    order = W.Order(
        "Приказ",
        {"fear": 0.1, "needs": {"hunger": 0.2}},
        duration=3,
        targets=[c],
    )
    assert order in c.orders
    mod = c.modulation()
    assert mod.fear == 0.1
    assert mod.needs["hunger"] == 0.2


def test_deferred_order_waits_for_issue():
    det = _det("deferred", n=2)
    order = W.Order(
        "Артобстрел",
        W.OrderSignal(fear=0.2),
        duration=2,
        targets=[det],
        defer=True,
    )

    assert det.modulation().fear == 0.0
    assert order not in det.orders
    sim = W.WarfareSimulation(seed=0, turns=1)
    sim.issue_order(order)
    assert det.modulation().fear == 0.2
    assert order in det.orders


def test_detachment_is_one_combat_unit_over_many_characters():
    a = _det("A", "red", n=4, seed=10)
    b = _det("B", "blue", n=5, seed=20)
    assert len(a.members) == 4 and len(b.members) == 5

    assert a.force == min(34.0, 6.0 + 2.0 * 4)
    personal = [c.force for c in a.characters]
    before = (a.force, b.force)
    work_a, work_b = S.run_tick(
        a,
        b,
        lambda me, opp, rng: a.choose_intent(opp, rng),
        lambda me, opp, rng: b.choose_intent(opp, rng),
        random.Random(1),
    )
    assert isinstance(work_a, int) and isinstance(work_b, int)
    assert (a.force, b.force) != before

    assert [c.force for c in a.characters] == personal


def test_character_panic_and_fanatical_are_periodic_states():
    p = _char("panic", seed=1, archetype="conscript")
    p.morale = 20
    p.needs.update(
        {"fear": 0.9, "anxiety": 0.9, "fatigue": 0.8, "health": 0.8}
    )
    p.tick_needs(in_combat=True, under_fire=1.0, rng=random.Random(0))
    assert p.mind == "panicked" and p.panicked

    f = _char("fan", "blue", seed=3, archetype="commissar")
    f.morale = 90
    f.needs.update({"fear": 0.0, "anxiety": 0.0})
    f.tick_needs(in_combat=True, under_fire=0.0, rng=random.Random(0))
    assert f.mind == "fanatical" and f.fanatical

    f.tick_needs(in_combat=True, under_fire=0.0, rng=random.Random(1))
    assert not f.fanatical


def test_barrier_stops_retreating_detachment():
    target = _det("line", "red", n=3, seed=30)
    barrier = W.BarrierDetachment(
        "zagrad",
        "red",
        [_char("z1", "red", 40), _char("z2", "red", 41)],
        targets=[target.name],
    )
    target.retreating = True
    target.panicked = True
    target.morale = 30
    out = barrier.enforce([target], rng=random.Random(0), turn=1)
    assert out
    assert not target.retreating
    assert target.coerced_by == "zagrad"
    assert target.modulation().retreat_allowed is False
    assert barrier.stopped == 1

    assert barrier.retreat_allowed is False


def test_stan_spawns_on_interval():
    reserve = _det("reserve", "red", n=2, seed=50)
    stan = W.Stan("stan", "red", reserve=[reserve], spawn_interval=3)
    assert stan.drain_spawns() == []
    stan.tick()
    stan.tick()
    assert stan.drain_spawns() == []
    stan.tick()
    out = stan.drain_spawns()
    assert out == [reserve]
    assert reserve.position == stan.rally
    assert stan.spawned == [reserve]


def test_reinforcement_arrives_only_after_delay():
    det = _det("reinf", "blue", n=2, seed=60)
    r = W.Reinforcement("reinf-sys", "blue", [det], delay=4)
    for _ in range(3):
        r.tick()
        assert r.drain_arrivals() == []
    assert not r.ready
    r.tick()
    assert r.ready
    assert r.drain_arrivals() == [det]
    assert r.deployed
    assert r.drain_arrivals() == []


def test_other_needs_multiply_health_degradation():
    low = _char("low", seed=1)
    high = _char("high", seed=1)
    for need in W.HEALTH_NEED_WEIGHTS:
        low.needs[need] = 0.0
        high.needs[need] = 1.0
    assert high.health_degradation_multiplier() > 1.0
    assert low.health_degradation_multiplier() < 1.0
    after_low = low.needs["health"]
    after_high = high.needs["health"]
    low.tick_needs(seconds=1800, rng=random.Random(0))
    high.tick_needs(seconds=1800, rng=random.Random(0))
    assert high.needs["health"] - after_high > low.needs["health"] - after_low


def test_barrier_fires_on_retreating_unit():
    offender = _det("offender", n=3, seed=1)
    offender.retreating = True
    barrier = W.BarrierDetachment(
        "barrier",
        "red",
        [_char("barrier-0", seed=9)],
        targets=[offender.name],
    )
    sim = W.WarfareSimulation(seed=1, turns=5)
    sim.add_detachment(offender)
    sim.add_detachment(barrier)
    sim.turn = 1
    sim._enforce_barriers()
    assert any(event["kind"] == "barrier_fire" for event in sim.events)


def test_demo_scenario_is_deterministic_and_has_war_events():
    first = W.build_demo_scenario(seed=7, turns=140).run()
    second = W.build_demo_scenario(seed=7, turns=140).run()
    assert first["counts"] == second["counts"]
    assert first["winner"] == second["winner"]
    assert first["turn"] == second["turn"]
    counts = first["counts"]

    assert first["sides"]["red"] and first["sides"]["blue"]
    assert counts.get("panic", 0) > 0
    assert counts.get("retreat", 0) > 0
    assert counts.get("banzai", 0) > 0
    assert counts.get("barrier", 0) > 0
    assert counts.get("spawn", 0) > 0
    assert counts.get("reinforcement", 0) > 0
    assert counts.get("support", 0) > 0
    side = first["sides"]["red"][0]
    assert side["characters"]
    assert set(side["characters"][0]["needs"]) == set(W.NEEDS)
    assert side["characters"][0]["personality"]
