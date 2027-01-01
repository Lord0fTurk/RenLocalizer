"""What is kept of one game never reaches another one, and an original stays the original."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from src.games.rpgmaker.module import RPGMAKER
from src.pipeline.runner import GameRunner
from src.utils.path_manager import game_name, run_record_file, translation_cache_file
from rpg_run import make_config, mv_like, ruby, run_rpg, wolf

COMMON = "Data/Evtext/Common000.txt"


def test_two_games_with_the_same_helper_program_keep_their_own_originals(tmp_path):
    config = make_config(tmp_path / "data")
    first = wolf(tmp_path / "First Game", text="Where are we going?")
    second = wolf(tmp_path / "Second Game", text="The door is locked.")
    before = {}
    for game in (first, second):
        (game / "Config.exe").write_bytes(b"x")
        before[game] = (game / COMMON).read_bytes()
        assert run_rpg(game, lambda text: "Çeviri " + text[:5], config).success
        assert (game / COMMON).read_bytes() != before[game]
    for game in (first, second):
        RPGMAKER.revert(game, config)
        assert (game / COMMON).read_bytes() == before[game]


@pytest.mark.parametrize("make, file", [(wolf, COMMON), (lambda path: ruby(path, ".rxdata"), None)])
def test_a_second_run_with_other_words_still_gives_the_original_back(tmp_path, make, file):
    config = make_config(tmp_path / "data")
    game = make(tmp_path / "Game")
    before = {path: path.read_bytes() for path in game.rglob("*") if path.is_file()}
    for word in ("Birinci ", "İkinci ", "Üçüncü "):
        shutil.rmtree(tmp_path / "data" / "cache", ignore_errors=True)
        assert run_rpg(game, lambda text, word=word: word + text[:5], config).success
    RPGMAKER.revert(game, config)
    assert {path for path, content in before.items() if path.read_bytes() != content} == set()


@pytest.mark.parametrize("make", [wolf, lambda path: ruby(path, ".rxdata")])
def test_a_second_run_keeps_the_original_where_letter_case_does_not_matter(tmp_path, make, monkeypatch):
    """On a Mac "data" opens the folder "Data", and resolve() keeps the spelling it was given."""
    monkeypatch.setattr(Path, "resolve", lambda self, strict=False: Path(os.path.abspath(self)))
    config = make_config(tmp_path / "data")
    game = make(tmp_path / "Game")
    before = {path: path.read_bytes() for path in game.rglob("*") if path.is_file()}
    for word in ("Birinci ", "İkinci "):
        assert run_rpg(game, lambda text, word=word: word + text[:5], config).success
    RPGMAKER.revert(game, config)
    assert {path for path, content in before.items() if path.read_bytes() != content} == set()


def test_a_translated_game_that_was_moved_can_still_be_undone(tmp_path):
    config = make_config(tmp_path / "data")
    game = wolf(tmp_path / "Game")
    before = (game / COMMON).read_bytes()
    assert run_rpg(game, lambda text: "Çeviri " + text[:5], config).success
    moved = tmp_path / "elsewhere" / "Renamed"
    shutil.copytree(game, moved)
    for place in (moved, game):
        RPGMAKER.revert(place, config)
        assert (place / COMMON).read_bytes() == before


@pytest.mark.parametrize("folder, programs, name", [
    ("Harbor v1.2", ["nacl64.exe", "nwjc.exe", "Game.exe"], "Harbor"),
    ("Harbor", ["Config.exe", "Game.exe"], "Harbor"),
    ("Harbor/www", [], "Harbor"),
    ("Harbor/Files", ["Game.exe"], "Harbor"),
    ("Some Folder", ["UnityCrashHandler64.exe", "Winter Harbor.exe"], "Winter Harbor"),
    ("Harbor", ["Run Away.exe"], "Run Away"),
])
def test_a_game_is_named_after_itself(tmp_path, folder, programs, name):
    game = tmp_path / folder
    game.mkdir(parents=True)
    for program in programs:
        (game / program).write_bytes(b"x")
    assert game_name(str(game)) == name


def test_the_next_version_keeps_the_cache_but_not_the_lines_of_the_run(tmp_path):
    config = make_config(tmp_path / "data")
    old, new = tmp_path / "Harbor v1.0", tmp_path / "Harbor v1.1"
    for game in (old, new):
        game.mkdir()
    cache = [translation_cache_file(config, str(game), None, "turkish", "rpgmaker") for game in (old, new)]
    record = [run_record_file(config, str(game), "turkish", "rpgmaker") for game in (old, new)]
    assert cache[0] == cache[1] and record[0] != record[1]


@pytest.mark.parametrize("make", [wolf, lambda path: ruby(path, ".rxdata"), lambda path: mv_like(path, "mz")])
def test_a_run_that_was_stopped_keeps_what_was_translated(tmp_path, monkeypatch, make):
    """The statistics said how many lines were translated, but nothing had been written."""
    runners = []
    configure = GameRunner.configure
    monkeypatch.setattr(GameRunner, "configure",
                        lambda self, *args, **options: runners.append(self) or configure(self, *args, **options))
    game = make(tmp_path / "Game")
    before = {path: path.read_bytes() for path in game.rglob("*") if path.is_file()}

    def look_up(text):
        runners[-1].stop()      # the player presses Stop while lines are being translated
        return "Çeviri " + text

    config = make_config(tmp_path / "data")
    result = run_rpg(game, look_up, config)
    assert result.stats["saved_count"] > 0
    assert {path: path.read_bytes() for path in game.rglob("*") if path.is_file()} != before
    RPGMAKER.revert(game, config)
    assert {path for path, content in before.items() if path.read_bytes() != content} == set()
