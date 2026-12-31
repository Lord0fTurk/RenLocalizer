"""A scene text a script compares stays in the file; Godot translates it when it draws it."""
import json

import pytest
from godot_run import run_godot
from test_godot_gdc_native import gdsc, v_str

from src.games.godot.pck.reader import PCKReader
from src.games.godot.pck.writer import PCKWriter

SCENE = '''[gd_scene format=3]
[node name="Root" type="Control"]
[node name="Buy" type="Button" parent="."]
text = "Buy Item"
[node name="Sell" type="Button" parent="."]
text = "Sell Item"
'''
SCRIPT = 'extends Button\nfunc p():\n\tif text == "Buy Item": buy()\n'


@pytest.mark.parametrize("name, script", [
    ("res://btn.gd", SCRIPT.encode()), ("res://btn.gdc", gdsc([v_str("Buy Item")]))])
def test_a_compared_text_stays_in_the_scene_and_is_translated_on_screen(tmp_path, name, script):
    game = tmp_path / "Game"
    game.mkdir()
    writer = PCKWriter(game / "Game.pck", format_version=2, engine_version=(4, 3, 0))
    for path, data in {name: script, "res://main.tscn": SCENE.encode(),
                       "res://project.godot": b'[application]\nconfig/name="T"\n'}.items():
        writer.add_bytes(path, data)
    writer.build()
    (game / "Game.exe").write_bytes(b"MZ")
    result = run_godot(game, lambda text: "ZZ " + text)
    assert result.success, result.message
    patch = PCKReader(result.output)
    patch.open()
    scene = patch.read_file_bytes("res://main.tscn").decode()
    assert 'text = "Buy Item"' in scene and 'text = "ZZ Sell Item"' in scene
    everything = "".join((patch.read_file_bytes(path) or b"").decode("utf-8", "ignore") for path in patch.entries)
    assert json.dumps("ZZ Buy Item") in everything
