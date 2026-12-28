"""scripts/parity_old: what the apps 3.0.0 replaces find in a game and write into it.

They need the reference copies in Projeler/, which are not part of the repository.
"""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from src.games.godot.pck.reader import PCKReader

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts" / "parity_old"
OLD = {"godot": "GodotLocalizer", "unity": "UnityLocalizer", "rpgmaker": "RPGMLocalizer"}


def _old_module(game_type, name):
    """Run in the old project's own process: its package is called ``src`` too."""
    return ROOT / "Projeler" / OLD[game_type] / name


def _godot(game: Path) -> None:
    code = (
        "import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1])\n"
        "from src.core.pck.writer import PCKWriter\n"
        "writer = PCKWriter(sys.argv[2], format_version=2, engine_version=(4, 2, 0))\n"
        "writer.add_bytes('res://main.tscn', b'[gd_scene format=3]\\n\\n[node name=\"L\" type=\"Label\"]\\ntext = \"Open the old door\"\\n')\n"
        "writer.build()\n")
    subprocess.run([sys.executable, "-c", code, str(_old_module("godot", "")), str(game / "game.pck")], check=True,
                   env={**os.environ, "GODOTLOCALIZER_DATA_DIR": str(game.parent / "make")})


def _unity(game: Path) -> None:
    (game / "UnityPlayer.dll").write_bytes(b"MZ")
    (game / "Game.exe").write_bytes(b"MZ")
    texts = game / "Game_Data" / "StreamingAssets"
    texts.mkdir(parents=True)
    (game / "Game_Data" / "globalgamemanagers").write_bytes(b"2021.3.1f1\0")
    (texts / "dialogue.json").write_text(json.dumps({"dialogue": "Open the old door"}), encoding="utf-8")


def _rpgmaker(game: Path) -> None:
    data = game / "data"
    data.mkdir()
    (game / "js").mkdir()
    (game / "js" / "rmmz_core.js").write_text("// core", encoding="utf-8")
    (game / "js" / "plugins.js").write_text("var $plugins = [];", encoding="utf-8")
    (data / "System.json").write_text(json.dumps({"gameTitle": "Harbor", "terms": {}}), encoding="utf-8")
    line = {"code": 401, "indent": 0, "parameters": ["Open the old door"]}
    event = {"id": 1, "name": "e", "list": [{"code": 101, "indent": 0, "parameters": ["", 0, 0, 2, ""]}, line,
                                            {"code": 0, "indent": 0, "parameters": []}]}
    (data / "CommonEvents.json").write_text(json.dumps([None, event]), encoding="utf-8")


GAMES = {"godot": _godot, "unity": _unity, "rpgmaker": _rpgmaker}


def _run(game_type: str, game: Path, out: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS / f"{game_type}.py"), "--game", str(game), "--out", str(out)],
                          capture_output=True, text=True, encoding="utf-8")


@pytest.mark.parametrize("game_type", GAMES)
def test_a_folder_that_is_not_a_copy_is_refused(game_type, tmp_path):
    result = _run(game_type, tmp_path, tmp_path / "out.json")
    assert result.returncode == 2 and "copy" in result.stderr
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("game_type", GAMES)
def test_two_runs_give_the_same_record(game_type, tmp_path):
    project = _old_module(game_type, "src")
    if not project.is_dir():
        pytest.skip("Projeler/ is not here")
    caches = {path for path in project.rglob("*.pyc")}
    records = []
    for name in ("first", "second"):
        game = tmp_path / name / "Harbor"
        game.mkdir(parents=True)
        GAMES[game_type](game)
        (game / ".parity-copy").write_text("", encoding="utf-8")
        result = _run(game_type, game, tmp_path / f"{name}.json")
        assert result.returncode == 0, result.stderr
        records.append(json.loads((tmp_path / f"{name}.json").read_text(encoding="utf-8")))
    assert records[0] == records[1]
    assert "Open the old door" in records[0]["texts"]
    assert records[0]["files"] and ".parity-copy" not in records[0]["files"]
    assert {path for path in project.rglob("*.pyc")} == caches  # the reference copy is left alone


@pytest.fixture(scope="module")
def parity():
    spec = importlib.util.spec_from_file_location("parity", ROOT / "scripts" / "parity.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_records_are_compared_text_by_text_and_file_by_file(parity, tmp_path, capsys):
    old, new = tmp_path / "old.json", tmp_path / "new.json"
    old.write_text(json.dumps({"texts": ["a", "b"], "files": {"x": "1"}}), encoding="utf-8")
    new.write_text(json.dumps({"texts": ["b", "c"], "files": {"x": "2"}}), encoding="utf-8")
    assert parity.main(["compare", str(old), str(new)]) == 1
    assert capsys.readouterr().out.splitlines() == ["- text: 'a'", "+ text: 'c'", "~ x"]
    assert parity.main(["compare", str(old), str(old)]) == 0


def test_the_date_and_version_of_a_patch_do_not_count(parity, tmp_path):
    before = parity.stamps(tmp_path)
    marker = tmp_path / "godotlocalizer_patch.json"
    marker.write_text(json.dumps({"locale": "tr", "created": "2026-01-01", "tool_version": "1"}), encoding="utf-8")
    first = parity.changed_files(tmp_path, before)
    marker.write_text(json.dumps({"locale": "tr", "created": "2026-02-02", "tool_version": "2"}), encoding="utf-8")
    assert parity.changed_files(tmp_path, before) == first
    marker.write_text(json.dumps({"locale": "de", "created": "2026-02-02", "tool_version": "2"}), encoding="utf-8")
    assert parity.changed_files(tmp_path, before) != first


def test_a_deleted_file_is_recorded(parity, tmp_path):
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    before = parity.stamps(tmp_path)
    (tmp_path / "a.txt").unlink()
    assert parity.changed_files(tmp_path, before) == {"a.txt": "deleted"}


def test_the_new_app_is_recorded_like_the_old_one(tmp_path):
    """GodotLocalizer and this app, on two copies of the same game."""
    if not _old_module("godot", "src").is_dir():
        pytest.skip("Projeler/ is not here")
    records = []
    for name, command in (("old", [str(SCRIPTS / "godot.py")]), ("new", [str(SCRIPTS / "new.py")])):
        game = tmp_path / name / "Harbor"
        game.mkdir(parents=True)
        _godot(game)
        (game / ".parity-copy").write_text("", encoding="utf-8")
        result = subprocess.run([sys.executable, *command, "--game", str(game), "--out", str(tmp_path / f"{name}.json")],
                                capture_output=True, text=True, encoding="utf-8")
        assert result.returncode == 0, result.stderr
        records.append(json.loads((tmp_path / f"{name}.json").read_text(encoding="utf-8")))
    old, new = records
    assert old["texts"] == new["texts"] and old["files"].keys() == new["files"].keys()
    changed = {name for name in old["files"] if old["files"][name] != new["files"][name]}
    # On purpose since 3.0.0: the start-up script mounts the patch again after the game's own packs.
    assert changed <= {"godotlocalizer_bootstrap.gd", "godotlocalizer_patch.pck"}
    before, after = (_patch_contents(tmp_path / name / "Harbor") for name in ("old", "new"))
    assert before == after


def _patch_contents(game: Path) -> dict:
    """The files in the patch, without the start-up script and the source language added in 3.0.0."""
    reader = PCKReader(game / "godotlocalizer_patch.pck")
    reader.open()
    contents = {path: reader.read_file_bytes(path) for path in reader.entries if not path.endswith("_bootstrap.gd")}
    table = contents.get("res://godotlocalizer/translations.json")
    if table:
        contents["res://godotlocalizer/translations.json"] = {
            key: value for key, value in json.loads(table).items() if key != "source_locale"}
    return contents


def test_the_new_adapter_refuses_a_folder_that_is_not_a_copy(tmp_path):
    result = subprocess.run([sys.executable, str(SCRIPTS / "new.py"), "--game", str(tmp_path), "--out", str(tmp_path / "o")],
                            capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 2 and "copy" in result.stderr
    assert list(tmp_path.iterdir()) == []
