"""The translations a game already ships are not its original text."""
import json

from godot_run import run_godot

from src.games.godot.analysis import find_json_key_candidates
from src.games.godot.copies import translation_copies
from src.games.godot.pck.reader import PCKReader
from src.games.godot.pck.writer import PCKWriter


def _reader(folder, files):
    writer = PCKWriter(folder / "Game.pck", engine_version=(4, 2, 0))
    for path, data in files.items():
        writer.add_bytes(path, json.dumps(data, ensure_ascii=False).encode())
    writer.build()
    reader = PCKReader(folder / "Game.pck")
    reader.open()
    return reader


SHIPPED = {
    "res://data/scenes/a.json": {"text": "Open the old door"},
    "res://data/scenes_de/a.json": {"text": "Die alte Tür öffnen"},
    "res://data/scenes_pt_BR/a.json": {"text": "Abra a porta velha"},
    "res://data/locales/de.json": {"Open the old door": "Die alte Tür öffnen"},
}


def test_the_games_own_translations_are_left_alone(tmp_path):
    result = run_godot(_reader(tmp_path, SHIPPED).file_path.parent, {})
    assert result.success, result.message
    assert result.texts == ["Open the old door"]
    assert any("3" in message and "translation" in message.lower() for _level, message in result.log)


def test_the_chosen_source_language_is_read_from_its_own_folder(tmp_path):
    copies = translation_copies(_reader(tmp_path, SHIPPED), "de")
    assert "res://data/scenes_de/a.json" not in copies and "res://data/locales/de.json" not in copies
    assert "res://data/scenes_pt_BR/a.json" in copies


def test_the_english_file_is_the_original_among_language_files(tmp_path):
    copies = translation_copies(_reader(tmp_path, {
        "res://lang/en.json": {"menu_start": "Start the game"},
        "res://lang/fr.json": {"menu_start": "Commencer la partie"},
    }), "auto")
    assert copies == {"res://lang/fr.json"}


def test_files_that_only_look_like_translations_are_read(tmp_path):
    assert translation_copies(_reader(tmp_path, {
        "res://lang/ja.json": {"menu_start": "ゲームを始める"},       # the only language: the original
        "res://data/item/a.json": {"text": "A rusty key"},
        "res://data/item_id/a.json": {"text": "An old lantern"},   # "id" is also Indonesian
        "res://data/scenes_de/a.json": {"text": "Ein Ort"},        # nothing it could be a copy of
    }), "auto") == frozenset()


def test_conditions_are_never_taken_for_text(tmp_path):
    lines = [{"if": f"quest.part{n} = active, flag.c{n}_jars", "say": f"Come and see the garden number {n}."}
             for n in range(8)]
    keys = [c.key for c in find_json_key_candidates(_reader(tmp_path, {"res://d/a.json": lines}))]
    assert keys == ["say"]
