"""Компилятор JSON → RiveScript и проверка артефактов."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from campaign.dialogue.morphology import surface, tokenize
from campaign.cognition import RiveError
from campaign.cognition.rive_compiler import (
    DEFAULT_DIALOGUE_DIR,
    DEFAULT_RIVE_DIR,
    RiveManifest,
    check_artifacts,
    compile_dialogue,
    lexicon_substitutions,
    render_rive,
    write_artifacts,
)

DIALOGUE = DEFAULT_DIALOGUE_DIR


def _lexicon_forms(cat: str):
    lexicon = json.loads(
        (DIALOGUE / "lexicon.json").read_text(encoding="utf-8")
    )
    forms = []
    for entry in lexicon["entries"]:
        if entry.get("cat") != cat:
            continue
        raw = entry.get("forms") or ()
        if isinstance(raw, dict):
            for value in raw.values():
                for item in value or ():
                    forms.append(str(item))
        else:
            for item in raw:
                if isinstance(item, dict):
                    forms.append(str(item.get("text") or ""))
                else:
                    forms.append(str(item))
    return {item for item in forms if item}


def test_committed_artifacts_match_sources():
    manifest = check_artifacts()
    stored = RiveManifest.load(DEFAULT_RIVE_DIR / "manifest.json")
    assert stored.to_dict() == manifest.to_dict()
    assert manifest.source_digest
    assert manifest.stats["triggers"] == len(manifest.triggers)
    assert manifest.stats["lexicon_entries"] > 0


def test_compile_is_deterministic_and_sorted():
    first = compile_dialogue()
    second = compile_dialogue()
    assert first.digest() == second.digest()
    triggers = [item.trigger for item in first.triggers]
    assert triggers == sorted(triggers)
    assert len(triggers) == len(set(triggers))


def test_lexicon_substitutions_are_unambiguous():
    manifest = compile_dialogue()
    lexicon = json.loads(
        (DIALOGUE / "lexicon.json").read_text(encoding="utf-8")
    )
    lemmas = {
        surface(entry.get("lemma") or "") for entry in lexicon["entries"]
    }
    assert manifest.substitutions
    for form, lemma in manifest.substitutions.items():
        assert form != lemma
        assert lemma in lemmas
    assert manifest.stats["lexicon_conflicts"] > 0
    assert any(
        "неоднозначных" in item for item in manifest.warnings
    )


def test_action_trigger_wins_over_paraphrase():
    manifest = compile_dialogue()
    actions = json.loads(
        (DIALOGUE / "actions.json").read_text(encoding="utf-8")
    )
    action = next(
        item for item in actions["actions"]
        if item.get("id") == "enemy_of_state"
    )
    phrase = action["phrases"][0]
    expected = " ".join(
        manifest.substitutions.get(token, token)
        for token in tokenize(phrase)
    )
    trigger = manifest.get("a:enemy_of_state:0")
    assert trigger is not None
    assert trigger.source == "action"
    assert trigger.action_id == "enemy_of_state"
    assert trigger.trigger == expected


def test_manifest_roundtrip(tmp_path):
    manifest = compile_dialogue()
    path = manifest.save(tmp_path / "manifest.json")
    loaded = RiveManifest.load(path)
    assert loaded.to_dict() == manifest.to_dict()
    assert loaded.digest() == manifest.digest()


def test_grammar_triggers_cover_closed_constructions():
    manifest = compile_dialogue()
    grammar = [
        item for item in manifest.triggers if item.source == "grammar"
    ]
    assert manifest.stats["grammar_triggers"] == len(grammar)
    assert grammar
    assert manifest.stats["grammar_rules"] > len(grammar)
    assert manifest.stats["grammar_rules_covered"] == len(grammar)
    assert manifest.stats["grammar_rules_skipped"] > 0
    assert (
        manifest.stats["grammar_rules_covered"]
        + manifest.stats["grammar_rules_skipped"]
        == manifest.stats["grammar_rules"]
    )
    ids = {item.id for item in grammar}
    assert "g:s_conditional" in ids
    assert "g:np_neg_v_np" in ids
    assert "g:s_wh_s" in ids


def test_manifest_compiles_frames_and_slot_rhs():
    manifest = compile_dialogue()
    assert manifest.stats["exact_frames"] > 0
    assert manifest.stats["missing_frames"] == 0
    assert manifest.stats["grammar_templates"] == len(
        [item for item in manifest.triggers if item.source == "grammar"]
    )
    greeting = manifest.get("p:greeting_hello")
    assert greeting is not None
    assert greeting.frame == {"kind": "greeting", "id": "hello"}
    assert greeting.rule == "s_greeting"
    conditional = manifest.get("g:s_conditional")
    assert conditional is not None
    assert conditional.frame.get("kind") == "conditional"
    assert conditional.rule == "s_conditional"
    assert conditional.rhs == (
        ("COND", "cond"),
        ("S", "antecedent"),
        ("TO", "then"),
        ("S", "consequent"),
    )
    assert conditional.captures() == 4


def test_render_passes_star_captures_for_grammar():
    text = render_rive(compile_dialogue())
    assert "\u241f<star1>" in text
    assert "g:s_conditional\u241f<star1>" in text


def test_grammar_patterns_partition_all_rules():
    import json

    from campaign.cognition.rive_compiler import grammar_patterns

    grammar = json.loads(
        (DIALOGUE / "grammar.json").read_text(encoding="utf-8")
    )
    lexicon = json.loads(
        (DIALOGUE / "lexicon.json").read_text(encoding="utf-8")
    )
    patterns, covered, skipped = grammar_patterns(
        grammar, lexicon["entries"], {}
    )
    all_ids = [rule["id"] for rule in grammar["rules"]]
    assert sorted(covered + skipped) == sorted(all_ids)
    assert not set(covered) & set(skipped)
    pattern_ids = {rule_id for rule_id, _, _ in patterns}
    assert pattern_ids <= set(covered)
    # NP/PP — дело кадра, а не триггера.
    for rule_id in ("np_noun", "np_adj_noun", "pp_prep_np"):
        assert rule_id in skipped
    # Каждая грамматическая конструкция уровня S с закрытым классом
    # получает хотя бы один шаблон.
    for rule_id in ("s_conditional", "s_wh_s", "np_neg_v_np"):
        assert rule_id in covered


def test_grammar_triggers_use_lexicon_forms_and_wildcards():
    manifest = compile_dialogue()
    conditional = manifest.get("g:s_conditional")
    assert conditional is not None
    assert conditional.text == "COND S TO S"
    assert "*" in conditional.trigger
    cond_forms = _lexicon_forms("COND")
    to_forms = _lexicon_forms("TO")
    assert any(form in conditional.trigger for form in cond_forms)
    assert any(form in conditional.trigger for form in to_forms)
    negation = manifest.get("g:np_neg_v_np")
    assert negation is not None
    assert "*" in negation.trigger
    neg_forms = _lexicon_forms("NEG")
    assert any(form in negation.trigger for form in neg_forms)
    greeting = manifest.get("g:s_greeting")
    assert greeting is not None
    assert greeting.trigger in _lexicon_forms("GREETING")


def test_grammar_triggers_do_not_shadow_exact_phrases():
    manifest = compile_dialogue()
    exact = {
        item.trigger
        for item in manifest.triggers
        if item.source != "grammar"
    }
    for item in manifest.triggers:
        if item.source != "grammar":
            continue
        assert item.trigger not in exact


def test_render_is_stable_and_has_fallback():
    manifest = compile_dialogue()
    text = render_rive(manifest)
    assert text == render_rive(manifest)
    assert "+ *" in text
    assert "- <call>nlu __fallback__</call>" in text
    if manifest.substitutions:
        form, lemma = sorted(manifest.substitutions.items())[0]
        assert "! sub %s = %s" % (form, lemma) in text


def test_stale_and_missing_artifacts_are_reported(tmp_path):
    write_artifacts(DIALOGUE, tmp_path)
    check_artifacts(DIALOGUE, tmp_path)
    rive_path = tmp_path / "dialogue.rive"
    rive_path.write_text(
        rive_path.read_text(encoding="utf-8") + "\n// stale\n",
        encoding="utf-8",
    )
    with pytest.raises(RiveError):
        check_artifacts(DIALOGUE, tmp_path)
    with pytest.raises(RiveError):
        check_artifacts(DIALOGUE, tmp_path / "missing")


def test_engine_matches_generated_triggers(tmp_path):
    pytest.importorskip("rivescript")
    from rivescript import RiveScript

    write_artifacts(DIALOGUE, tmp_path)
    engine = RiveScript(utf8=True)
    engine.load_file(str(tmp_path / "dialogue.rive"))
    engine.sort_replies()
    engine.set_subroutine(
        "nlu",
        lambda rs, args: (
            args[0].split("\u241f")[0] if args else "__fallback__"
        ),
    )
    cases = {
        "Привет.": "p:greeting_hello",
        "Кто правит Империей?": "p:wh_ruler",
        "Покажи силу": "a:show_of_force:0",
        "Покажи силу против Республики": "a:show_of_force:1",
        "Назначь врага": "a:enemy_of_state:0",
        "Приказываю тебе": "m:command:0",
        "Империя не считает Республику незаконной": "g:np_neg_v_np_adj",
        "Если империя воюет то республика ждёт": "g:s_conditional",
        "абракадабра ксизи": "__fallback__",
    }
    if DIALOGUE.parent.name == "en":
        cases = {
            "Hello.": "p:greeting_hello",
            "Who rules the Empire?": "p:wh_ruler",
            "Show force": "a:show_of_force:0",
            "Show force against the Republic": "a:show_of_force:1",
            "Appoint an enemy": "a:enemy_of_state:0",
            "I order you": "m:command:0",
            "The Empire does not consider the Republic illegal": (
                "g:np_aux_neg_v_np_adj"
            ),
            "If the empire fights then the republic waits": "g:s_conditional",
            "gibberish xyzzy": "__fallback__",
        }
    for text, expected in cases.items():
        assert engine.reply("u", text) == expected


def test_lexicon_substitutions_skip_conflicts():
    entries = [
        {"lemma": "говорить", "forms": ["говорит", "говорят"]},
        {"lemma": "сказать", "forms": ["говорит"]},
        {"lemma": "империя", "forms": {"nom": ["Империя"]}},
    ]
    substitutions, conflicts = lexicon_substitutions(entries)
    assert "говорит" not in substitutions
    assert "говорят" in substitutions
    assert "империя" not in substitutions
    assert conflicts == ("говорит",)
