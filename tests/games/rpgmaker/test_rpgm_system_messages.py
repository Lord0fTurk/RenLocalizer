"""The option and menu texts of System.json reach the game, and what is not written is not counted."""
import json

from rpg_run import make_config, mv_like, run_rpg

from src.games.rpgmaker.parsers.json_parser import JsonParser

MESSAGES = {"file": "Save", "bgmVolume": "BGM Volume", "bgsVolume": "BGS Volume",
            "meVolume": "ME Volume", "seVolume": "SE Volume", "alwaysDash": "Always Dash"}
TURKISH = {"Save": "Kayıt", "BGM Volume": "Müzik Sesi", "BGS Volume": "Ortam Sesi",
           "ME Volume": "Ezgi Sesi", "SE Volume": "Efekt Sesi", "Always Dash": "Hep Koş"}


def _game(folder):
    game = mv_like(folder, "mz")
    path = game / "data" / "System.json"
    system = json.loads(path.read_text(encoding="utf-8"))
    system["terms"]["messages"] = MESSAGES
    system["titleBgm"] = {"name": "Theme", "volume": 90, "pitch": 100, "pan": 0}
    path.write_text(json.dumps(system), encoding="utf-8")
    return game


def test_volume_and_save_texts_are_written(tmp_path):
    game = _game(tmp_path / "My Game")
    run_rpg(game, TURKISH, make_config(tmp_path / "data"))
    written, = (game / "rpgmlocalizer_patch").rglob("System.json")
    system = json.loads(written.read_text(encoding="utf-8"))
    assert system["terms"]["messages"] == {key: TURKISH[text] for key, text in MESSAGES.items()}
    assert system["titleBgm"]["name"] == "Theme"


def test_a_file_name_is_still_never_changed():
    parser = JsonParser()
    data = {"titleBgm": {"name": "Theme"}}
    assert parser._should_block_asset_like_translation_update(data, "titleBgm.name", "Tema")


def test_a_line_the_parser_refuses_is_not_counted_as_translated(tmp_path, monkeypatch):
    game = _game(tmp_path / "My Game")
    real = JsonParser._should_block_asset_like_translation_update
    monkeypatch.setattr(
        JsonParser, "_should_block_asset_like_translation_update",
        lambda self, data, path, text: path.endswith("alwaysDash") or real(self, data, path, text))
    result = run_rpg(game, TURKISH, make_config(tmp_path / "data"))
    assert result.stats["translated"] == len(TURKISH) - 1
    assert any("Always Dash" in message for _level, message in result.log)
