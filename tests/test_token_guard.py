"""Engines whose code pieces are kept in a list (Godot, Unity) behind the common guard contract."""

import re

import pytest

from src.games.token_guard import TokenListGuard
from src.glossary.glossary_manager import GlossaryManager

GUARD = TokenListGuard(re.compile(r"\{\w+\}|</?b>|%s|\\n"), prompt_context="a test game",
                       tag_role=lambda token: ("close" if "/" in token else "open", "b") if "b>" in token else None)
TEXT = "Hello {name}, take the Sword to <b>{place}</b>"


@pytest.mark.parametrize("mode", ["token", "xml", "html"])
def test_round_trip(mode):
    protected, found = GUARD.protect(TEXT, mode)
    assert protected != TEXT and "{name}" not in protected.replace(">{name}<", "")
    assert GUARD.restore(protected, found, mode) == TEXT
    assert GUARD.missing(GUARD.restore(protected, found, mode), found) == []


@pytest.mark.parametrize("mode", ["token", "xml"])
def test_glossary_terms_come_back_with_the_code(mode):
    protected, found = GUARD.protect(TEXT, mode)
    protected, terms = GlossaryManager.protect_terms(protected, {"Sword": "Kılıç"}, xml_mode=mode == "xml")
    assert "Sword" not in re.sub(r"<ph.*?</ph>", "", protected)
    restored = GUARD.restore(protected, {**found, **terms}, mode)
    assert restored == TEXT.replace("Sword", "Kılıç")
    # The glossary's own check is done elsewhere: a dropped term is not lost code.
    assert GUARD.missing(TEXT, {**found, **terms}) == []


def test_a_mangled_glossary_token_is_not_taken_for_one_of_ours():
    protected, found = GUARD.protect("{a} {b} Sword")
    protected, terms = GlossaryManager.protect_terms(protected, {"Sword": "Kılıç"})
    token = next(iter(terms))
    for broken in (token.replace("⟦", "[ ").replace("⟧", " ]"), token.strip("⟦⟧"), token.lower()):
        assert GUARD.restore(protected.replace(token, broken), {**found, **terms}) == "{a} {b} Kılıç", broken


def test_repeated_code_is_counted():
    protected, found = GUARD.protect("{a} and {a}")
    assert GUARD.missing("{a}", found) == ["{a}"]
    assert GUARD.missing("{a} {a}", found) == []


def test_line_break_codes_may_move():
    _protected, found = GUARD.protect("One\\nTwo")
    assert GUARD.missing("Bir İki", found) == [] and GUARD.problem("One\\nTwo", "Bir İki") is None


def test_dropped_code_is_put_back_but_tags_are_not_guessed():
    protected, found = GUARD.protect("You have {gold} coins")
    text = GUARD.inject("Paran var", protected, found, ["{gold}"])
    assert text.count("{gold}") == 1 and GUARD.problem("You have {gold} coins", text) is None
    protected, found = GUARD.protect("<b>Hi</b> there")
    assert GUARD.inject("Selam", protected, found, ["<b>", "</b>"]) == "Selam"


def test_reasons():
    assert GUARD.problem("Hi {a}", "Selam {a}") is None
    assert GUARD.problem("Hi {a}", "Selam") == "placeholder_set_mismatch"
    assert GUARD.problem("Hi", "Selam {a}") == "placeholder_set_mismatch"
    for leak in ("Selam ULPH_0", "Selam ⟦", 'Selam <ph id="0">', "Selam ⟦RLPHABC123_G0⟧", "Selam RLPHABC123_G0"):
        assert GUARD.problem("Hi", leak) == "placeholder_remnant", leak


def test_a_model_that_answers_in_the_other_notations_is_understood():
    _protected, found = GUARD.protect("Hi {a}", "xml")
    for answer in ('Selam <ph id="0">{a}</ph>', 'Selam <ph id="0"/>', "Selam __PH_0__", "Selam <ph id='0'>x</ph>"):
        assert GUARD.restore(answer, found, "xml") == "Selam {a}", answer
