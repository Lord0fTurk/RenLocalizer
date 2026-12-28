# -*- coding: utf-8 -*-
"""Padded brackets the source already had ("[ count ]") must survive restore."""
from src.games.renpy.text_checks import classify_translation_corruption
from src.games.renpy.syntax_guard import protect_renpy_syntax, restore_renpy_syntax


def _round_trip(text: str, prefix: str = "") -> str:
    protected, placeholders = protect_renpy_syntax(text)
    return restore_renpy_syntax(prefix + protected, placeholders)


def test_source_padding_inside_brackets_is_kept():
    text = "Desbloqueadas: [ _unlocked_count ] / [ _total_count ]"
    restored = _round_trip(text)
    assert restored == text
    assert classify_translation_corruption(text, "TR " + restored) is None


def test_padding_an_engine_adds_is_still_cleaned():
    # Source has no padding; a spaced variable in the output is engine damage.
    text = "Hello [name]!"
    protected, placeholders = protect_renpy_syntax(text)
    damaged = protected.replace(next(iter(placeholders)), "[ name ]")
    assert restore_renpy_syntax(damaged, placeholders) == "Hello [name]!"


def test_mixed_padded_and_plain_variables():
    text = "[ a ] and [b]"
    assert _round_trip(text) == text
