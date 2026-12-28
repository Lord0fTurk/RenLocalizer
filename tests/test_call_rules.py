# -*- coding: utf-8 -*-
"""The call rule table: which argument of a call is text, which is code, and the notation to write rules."""
import ast

import pytest

from src.games.renpy.extract.call_rules import (
    BUILTIN_TABLE,
    KIND_FSTRING,
    CallRule,
    CallRuleTable,
    call_names,
    parse_call,
    parse_rules,
)
from src.games.renpy.extract.rpyc_reader import ASTTextExtractor


def _call(source):
    return ast.parse(source, mode="eval").body


def _texts(table, source, extended=True):
    return [(a.node.value, a.context, a.text_type) for a in table.text_args(_call(source), extended)
            if a.kind != KIND_FSTRING]


# --- names ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("source, expected", [
    ("notify('x')", ("notify", "notify")),
    ("renpy.notify('x')", ("renpy.notify", "notify")),
    ("phone.apps.notify('x')", ("phone.apps.notify", "notify")),
    ("get().notify('x')", ("notify", "notify")),
    ("(lambda: 1)()", ("", "")),
])
def test_call_names(source, expected):
    assert call_names(_call(source)) == expected


# --- matching ---------------------------------------------------------------------------------------
def test_first_argument_rules_match_with_any_receiver():
    assert _texts(BUILTIN_TABLE, "renpy.notify('Saved!')") == [("Saved!", "call:renpy.notify", "ui_arg")]
    assert _texts(BUILTIN_TABLE, "phone.notify('Ping')") == [("Ping", "call:notify", "ui_arg")]
    assert _texts(BUILTIN_TABLE, "notify('Ping', 'second')") == [("Ping", "call:notify", "ui_arg")]


def test_dotted_rules_that_the_old_visitor_could_not_reach_now_match():
    assert _texts(BUILTIN_TABLE, "ui.text('Hello world')") == [("Hello world", "call:ui.text", "ui_arg")]
    assert _texts(BUILTIN_TABLE, "achievement.register('id', title='First step', description='Do it')") == [
        ("First step", "achievement_title", "ui_string"), ("Do it", "achievement_description", "ui_string")]


def test_keyword_and_positional_text_positions():
    assert _texts(BUILTIN_TABLE, "renpy.input('Name?', prompt='Your name')") == [
        ("Name?", "input_prompt", "ui_arg"), ("Your name", "input_prompt", "ui_arg")]
    assert _texts(BUILTIN_TABLE, "renpy.say(narrator, 'What now?')") == [("What now?", "say_what", "dialogue")]
    assert _texts(BUILTIN_TABLE, "renpy.say(narrator)") == []


def test_every_argument_of_translation_helpers_is_text():
    assert [t[0] for t in _texts(BUILTIN_TABLE, "_('One', 'Two')")] == ["One", "Two"]
    fstrings = [a for a in BUILTIN_TABLE.text_args(_call("_(f'Hello {name}')")) if a.kind == KIND_FSTRING]
    assert len(fstrings) == 1


def test_extended_rules_need_the_extended_option():
    source = "CopyToClipboard('Link copied')"
    assert _texts(BUILTIN_TABLE, source, extended=True) == [("Link copied", "CopyToClipboard", "ui_string")]
    assert _texts(BUILTIN_TABLE, source, extended=False) == []


def test_display_menu_takes_the_first_item_of_each_tuple():
    found = _texts(BUILTIN_TABLE, "renpy.display_menu([('Go left', 1), ('Go right', 2), (3, 4)])")
    assert [t[0] for t in found] == ["Go left", "Go right"]
    assert {t[2] for t in found} == {"menu_choice"}


def test_unknown_calls_and_non_string_arguments_give_nothing():
    assert _texts(BUILTIN_TABLE, "mystery('Hello')") == []
    assert _texts(BUILTIN_TABLE, "renpy.notify(message)") == []


# --- code positions ---------------------------------------------------------------------------------
def test_code_positions_are_known_and_never_text():
    call = _call("renpy.jump('next_scene')")
    assert [a.value for a in BUILTIN_TABLE.code_args(call)] == ["next_scene"]
    assert list(BUILTIN_TABLE.text_args(call)) == []
    assert BUILTIN_TABLE.is_code_call("renpy.jump") and not BUILTIN_TABLE.is_code_call("renpy.notify")
    assert BUILTIN_TABLE.is_code_call("SetVariable")


def test_legacy_map_lists_text_rules_only():
    table = BUILTIN_TABLE.legacy_map()
    assert table["renpy.notify"] == {"pos": [0], "kw": []}
    assert table["renpy.say"] == {"pos": [1], "kw": []}
    assert table["input"] == {"pos": [0], "kw": ["prompt"]}
    assert "renpy.jump" not in table and "SetVariable" not in table and "_" not in table
    assert "CopyToClipboard" in table and "CopyToClipboard" not in BUILTIN_TABLE.legacy_map(extended=False)


# --- the notation -----------------------------------------------------------------------------------
def test_parse_rules_reads_positions_keywords_and_code_marks():
    rules, errors = parse_rules("""
        # a comment
        Quest: 1, 2, 3
        ui_btn: hint=
        show_msg: 1, title=      # trailing comment
        !renpy.jump: 1
        *.notify: 1
    """)
    assert errors == []
    by_name = {r.names[0]: r for r in rules}
    assert by_name["Quest"].positions == (0, 1, 2)
    assert by_name["ui_btn"].keywords == ("hint",)
    assert by_name["show_msg"].positions == (0,) and by_name["show_msg"].keywords == ("title",)
    assert by_name["renpy.jump"].is_code_rule and by_name["renpy.jump"].code_positions == (0,)
    assert "notify" in by_name  # "*." means any receiver, the same as the bare name


@pytest.mark.parametrize("line, fragment", [
    ("Quest 1, 2", "expected 'name: positions'"),
    ("1bad: 1", "not a function name"),
    ("Quest: 0", "neither a position"),
    ("Quest: first", "neither a position"),
    ("Quest:", "no position or keyword"),
    ("!Quest: title=", "positions only"),
])
def test_parse_rules_reports_mistakes_with_the_line_number(line, fragment):
    rules, errors = parse_rules("\n" + line)
    assert rules == [] and errors and errors[0][0] == 2 and fragment in errors[0][1]


def test_parse_rules_rejects_duplicates_and_text_code_clashes():
    _, errors = parse_rules("Quest: 1\nQuest: 2")
    assert errors and "already defined" in errors[0][1]
    _, errors = parse_rules("Quest: 1\n!Quest: 1")
    assert errors and "text and code" in errors[0][1]


def test_user_rules_extend_the_table_and_match_the_call():
    rules, _ = parse_rules("show_msg: 2, title=")
    table = BUILTIN_TABLE.with_rules(rules)
    found = _texts(table, "show_msg('id', 'The body', title='A title')")
    assert [t[0] for t in found] == ["The body", "A title"]
    assert _texts(BUILTIN_TABLE, "show_msg('id', 'The body', title='A title')") == []


def test_parse_call_reads_one_line_statements():
    assert isinstance(parse_call('$ renpy.notify("Hi")'), ast.Call)
    assert parse_call("x = 1") is None
    assert parse_call("not valid python (") is None


def test_a_table_built_from_nothing_matches_nothing():
    assert _texts(CallRuleTable(()), "renpy.notify('Saved!')") == []
    assert list(CallRuleTable((CallRule(("go",), positions=(0,)),)).text_args(_call("go('x')"))) != []


# --- the .rpyc code visitor uses the table -----------------------------------------------------------
def test_rpyc_visitor_extracts_call_arguments_by_position_and_skips_code():
    extractor = ASTTextExtractor()
    extractor.current_file = "x.rpyc"
    code = (
        "renpy.notify('Game saved!')\n"
        "ui.text('Press any key')\n"
        "achievement.register('first', title='First step')\n"
        "renpy.jump('some_label')\n"
        "renpy.display_menu([('Take the left road', 1), ('Take the right road', 2)])\n"
    )
    assert extractor._extract_strings_from_code_ast(code, 1) is True
    texts = {e.text for e in extractor.extracted}
    assert {"Game saved!", "Press any key", "First step"} <= texts
    assert "some_label" not in texts
