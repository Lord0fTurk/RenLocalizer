"""One line that looks like a file name costs that line, not every line of its file."""
from __future__ import annotations

import errno
import json

import pytest

from rpg_run import _json, make_config, mv_like, ruby, run_rpg
from src.games.base import BUSY, DISK_FULL, OUR_FAULT, TOO_SLOW, write_failure
from src.games.rpgmaker.parsers.json_parser import JsonParser
from src.games.rpgmaker.parsers.ruby_parser import RubyParser
from src.games.rpgmaker.patcher.patch_manager import PatchManager

HEARTS = 'Mira "Oh my, what lovely faces\\c[27]♥\\c[0]\\c[27]♥\\c[0]If only I could stay'
REAL_FILE = "Look at img/pictures/cat.png now"


def _lines(*texts):
    return [None, {"id": 1, "name": "", "list": [{"code": 401, "indent": 0, "parameters": [text]} for text in texts]}]


def _written(game, name):
    return (game / "www" / "rpgmlocalizer_patch" / "overlay" / "data" / name).read_text(encoding="utf-8")


def test_colour_codes_after_a_word_do_not_make_it_a_folder(tmp_path):
    game = mv_like(tmp_path / "Game", "mv")
    _json(game / "www" / "data" / "CommonEvents.json", _lines(HEARTS, "Where are we going?"))
    result = run_rpg(game, lambda text: text.replace("lovely", "güzel").replace("Where", "Nereye"),
                     make_config(tmp_path / "data"))
    assert result.stats["write_failures"] == 0 and result.stats["outcome"] == "complete"
    assert "güzel" in _written(game, "CommonEvents.json") and "Nereye" in _written(game, "CommonEvents.json")


@pytest.mark.parametrize("text", [r"img\pictures\cat.png", "img/faces/Mira", r"\C[2]img/faces/Mira", "audio/bgm/Town.ogg"])
def test_a_real_file_name_is_still_seen(text):
    assert JsonParser()._contains_asset_reference(text)


def test_mv_keeps_the_doubtful_line_and_writes_the_rest(tmp_path):
    file = tmp_path / "CommonEvents.json"
    _json(file, _lines(REAL_FILE, "Where are we going?"))
    parser = JsonParser()
    data = parser.apply_translation(str(file), {
        "1.list.0.parameters.0": "Şuna bak", "1.list.1.parameters.0": "Nereye gidiyoruz?"})
    assert [command["parameters"][0] for command in data[1]["list"]] == [REAL_FILE, "Nereye gidiyoruz?"]
    assert parser.refused_paths == {"1.list.0.parameters.0"} and not parser.last_apply_error


def test_old_engines_keep_the_doubtful_line_and_write_the_rest(tmp_path, monkeypatch):
    game = ruby(tmp_path / "Game", ".rvdata2")
    file = str(game / "Data" / "Map001.rvdata2")
    parser = RubyParser()
    entries = parser.extract_text(file)
    doubtful, other = entries[0][0], entries[1][0]
    seen = []

    def apply(path, translations, original_data=None):
        parser.asset_violations = [doubtful] if doubtful in translations else []
        seen.append(set(translations))
        return None if parser.asset_violations else b"written"

    monkeypatch.setattr(parser, "_apply_translation", apply)
    assert parser.apply_translation(file, {doubtful: "a", other: "b"}) == b"written"
    assert seen == [{doubtful, other}, {other}] and parser.refused_paths == {doubtful}


def test_lines_of_an_unwritten_file_are_not_counted_as_translated(tmp_path, monkeypatch):
    game = mv_like(tmp_path / "Game", "mv")
    _json(game / "www" / "data" / "CommonEvents.json", _lines("The door is locked.", "Where are we going?"))
    write = PatchManager.write_overlay_file

    def in_use(self, path, *args, **kwargs):
        if str(path).endswith("CommonEvents.json"):
            raise PermissionError(errno.EACCES, "Permission denied", str(path))
        return write(self, path, *args, **kwargs)

    monkeypatch.setattr(PatchManager, "write_overlay_file", in_use)
    stats = run_rpg(game, lambda text: "Çeviri " + text, make_config(tmp_path / "data")).stats
    assert stats["unwritten_files"] == [{"why": BUSY, "files": ["CommonEvents.json"]}]
    assert stats["outcome"] == "partial" and stats["unwritten"] == stats["left"] == 2
    assert stats["translated"] == stats["total"] - 2
    assert json.dumps(stats["unwritten_files"])


@pytest.mark.parametrize("reason, why", [
    ("Asset invariant violation: 1.list.496.parameters.0", OUR_FAULT),
    ("Pre-write validation failed for Map001.json: x", OUR_FAULT),
    ("Save deadline exceeded", TOO_SLOW),
    ("Runtime patch could not be published: [WinError 32] in use: 'x'", BUSY),
    ("Backup failed for Map001.rvdata2", BUSY),
    (PermissionError(errno.EACCES, "Permission denied"), BUSY),
    (OSError(errno.ENOSPC, "No space left on device"), DISK_FULL),
    ("[WinError 112] There is not enough space on the disk", DISK_FULL),
])
def test_the_reason_a_file_was_not_written(reason, why):
    assert write_failure(reason) == why
