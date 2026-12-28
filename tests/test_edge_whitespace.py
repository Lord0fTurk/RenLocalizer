# -*- coding: utf-8 -*-
"""A source line's leading/trailing whitespace (real newline, indent, space) survives translation."""
from src.games.renpy.guard import RENPY_GUARD
from src.pipeline.translating import restore_edge_whitespace, sanitize_translation_for_output


def _sanitize(original, translated):
    return sanitize_translation_for_output(
        original=original, translated=translated, file_path="x.rpy", translation_id="id",
        diagnostic_report=None, log_emit=lambda *a, **k: None, config=None,
        record_guard_event_fn=lambda **k: None, guard=RENPY_GUARD,
    )


def test_trailing_newline_is_restored():
    assert restore_edge_whitespace("Version [v]\n", "Sürüm [v]") == "Sürüm [v]\n"


def test_trailing_newline_and_indent_of_a_docstring_style_line():
    original = "Must not return a value.\n\n        Ends here.\n        "
    assert restore_edge_whitespace(original, "Değer döndürmemeli.\n\n        Burada biter.") == \
        "Değer döndürmemeli.\n\n        Burada biter.\n        "


def test_leading_and_trailing_space():
    assert restore_edge_whitespace("  Hello ", "Merhaba") == "  Merhaba "


def test_engine_edge_whitespace_is_normalised_when_the_source_has_some():
    assert restore_edge_whitespace("Hello\n", " Merhaba\n\n") == "Merhaba\n"


def test_no_edge_whitespace_leaves_text_alone():
    assert restore_edge_whitespace("Hello", "Merhaba") == "Merhaba"


def test_empty_and_blank_inputs_are_returned_unchanged():
    assert restore_edge_whitespace("", "x") == "x"
    assert restore_edge_whitespace("   ", "x") == "x"
    assert restore_edge_whitespace("Hi\n", "") == ""


def test_sanitize_applies_it_on_the_accepted_path():
    text, reason = _sanitize("Version [v]\n", "Sürüm [v]")
    assert reason is None
    assert text == "Sürüm [v]\n"
