# -*- coding: utf-8 -*-
"""scripts/benchmark_filter.py: statistics helpers and an end-to-end run on a tiny synthetic game."""
import importlib.util
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
_spec = importlib.util.spec_from_file_location("benchmark_filter", SCRIPTS / "benchmark_filter.py")
bf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bf)

GAME = '''\
label start:
    e "Hello there, how are you today?"
    e "Hello there, how are you today?"
    e "Something else entirely."
    return
'''


def test_percentile_picks_the_nearest_rank():
    values = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert bf.percentile(values, 0.0) == 1.0
    assert bf.percentile(values, 0.5) == 3.0
    assert bf.percentile(values, 1.0) == 5.0
    assert bf.percentile([], 0.5) == 0.0


def test_summarize_splits_accepted_and_rejected():
    texts = ["fine text", "x", "more text"]
    runs = [bf.time_each(lambda t: len(t) > 1, texts, lambda v: bool(v)) for _ in range(2)]
    summary = bf.summarize("probe", texts, runs)
    assert summary["texts"] == 3
    assert summary["accepted_count"] == 2 and summary["rejected_count"] == 1
    assert summary["max_us"] >= summary["p50_us"] >= 0
    assert len(summary["slowest"]) == 3


def test_memo_saving_counts_unique_texts():
    result = bf.memo_saving(lambda t: t.upper(), ["a", "b", "a", "a"])
    assert result["unique_texts"] == 2 and result["unique_ratio"] == 0.5


def test_regex_calls_counts_pattern_work():
    import re
    pattern = re.compile(r"\d+")
    counts = bf.regex_calls(lambda t: (pattern.search(t), re.search(r"x", t)), ["a1", "b2"])
    assert counts["pattern_method_calls"] >= 2
    assert counts["re_module_calls"] >= 2


def test_main_runs_on_a_synthetic_game(tmp_path, capsys):
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text(GAME, encoding="utf-8")
    out = tmp_path / "bench.json"
    assert bf.main([str(game), "--repeat", "1", "--json", str(out)]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["texts"] >= 2
    assert [f["filter"] for f in report["filters"]] == [
        "formatter._should_skip_translation", "parser.is_meaningful_text"]
    assert "unique texts" in capsys.readouterr().out


def test_main_rejects_a_missing_folder(tmp_path):
    assert bf.main([str(tmp_path / "nope")]) == 2
