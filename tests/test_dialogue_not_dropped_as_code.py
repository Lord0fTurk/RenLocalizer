# -*- coding: utf-8 -*-
"""Dialogue that merely *looks* like code, or that the .rpyc reader tokenised, is still translated."""
import pytest

from src.games.renpy.extract.output_formatter import RenPyOutputFormatter
from src.games.renpy.extract.parser import RenPyParser
from src.games.renpy.extract.rpyc_reader import ASTTextExtractor

# Real lines from test games: a moan followed by a thought in parentheses,
# an aside after one word, a thought made of punctuation and a few words.
DIALOGUE = [
    "Ahhh...(His dick is so big...)",
    "Ahhhhhh....(I feel like someone is watching us...)",
    "Okay... (Fuck... what a sin... Namu Amida Butsu... just this one time for the massage)",
    "Thanks. (Bitch, i see you through.)",
    "Wow (Why do I feel something's off... Is this a robot or an entity like me... or is she...)",
    "Wow (Why?)",
    "(Big sis????!!!!)",
    "[Jiya]? [Jiya]???(Is she gone?...)",
]

CODE = [
    "str(i)",
    "len(items)",
    "renpy.notify(msg)",
    "obj.method(arg)",
    "image_ + str(i)",
    "persistent.flag in seen",
]


@pytest.fixture(scope="module")
def formatter():
    return RenPyOutputFormatter()


@pytest.fixture(scope="module")
def parser():
    return RenPyParser(None)


@pytest.mark.parametrize("text", DIALOGUE)
def test_formatter_keeps_dialogue(formatter, text):
    assert not formatter._should_skip_translation(text)


@pytest.mark.parametrize("text", [t for t in DIALOGUE if not t.startswith("[Jiya]")])
def test_parser_keeps_dialogue(parser, text):
    assert parser.is_meaningful_text(text)


@pytest.mark.parametrize("text", ["str(i)", "len(items)", "renpy.notify(msg)", "obj.method(arg)"])
def test_calls_are_still_code(formatter, parser, text):
    assert formatter._should_skip_translation(text)
    assert not parser.is_meaningful_text(text)


def test_extractor_stores_the_text_as_written_not_the_tokens():
    ex = ASTTextExtractor()
    ex.current_file = "x.rpy"
    raw = "Open your phone and text [wife] about {b}her{/b} day: 50%s"
    tokenised, pmap = ex.parser.preserve_placeholders(raw)
    assert "⟦" in tokenised  # the caller really hands over tokens
    ex._add_text(tokenised, 1, "string", context="python/_", placeholder_map=pmap)
    assert [e.text for e in ex.extracted] == [raw]


def test_formatter_still_skips_a_text_that_is_only_tokens(formatter):
    assert formatter._should_skip_translation("⟦V000⟧")


DOTTED_KEYS = [
    "park.exercise.7.mc_leave",
    "kitchen.easy.1.wife",
    "objective.phase.0",
    "phone.line.neighbor_meet_followup.body.1",
    "gift.candle.line.2",
]
DOTTED_TEXT = ["Hello.", "Wait... what?", "Mr. Smith arrived at 5 p.m. sharp.", "Yes. No. Maybe.", "e.g. this one"]


@pytest.mark.parametrize("text", DOTTED_KEYS)
def test_dotted_data_keys_are_not_translated(formatter, parser, text):
    assert formatter._should_skip_translation(text)
    assert not parser.is_meaningful_text(text)


@pytest.mark.parametrize("text", DOTTED_TEXT)
def test_sentences_with_dots_are_still_translated(formatter, parser, text):
    assert not formatter._should_skip_translation(text)
    assert parser.is_meaningful_text(text)


@pytest.mark.parametrize("text", ["<", ">", "^", "v", "\u2191", "\u2193", "\u2190", "\u2192", "POV"])
def test_ui_glyphs_and_pov_are_translated(formatter, parser, text):
    assert not formatter._should_skip_translation(text)


@pytest.mark.parametrize("text", ["...", "!!", "12", "--", "->", "<<", "a", "x", "{", "[", "NPC", "STR"])
def test_other_symbol_only_and_stat_texts_are_still_skipped(formatter, text):
    assert formatter._should_skip_translation(text)


CJK_LINES = [
    "\u55ef~\u55ef\u55ef~ \u554a\u2026\u2026",  # 嗯~嗯嗯~ 啊……
    "\u554a\uff01\u2026\u2026",
    "\u55ef~",
    "\u6211\u2026\u2026",
    "\u54e6\u54e6\u54e6\u54e6\u2026\u2026\u597d\u723d\u2026\u2026",
    "\u2b06",
    "\u2b07",
]
VARIABLE_LINES = ["[Ella], I..", "[Mai]...I....", "[x] a bit"]


@pytest.mark.parametrize("text", CJK_LINES + VARIABLE_LINES)
def test_cjk_interjections_and_variable_lines_pass_both_filters(formatter, parser, text):
    assert not formatter._should_skip_translation(text)
    assert parser.is_meaningful_text(text)


@pytest.mark.parametrize("text", ["\ufffd\ufffd\ufffd", "abc\ufffd\ufffdxyz", "...", "!!", "[Yoyo]!", "[a]", "[x]!!"])
def test_junk_and_pure_markup_are_still_skipped(formatter, text):
    assert formatter._should_skip_translation(text)
