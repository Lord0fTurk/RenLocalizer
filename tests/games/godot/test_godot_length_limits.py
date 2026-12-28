"""Some games check their data when they start and stop at a text that is too long."""
import json

from godot_run import make_config, run_godot

from test_godot_module import patch_file, write_pack

NODES = [{"label": "Go left", "text": "A door."},
         {"text": "The corridor goes on for a long time and nobody knows where it ends."}]
WORDS = {
    "Go left": "Sola doğru git ve kapıyı aç",
    "A door.": "Bir kapı\nvar.",
    "The corridor goes on for a long time and nobody knows where it ends.":
        "Koridor uzun süre devam ediyor ve nerede bittiğini kimse bilmiyor.",
}


def _run(tmp_path, **options):
    write_pack(tmp_path / "Game.pck", {"res://episode.json": json.dumps({"nodes": NODES}).encode()})
    result = run_godot(tmp_path, WORDS, config=make_config(tmp_path / "data"), json_text_keys="label", **options)
    return result, patch_file(tmp_path, "res://episode.json").decode("utf-8")


def test_without_limits_every_line_is_written(tmp_path):
    result, written = _run(tmp_path)
    assert "Sola doğru git ve kapıyı aç" in written and "Bir kapı" in written
    assert not result.stats.get("guard_blocked")


def test_a_line_longer_than_the_game_allows_keeps_the_original(tmp_path):
    result, written = _run(tmp_path, length_limits="label=20, text=40")
    nodes = json.loads(written)["nodes"]
    assert nodes[0] == NODES[0]                       # too long, and one line turned into two
    assert nodes[1]["text"].startswith("Koridor")     # the original is longer than 40: no such limit there
    assert result.stats["guard_blocked"] == 2 and result.stats["left"] == 2
    assert any("2" in message and "Texts" in message for _level, message in result.log)


def test_the_two_language_form_gives_way_to_the_limit(tmp_path):
    _result, written = _run(tmp_path, length_limits="label=30", bilingual_mode=True)
    assert json.loads(written)["nodes"][0]["label"] == "Sola doğru git ve kapıyı aç"


def test_a_limit_that_cannot_be_read_is_named(tmp_path):
    result, _written = _run(tmp_path, length_limits="label=abc")
    assert any("label=abc" in message for _level, message in result.log)
