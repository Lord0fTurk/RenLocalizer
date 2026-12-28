# -*- coding: utf-8 -*-
"""Backslash string escape handling without per-escape placeholder inflation."""
import pytest

from src.games.renpy.syntax_guard import protect_renpy_syntax, restore_renpy_syntax

BS = "\\"


@pytest.mark.parametrize("escape", [BS + "n", BS + '"', BS + "'", BS + "%", BS + BS, BS + "t"])
def test_escape_round_trips_without_placeholder_inflation(escape):
    text = "Line" + escape + "Two"
    protected, placeholders = protect_renpy_syntax(text)
    assert placeholders == {}
    assert restore_renpy_syntax(protected, placeholders) == text


@pytest.mark.parametrize("char", ["n", "t", "%"])
def test_engine_spaced_escape_is_repaired_on_restore(char):
    broken = f"Line {BS} {char} Two"
    restored = restore_renpy_syntax(broken, {})
    assert f"{BS}{char}" in restored
    assert f"{BS} {char}" not in restored


def test_normal_word_after_backslash_space_is_not_mangled():
    text = f"Path {BS} next"
    assert restore_renpy_syntax(text, {}) == text


def test_bracket_escapes_still_work():
    text = "Press " + BS + "[Start" + BS + "]"
    protected, placeholders = protect_renpy_syntax(text)
    assert restore_renpy_syntax(protected, placeholders) == text
