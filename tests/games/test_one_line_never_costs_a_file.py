"""One troublesome line costs at most itself, in every engine.

Services sometimes send half an emoji. No file can hold it, and it used to
cost the whole file, in Godot the whole run."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).parent
for _folder in ("rpgmaker", "godot", "unity"):
    sys.path.append(str(HERE / _folder))

from src.games.base import Extraction, Line, TranslationOutcome, WriteResult  # noqa: E402
from src.games.godot.harvesters.script_harvester import ScriptHarvester  # noqa: E402
from src.games.renpy.extract.parser import RenPyParser  # noqa: E402
from src.games.rpgmaker.parsers.wolf_evtext_parser import WolfEvtextParser  # noqa: E402
from src.games.unity.harvesters.asset_harvester import AssetHarvester  # noqa: E402
from src.games.unity.harvesters.text_filter import is_code_literal_text  # noqa: E402
from src.games.unity.parsers.streaming_assets import StreamingAssetsParser  # noqa: E402
from src.utils.encoding import whole_characters  # noqa: E402

HALF = "Merhaba \ud83d"


@pytest.mark.parametrize("text, expected", [
    (HALF, "Merhaba "), ("\ude00 Selam", " Selam"), ("Selam \ud83d\ude00", "Selam 😀"), ("Şu 😀 مرحبا", "Şu 😀 مرحبا")])
def test_half_characters_go_and_whole_ones_stay(text, expected):
    assert whole_characters(text) == expected


def test_no_engine_is_handed_half_a_character():
    """All four engines write through the runner."""
    from src.pipeline.runner import GameRunner

    handed = []
    lines = [Line(id="1", text="Hello"), Line(id="2", text="Bye"), Line(id="3", text="Old \ud83d")]

    class Session:
        def extract(self):
            return Extraction(lines=lines, known=[])

        def write(self, extraction, outcome):
            handed.append(dict(outcome.translations))
            return WriteResult(files_written=1, failed=[], output_path="")

    class Runner(GameRunner):
        session = Session()

    runner = Runner.__new__(Runner)
    runner.should_stop, runner.stop_reason = False, ""
    runner.config = SimpleNamespace(get_ui_text=lambda key, *_: key)
    runner._set_stage = lambda *_: None
    runner._keep_record = lambda *_: None
    runner._stats = lambda *_: {}
    runner._summary = lambda _stats: ""
    runner.translate = lambda _lines: TranslationOutcome(
        translations={"1": HALF, "2": "Hoşça kal", "3": "Old \ud83d"}, counts={"sent": 3})
    runner._run()
    # The third is the game's own damaged text, returned as it is: that is not ours to change.
    assert handed == [{"1": "Merhaba ", "2": "Hoşça kal", "3": "Old \ud83d"}]


def test_godot_writes_the_game(tmp_path):
    from godot_run import run_godot
    from test_godot_module import SCENE, messages, write_pack

    write_pack(tmp_path / "Game.pck", {"res://menu.tscn": SCENE})
    result = run_godot(tmp_path, {"Hello World": HALF, "Start Game": "Oyunu Başlat"})
    assert result.success, result.message
    assert "Oyunu Başlat" in json.dumps(messages(tmp_path), ensure_ascii=False)


def test_rpg_maker_words_with_a_slash_are_not_file_names(tmp_path):
    from rpg_run import _json, make_config, mv_like, run_rpg

    spoken = {"Look at their faces/eyes!": "Yüzlerine bak!", "The pictures/drawings are old.": "Resimler eski.",
              "Please read notes.txt": "Lütfen notes.txt oku"}
    game = mv_like(tmp_path / "Game", "mv")
    commands = []
    for text in spoken:
        commands += [{"code": 101, "indent": 0, "parameters": ["", 0, 0, 2]},
                     {"code": 401, "indent": 0, "parameters": [text]}]
    commands.append({"code": 231, "indent": 0, "parameters": [1, "faces/eyes", 0]})
    _json(game / "www" / "data" / "CommonEvents.json", [None, {"id": 1, "name": "", "list": commands}])
    result = run_rpg(game, spoken, make_config(tmp_path / "data"))
    written = json.loads((game / "www/rpgmlocalizer_patch/overlay/data/CommonEvents.json").read_text("utf-8"))[1]["list"]
    assert [c["parameters"][0] for c in written if c["code"] == 401] == list(spoken.values())
    assert written[-1]["parameters"][1] == "faces/eyes" and "faces/eyes" not in result.texts


def test_wolf_keeps_the_line_its_file_cannot_hold(tmp_path):
    """Letters the old Japanese encoding lacks became question marks in the game."""
    file = tmp_path / "Common000.txt"
    file.write_bytes("ここはどこですか\nさようなら\nはい\n".encode("cp932"))
    parser = WolfEvtextParser()
    data = parser.apply_translation(str(file), {"lines/0": "مرحبا", "lines/1": "Hoşça kal 😀", "lines/2": "Đi"})
    assert data.decode("cp932").splitlines() == ["ここはどこですか", "Hosca kal ", "Di"]
    assert parser.refused_paths == {"lines/0"}


def test_unity_file_in_an_old_encoding_takes_the_lines_it_can_hold(tmp_path):
    file = tmp_path / "talk.txt"
    file.write_bytes("ゲームを始める\n村を出る\n".encode("cp932"))
    parser = StreamingAssetsParser(source_lang="ja", target_lang="tr")
    assert parser.apply_translations(file, {"ゲームを始める": "Oyunu başlat", "村を出る": "Git"})
    assert file.read_bytes().decode("cp932").splitlines() == ["ゲームを始める", "Git"]


def test_unity_says_which_loose_file_was_left(tmp_path):
    from unity_run import make_game, run_unity

    game = make_game(tmp_path / "Game")
    file = game / "Game_Data" / "StreamingAssets" / "talk.txt"
    file.write_bytes("ゲームを始める。\n村を出る。\nここはどこですか。\n".encode("cp932"))
    result = run_unity(game, {"ゲームを始める。": "Oyunu başlatın"}, source="ja", patch_loose_files=True)
    assert result.success and any("talk.txt" in message for _level, message in result.log)


@pytest.mark.parametrize("text", ["System. I hate the system.", "System.... are you there?", "Mono. What a dull colour.",
                                  "Room_12 is locked.", "Meet me in Room_3 tonight."])
def test_unity_sentences_are_not_technical(text):
    assert AssetHarvester.is_translatable(text) and is_code_literal_text(text)


@pytest.mark.parametrize("text", ["System.IO.File", "Assets/My Folder/a b", "Mono.Security", "Wall_01", "Rock_3 left",
                                  "UnityEngine.UI", "Data/Maps/one"])
def test_unity_names_still_are(text):
    assert not AssetHarvester.is_translatable(text)


@pytest.mark.parametrize("text, wanted", [("%s has joined your party.", True), ("$20 for one loaf of bread?", True),
                                          ("%PlayerName", False), ("$Sprite", False), ("%s", False), ("%d / %d", False)])
def test_godot_sentences_may_start_with_a_value(text, wanted):
    assert ScriptHarvester.is_player_text(text) is wanted


@pytest.mark.parametrize("who", ['e ', '"Old Man" '])
def test_renpy_spoken_lines_may_name_a_file(tmp_path, who):
    spoken = ["Please read notes.txt", "Who took the key?"]
    script = tmp_path / "script.rpy"
    script.write_text("label start:\n" + "".join(f'    {who}"{text}"\n' for text in spoken)
                      + '    e "images/door.png"\n', encoding="utf-8")
    assert [entry["text"] for entry in RenPyParser().extract_text_entries(script)] == spoken
