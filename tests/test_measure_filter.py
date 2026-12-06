# -*- coding: utf-8 -*-
"""scripts/measure_filter.py: reference parsing, rule tracing and the missing/extra comparison."""
import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "measure_filter.py"
_spec = importlib.util.spec_from_file_location("measure_filter", SCRIPT)
mf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mf)

TL_FILE = '''\
# game/script.rpy:3
translate french start_1a2b3c4d:

    # e "Hello there."
    e "Bonjour."

# game/script.rpy:5
translate french start_5e6f7a8b:

    # "Narrator line with \\"quotes\\"."
    "Ligne."

translate french strings:

    # game/screens.rpy:9
    old "Start"
    new "Demarrer"

    old "Line one\\nLine two"
    new "x"
'''

GAME = '''\
label start:
    e "Hello there."
    e "Wow (Why?)"
    menu:
        "Go left":
            e "Left it is."
    return
'''


def test_unescape_and_normalize():
    assert mf.unescape('a\\nb \\"q\\" \\\\') == 'a\nb "q" \\'
    assert mf.normalize('  hi\\n ') == 'hi'


def test_read_reference_collects_dialogue_and_strings(tmp_path):
    (tmp_path / "script.rpy").write_text(TL_FILE, encoding="utf-8")
    texts = mf.read_reference(tmp_path)
    assert {"Hello there.", 'Narrator line with "quotes".', "Start", "Line one\nLine two"} <= texts


@pytest.mark.parametrize("text, shape", [
    ("park.exercise.7.mc_leave", "dotted/underscored key"),
    ("bathroom", "single lowercase token"),
    ("Hello there, how are you?", "prose"),
    ("Hello [name], how are you today?", "prose with variables"),
    ("Hi there", "short text"),
    ("...!!!", "no words"),
])
def test_shape_of(text, shape):
    assert mf.shape_of(text) == shape


def test_reject_reason_names_the_rule_that_rejects():
    assert mf.reject_reason("park.exercise.7.mc_leave") == "parse:dotted_identifier_path" or         mf.reject_reason("park.exercise.7.mc_leave").startswith(("parse:", "fmt:"))
    assert mf.reject_reason("str(value)").startswith("parse:")
    assert mf.reject_reason("Hello there, how are you?") == ""


def test_compare_splits_missing_extra_and_false_rejects():
    reference = {"Hello there.", "Start", "Only in the reference."}
    report = mf.compare(
        kept=["Hello there.", "park.exercise.7.mc_leave"],
        rejected=[("Start", "some_rule")],
        reference=reference,
        samples=5,
    )
    assert report["matched"] == 1
    assert report["extra"] == 1 and report["extra_by_shape"] == {"dotted/underscored key": 1}
    assert report["false_rejects"] == {"some_rule": 1}
    # "Start" is missing because a rule rejected it; the other text no rule rejects.
    assert report["missing"] == 2
    assert report["missing_by_rule"]["some_rule"] == 1


def test_compare_counts_fragments_as_covered():
    report = mf.compare(kept=["First paragraph.\n\nSecond paragraph."], rejected=[],
                        reference={"Second paragraph."}, samples=3)
    assert report["covered_as_fragment"] == 1 and report["missing"] == 0


def test_main_runs_end_to_end_and_writes_json(tmp_path, capsys):
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text(GAME, encoding="utf-8")
    reference = tmp_path / "ref"
    reference.mkdir()
    (reference / "script.rpy").write_text(TL_FILE, encoding="utf-8")
    out = tmp_path / "report.json"
    assert mf.main([str(game), "--reference", str(reference), "--json", str(out), "--samples", "3"]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["entries"] >= 3 and report["comparison"]["matched"] >= 1
    assert "rejections by rule" in capsys.readouterr().out


def test_main_rejects_a_missing_folder(tmp_path):
    assert mf.main([str(tmp_path / "nope")]) == 2
