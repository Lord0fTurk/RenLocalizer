# -*- coding: utf-8 -*-
"""The rule engine: first answer wins, ACCEPT stops the search, matching_rules judges each rule alone."""
from src.games.renpy.extract.output_formatter import RenPyOutputFormatter
from src.games.renpy.extract.text_filter import ACCEPT, FilterRule, TextView, matching_rules, run_rules


def _rule(name, answer, accept=False):
    return FilterRule(name, lambda owner, view: answer, (str(answer),) if isinstance(answer, str) else (), accept)


def test_text_view_derives_the_forms_once():
    view = TextView("  Hello World \n")
    assert view.text == "  Hello World \n"
    assert view.text_strip == "Hello World" and view.text_lower == "hello world"


def test_first_rejecting_rule_wins():
    rules = [_rule("none", None), _rule("a", "x:a"), _rule("b", "x:b")]
    assert run_rules(rules, object(), "text") == "x:a"


def test_nothing_matching_means_the_text_may_be_translated():
    assert run_rules([_rule("none", None)], object(), "text") is None


def test_accept_stops_the_search_before_later_rules():
    rules = [_rule("accept", ACCEPT, accept=True), _rule("late", "x:late")]
    assert run_rules(rules, object(), "text") is None


def test_matching_rules_ignores_order_and_early_exits():
    rules = [_rule("accept", ACCEPT, accept=True), _rule("a", "x:a"), _rule("b", "x:b")]
    assert matching_rules(rules, object(), "text") == ["x:a", "x:b"]


def test_rules_see_the_owner_and_the_view():
    seen = []
    rules = [FilterRule("probe", lambda owner, view: seen.append((owner, view.text_lower)), ())]
    owner = object()
    run_rules(rules, owner, "ABC")
    assert seen == [(owner, "abc")]


def test_formatter_counts_which_rule_decided():
    formatter = RenPyOutputFormatter()
    formatter.skip_reason("game_state")
    formatter.skip_reason("game_state")
    formatter.skip_reason("Hello there, how are you?")
    assert formatter.rule_hits == {"fmt:snake_case": 2}


def test_formatter_rule_ids_are_unique_and_prefixed():
    ids = RenPyOutputFormatter.rule_ids()
    assert len(ids) == len(set(ids)) == 68
    assert all(rule_id.startswith("fmt:") for rule_id in ids)


def test_parser_runs_steps_on_one_shared_view():
    from src.games.renpy.extract.parser import RenPyParser
    parser = RenPyParser(None)
    # an escaped menu label is normalised by an early step; the later steps judge the words it renders as
    escaped = chr(92) + "[Sleep until the next morning" + chr(92) + "]"
    assert parser.reject_reason(escaped) is None
    assert parser.reject_reason(chr(92) + "[ " + chr(92) + "]") == "parse:blank_after_unescape"
    parser.reject_reason("game_state")
    assert parser.rule_hits == {"parse:blank_after_unescape": 1, "parse:underscore_identifier": 1}


def test_parser_rule_ids_are_unique_and_prefixed():
    from src.games.renpy.extract.parser import RenPyParser
    ids = RenPyParser.rule_ids()
    assert len(ids) == len(set(ids)) == 49
    assert all(rule_id.startswith("parse:") for rule_id in ids)


def test_exemption_policy_lives_in_one_method():
    formatter = RenPyOutputFormatter()
    technical = "game_state"
    assert formatter.rejects_for_translation(technical) is True
    assert formatter.rejects_for_translation(technical, speaker="e") is False      # spoken dialogue
    assert formatter.rejects_for_translation(technical, speaker="  ") is True      # blank speaker is no speaker
    assert formatter.rejects_for_translation(technical, marked=True) is False      # marked with _()
    assert formatter.rejects_for_translation("Hello there, how are you?") is False


def test_parser_remembers_repeated_texts_and_stays_bounded():
    import src.games.renpy.extract.parser as parser_module
    from src.games.renpy.extract.parser import RenPyParser
    parser = RenPyParser(None)
    first = parser.reject_reason("game_state")
    assert parser.reject_reason("game_state") == first
    assert parser.rule_hits == {"parse:underscore_identifier": 1}  # the second answer came from the memo
    long_text = "word " * (parser_module._REJECT_CACHE_MAX_TEXT // 5 + 2)
    parser.reject_reason(long_text)
    assert long_text not in parser._reject_cache  # too long to remember
    original = parser_module._REJECT_CACHE_MAX_ENTRIES
    parser_module._REJECT_CACHE_MAX_ENTRIES = 3
    try:
        for index in range(10):
            parser.reject_reason(f"Hello there number {index}, how are you?")
        assert len(parser._reject_cache) <= 3
    finally:
        parser_module._REJECT_CACHE_MAX_ENTRIES = original
