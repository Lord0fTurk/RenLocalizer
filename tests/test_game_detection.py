"""Which engine is this game made with? (src/games/registry.py)"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import game_samples as games
from src.games.registry import GAME_TYPES, detect_game, known_unsupported

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("build, game_type, label, version, problem", games.SAMPLES, ids=lambda v: getattr(v, "__name__", None))
def test_only_the_right_engine_recognises_a_game(tmp_path, build, game_type, label, version, problem):
    root = build(tmp_path / "Game")
    found = detect_game(root)
    assert [(d.game_type, d.label, d.version, d.problem, d.root) for d in found] == [
        (game_type, label, version, problem, root)]
    assert found[0].evidence


def test_a_bare_game_folder_is_not_renpy(tmp_path):
    games.touch(tmp_path, "game/readme.txt", "Tool.exe")
    assert detect_game(tmp_path) == []


def test_unity_game_with_a_game_folder_is_unity(tmp_path):
    games.touch(games.unity(tmp_path), "game/notes.txt")
    assert [d.game_type for d in detect_game(tmp_path)] == ["unity"]


def test_data_folder_without_unity_files_is_not_unity(tmp_path):
    games.touch(tmp_path, "Tool.exe", "Tool_Data/config.xml")
    assert detect_game(tmp_path) == []


def test_a_sound_package_is_not_godot(tmp_path):
    games.touch(tmp_path, "Audio.pck", data=b"AKPK" + bytes(200))  # Wwise uses .pck too
    assert detect_game(tmp_path) == []


def test_our_own_patch_is_not_the_game(tmp_path):
    games.touch(tmp_path, "godotlocalizer_patch.pck", data=games.pck())
    assert detect_game(tmp_path) == []


@pytest.mark.parametrize("build, inside", [
    (games.renpy, "Game.exe"), (games.renpy, "game"), (games.renpy, "game/script.rpyc"),
    (games.unity, "Game.exe"), (games.unity, "Game_Data"),
    (games.godot, "Game.pck"), (games.godot, "Game.exe"),
    (games.mv, "www"), (games.mv, "www/index.html"), (games.ace, "Data"), (games.wolf, "Game.exe"),
])
def test_any_part_of_a_game_leads_to_its_root(tmp_path, build, inside):
    root = build(tmp_path / "Oyun")
    assert [d.root for d in detect_game(root / inside)] == [root]


def test_a_mac_app_is_opened(tmp_path):
    app = tmp_path / "Game.app"
    inner = games.renpy(app / "Contents" / "Resources" / "autorun")
    assert [(d.game_type, d.root) for d in detect_game(app)] == [("renpy", inner)]


def test_a_tl_folder_is_renpy(tmp_path):
    root = games.touch(games.renpy(tmp_path), "game/tl/turkish/script.rpy")
    assert [(d.game_type, d.root) for d in detect_game(root / "game" / "tl" / "turkish")] == [("renpy", root)]
    loose = games.touch(tmp_path / "elsewhere", "tl/turkish/script.rpy")
    assert [d.game_type for d in detect_game(loose / "tl" / "turkish")] == ["renpy"]


def test_single_nested_game_is_found(tmp_path):
    inner = games.godot(tmp_path / "Game v1.0")
    games.touch(tmp_path, "extras/readme.txt")
    assert [d.root for d in detect_game(tmp_path)] == [inner]


def test_two_nested_games_are_not_guessed(tmp_path):
    games.godot(tmp_path / "One")
    games.unity(tmp_path / "Two")
    assert detect_game(tmp_path) == []


def test_two_matches_are_both_returned(tmp_path):
    games.mz(games.unity(tmp_path))
    assert {d.game_type for d in detect_game(tmp_path)} == {"unity", "rpgmaker"}


def test_override_wins(tmp_path):
    games.mz(games.unity(tmp_path))
    assert [d.game_type for d in detect_game(tmp_path, override="rpgmaker")] == ["rpgmaker"]


def test_an_override_for_an_unrecognised_game_is_respected(tmp_path):
    games.touch(tmp_path, "data/x.txt")
    found = detect_game(tmp_path, override="unity")
    assert [(d.game_type, d.root) for d in found] == [("unity", tmp_path)]


@pytest.mark.parametrize("names, engine", [
    (["Engine/Binaries/x.dll", "Game.exe"], "Unreal Engine"),
    (["Game/Content/Paks/a.pak", "Game.exe"], "Unreal Engine"),
    (["data.win", "Game.exe"], "GameMaker"),
])
def test_unsupported_engines_are_named(tmp_path, names, engine):
    games.touch(tmp_path, *names)
    assert detect_game(tmp_path) == []
    assert known_unsupported(tmp_path) == engine


@pytest.mark.parametrize("name", ["Çılgın Oyun ğüşiöç", "日本語のゲーム", "with  spaces (1)"])
def test_unusual_paths(tmp_path, name):
    root = games.mz(tmp_path / name)
    assert [d.root for d in detect_game(root)] == [root]


def test_missing_or_unreadable_places_return_nothing(tmp_path, monkeypatch):
    assert detect_game(tmp_path / "nowhere") == []
    assert detect_game(Path("")) == []
    games.renpy(tmp_path / "g")

    def denied(self):
        raise PermissionError("no")

    monkeypatch.setattr(Path, "iterdir", denied)
    assert detect_game(tmp_path / "g") == []


def test_detection_is_light(tmp_path):
    """No engine's heavy library is loaded just to look at a folder."""
    roots = [str(build(tmp_path / build.__name__)) for build, *_ in games.SAMPLES]
    code = ("import sys, json\nfrom pathlib import Path\nfrom src.games.registry import detect_game\n"
            "for p in json.loads(sys.argv[1]): assert detect_game(Path(p))\n"
            "heavy = {'UnityPy','cryptography','tree_sitter','rubymarshal','lz4','PyQt6','openai','aiohttp'}\n"
            "print(sorted(heavy & {m.split('.')[0] for m in sys.modules}))\n")
    out = subprocess.run([sys.executable, "-c", code, json.dumps(roots)], cwd=ROOT, capture_output=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "[]"


def test_every_type_has_a_detector():
    assert GAME_TYPES == ("renpy", "unity", "godot", "rpgmaker")
