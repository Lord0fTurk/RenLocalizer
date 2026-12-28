# -*- coding: utf-8 -*-
"""scripts/rule_contribution.py: independent per-rule evaluation without touching the filters."""
import importlib.util
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
_spec = importlib.util.spec_from_file_location("rule_contribution", SCRIPTS / "rule_contribution.py")
rc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rc)

from src.games.renpy.extract.output_formatter import RenPyOutputFormatter  # noqa: E402
from src.games.renpy.extract.parser import RenPyParser  # noqa: E402

GAME = '''\
label start:
    e "Hello there, how are you today?"
    e "game_state"
    $ x = "park.exercise.7.mc_leave"
    return
'''


def test_formatter_registry_reports_every_matching_rule_not_only_the_first():
    formatter = RenPyOutputFormatter()
    # "game_state" is snake_case and also an underscore identifier: both rules match
    hits = formatter.matching_rules("game_state")
    assert "fmt:snake_case" in hits and "fmt:underscore_identifier" in hits
    # the real decision still stops at the first one
    assert formatter.skip_reason("game_state") == hits[0]


def test_parser_registry_reports_every_matching_rule():
    parser = RenPyParser(None)
    assert parser.matching_rules("Hello there, how are you today?") == []
    hits = parser.matching_rules("game_state")
    assert "parse:underscore_identifier" in hits and parser.reject_reason("game_state") == hits[0]


def test_evaluate_parser_uses_the_registry():
    parser = RenPyParser(None)
    assert rc.evaluate_parser(["game_state", "Hello there, how are you?"], parser) == [
        parser.matching_rules("game_state"), []]


def test_evaluate_and_summarize_count_hits_first_and_sole():
    formatter = RenPyOutputFormatter()
    texts = ["game_state", "Hello there, how are you?", "xalign"]
    hits = rc.evaluate_formatter(texts, formatter)
    ids = [i.split(":", 1)[1] for i in RenPyOutputFormatter.rule_ids()]
    summary = rc.summarize("fmt", ids, hits, texts, None)
    rows = {row["rule"]: row for row in summary["rules"]}
    assert rows["fmt:renpy_technical_term"]["sole"] == 1
    assert rows["fmt:snake_case"]["hits"] == 1 and rows["fmt:underscore_identifier"]["shadowed"] == 1
    assert summary["rejected_texts"] == 2


def test_summarize_counts_rejected_texts_the_reference_contains():
    formatter = RenPyOutputFormatter()
    texts = ["xalign", "yalign"]
    hits = rc.evaluate_formatter(texts, formatter)
    summary = rc.summarize("fmt", ["renpy_technical_term"], hits, texts, {"xalign"})
    assert summary["rules"][0]["false_rejects"] == 1


def test_layering_splits_the_two_filters():
    result = rc.layering([["parse:a"], ["parse:b"], [], []], [["fmt:x"], [], ["fmt:y"], []])
    assert (result["both_reject"], result["parser_only"], result["formatter_only"], result["neither"]) == (1, 1, 1, 1)


def test_read_string_literals_collects_quoted_strings(tmp_path):
    (tmp_path / "a.rpy").write_text(GAME, encoding="utf-8")
    found = rc.read_string_literals(tmp_path)
    assert {"Hello there, how are you today?", "game_state", "park.exercise.7.mc_leave"} <= set(found)


def test_main_runs_on_a_synthetic_game(tmp_path, capsys):
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text(GAME, encoding="utf-8")
    out = tmp_path / "report.json"
    assert rc.main([str(game), "--raw-strings", str(game), "--json", str(out)]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["texts"] >= 3 and report["layering"]["neither"] >= 1
    assert report["shared_steps"] == []  # every rule is its own step now
    assert "layering:" in capsys.readouterr().out


def test_main_rejects_a_missing_folder(tmp_path):
    assert rc.main([str(tmp_path / "nope")]) == 2
