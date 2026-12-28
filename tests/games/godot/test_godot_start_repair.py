"""A game that stops at start names the text it refuses in its log: read it there."""
import json
import struct

import pytest

from godot_run import make_config, run_godot
from src.games.base import RunFailed, ToolContext
from src.games.godot.module import GODOT
from test_godot_module import patch_file, write_pack

NODES = [{"label": "Go left"}, {"label": "Go right"}]
WORDS = {"Go left": "Sola doğru git ve kapıyı aç", "Go right": "Sağa doğru git ve kapıyı aç"}
LOG = ("Godot Engine v4.2\n"
       "ERROR: [boot] res://data/episode.json/nodes/0/label  E004  ERROR  "
       "route hint must be a single line of at most 20 characters\n")


def _string(text):
    raw = text.encode("utf-8")
    return struct.pack("<II", 4, len(raw)) + raw + b"\0" * (-len(raw) % 4)


def _settings(name):
    key = b"application/config/name"
    value = _string(name)
    return b"ECFG" + struct.pack("<II", 1, len(key)) + key + struct.pack("<I", len(value)) + value


@pytest.fixture
def game(tmp_path, monkeypatch):
    for variable in ("APPDATA", "XDG_DATA_HOME", "HOME"):
        monkeypatch.setenv(variable, str(tmp_path / "home"))
    monkeypatch.setattr("sys.platform", "win32")
    folder = tmp_path / "game"
    folder.mkdir()
    write_pack(folder / "Game.pck", {"res://data/episode.json": json.dumps({"nodes": NODES}).encode(),
                                     "res://project.binary": _settings("My: Game")})
    config = make_config(tmp_path / "data")
    run_godot(folder, WORDS, config=config, json_text_keys="label")
    return folder, config, tmp_path / "home" / "Godot" / "app_userdata" / "My- Game" / "logs" / "godot.log"


def _labels(folder):
    return [node["label"] for node in json.loads(patch_file(folder, "res://data/episode.json"))["nodes"]]


def _repair(folder, config):
    return GODOT.run_tool("godot_fix_start", ToolContext(folder, config, "turkish"), "turkish")


def test_the_named_text_gets_its_original_back(game):
    folder, config, log = game
    log.parent.mkdir(parents=True)
    log.write_text(LOG, encoding="utf-8")
    result = _repair(folder, config)
    assert result.level == "success" and "1" in result.text
    assert _labels(folder) == ["Go left", WORDS["Go right"]]
    assert _repair(folder, config).level == "info"                     # nothing left to do


def test_the_next_run_remembers_and_a_shorter_translation_passes(game):
    folder, config, log = game
    log.parent.mkdir(parents=True)
    log.write_text(LOG, encoding="utf-8")
    _repair(folder, config)
    result = run_godot(folder, WORDS, config=config, json_text_keys="label")
    assert _labels(folder) == ["Go left", WORDS["Go right"]] and result.stats["guard_blocked"] == 1
    run_godot(folder, {**WORDS, "Go left": "Sola git"}, config=config, json_text_keys="label")
    assert _labels(folder)[0] == "Sola git"


def test_it_says_where_it_looked_when_there_is_no_log(game):
    folder, config, log = game
    with pytest.raises(RunFailed) as failure:
        _repair(folder, config)
    assert str(log) in str(failure.value)
