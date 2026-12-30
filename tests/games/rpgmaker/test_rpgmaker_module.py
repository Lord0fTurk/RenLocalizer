"""RPG Maker and WOLF as the app sees them: options, run, card and removal."""
import hashlib

import pytest
from rpg_run import LINE, make_config, mv_like, ruby, run_rpg, wolf

import src.games.registry as registry
from src.games.base import RunFailed
from src.games.describe import describe_game
from src.games.rpgmaker.module import RPGMAKER, find_launcher

TURKISH = {LINE: r"\C[2]Harold\C[0]: Nereye gidiyoruz?", "Where are we going?": "Nereye gidiyoruz?",
           "Old Village": "Eski Köy"}
GAMES = {
    "mv": lambda folder: mv_like(folder, "mv"), "mz": lambda folder: mv_like(folder, "mz"),
    "xp": lambda folder: ruby(folder, ".rxdata"), "vx": lambda folder: ruby(folder, ".rvdata"),
    "ace": lambda folder: ruby(folder, ".rvdata2"), "wolf": wolf,
}


def files(folder):
    return {path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in folder.rglob("*") if path.is_file()}


@pytest.fixture
def config(tmp_path):
    return make_config(tmp_path / "data")


@pytest.mark.parametrize("kind", GAMES)
def test_extract_write_reread_and_revert(kind, tmp_path, config):
    game = GAMES[kind](tmp_path / "My Game")
    before = files(game)
    first = run_rpg(game, TURKISH, config)
    assert first.success, (first.message, first.log)
    assert any("Where are we going" in text for text in first.texts), first.texts
    assert files(game) != before

    again = run_rpg(game, TURKISH, config)
    assert again.success, (again.message, again.log)
    assert sorted(again.texts) == sorted(first.texts)          # the originals are read, not our translation

    RPGMAKER.revert(game, config, "turkish")
    assert files(game) == before


@pytest.mark.parametrize("kind", ["mv", "mz"])
def test_patch_mode_leaves_the_game_files_untouched(kind, tmp_path, config):
    game = GAMES[kind](tmp_path / "My Game")
    before = files(game)
    run_rpg(game, TURKISH, config)
    after = files(game)
    assert all(after[name] == digest for name, digest in before.items() if not name.endswith("plugins.js"))
    assert any(name.endswith("manifest.json") for name in after)


def test_in_place_formats_keep_a_backup(tmp_path, config):
    game = ruby(tmp_path / "My Game", ".rvdata2")
    original = (game / "Data" / "Map001.rvdata2").read_bytes()
    assert run_rpg(game, TURKISH, config).success
    copies = [path.read_bytes() for path in (tmp_path / "data").rglob("*Map001*")]
    assert original in copies


def test_shift_jis_text_survives(tmp_path, config):
    game = wolf(tmp_path / "My Game", encoding="cp932", text="どこへ行くの？")
    result = run_rpg(game, {"どこへ行くの？": "Nereye?"}, config, language="turkish")
    assert result.success and "どこへ行くの？" in result.texts, result.log


@pytest.mark.parametrize("name", ["Game.rgss3a", "Data.wolf"])
def test_a_packed_game_is_explained(name, tmp_path, config):
    game = tmp_path / "Packed"
    game.mkdir()
    (game / "Game.exe").write_bytes(b"x")
    (game / name).write_bytes(b"x")
    info = RPGMAKER.inspect(game, config)
    assert info["notices"] and info["notices"][0]["key"].startswith("game_problem_")
    assert not run_rpg(game, TURKISH, config).success


def test_the_card_shows_the_game(tmp_path, config):
    game = mv_like(tmp_path / "My Game", "mv")
    info = RPGMAKER.inspect(game, config)
    assert info["ok"] and info["name"] == "The Lost Forest" and info["launcher"].endswith("Game.exe")
    run_rpg(game, TURKISH, config)
    assert RPGMAKER.has_translation(game, "turkish", config) and RPGMAKER.translated_languages(game, config) == ["turkish"]
    assert describe_game(str(game), config)["tl_languages"] == ["turkish"]  # the game card and `inspect`
    RPGMAKER.revert(game, config, "turkish")
    assert not RPGMAKER.has_translation(game, "turkish", config)


@pytest.mark.parametrize("programs, expected", [
    (["Game.exe", "Other.exe"], "Game.exe"),
    (["The Lost Forest.exe", "nwjc.exe", "nacl64.exe", "notification_helper.exe", "payload.exe"], "The Lost Forest.exe"),
    (["The Lost Forest.exe", "Config.exe", "unins000.exe"], "The Lost Forest.exe"),
    (["One.exe", "Two.exe"], ""),  # a guess could start the wrong program
    (["nwjc.exe"], ""),
])
def test_a_renamed_game_can_be_started(programs, expected, tmp_path, config):
    game = mv_like(tmp_path / "My Game", "mv")
    (game / "Game.exe").unlink()
    for name in programs:
        (game / name).write_bytes(b"x")
    assert RPGMAKER.inspect(game, config)["launcher"] == (str(game / expected) if expected else "")


@pytest.mark.parametrize("programs, expected", [
    (["Game", "nw", "chrome_crashpad_handler"], "Game"),
    (["nw", "nwjc", "nacl_helper", "payload"], "nw"),
    (["The Lost Forest", "chrome_crashpad_handler", "nacl_helper_bootstrap"], "The Lost Forest"),
    (["Forest v1.2", "libffmpeg.so", "libnode.so.1", "nacl_irt_x86_64.nexe"], "Forest v1.2"),
    (["One", "Two"], ""),
])
def test_a_linux_game_is_started_with_its_own_program(programs, expected, tmp_path):
    game = mv_like(tmp_path / "My Game", "mv")
    (game / "Game.exe").unlink()
    (game / "LICENSE").write_text("text", encoding="utf-8")
    for name in programs:
        (game / name).write_bytes(b"\x7fELF" + b"\0" * 16)
    assert find_launcher(game, "linux") == (str(game / expected) if expected else "")
    assert find_launcher(game, "win32") == ""


def test_a_windows_game_keeps_its_program_on_linux(tmp_path):
    game = mv_like(tmp_path / "My Game", "mv")
    assert find_launcher(game, "linux") == str(game / "Game.exe")


def test_revert_without_a_translation_says_so(tmp_path, config):
    with pytest.raises(RunFailed):
        RPGMAKER.revert(mv_like(tmp_path / "My Game", "mv"), config, "turkish")


def test_only_the_matching_parser_runs(tmp_path, config, monkeypatch):
    from src.games.rpgmaker.parsers.ruby_parser import RubyParser

    monkeypatch.setattr(RubyParser, "extract_text", lambda self, path: pytest.fail(f"Ruby reader on {path}"))
    assert run_rpg(mv_like(tmp_path / "My Game", "mv"), TURKISH, config).success


def test_the_app_finds_the_module(tmp_path):
    game = mv_like(tmp_path / "My Game", "mv")
    assert registry.detect_game(game)[0].game_type == "rpgmaker"
    assert registry.load_module("rpgmaker") is RPGMAKER


def test_options_fit_the_pages():
    options = RPGMAKER.options()
    assert [option.id for option in options if option.place == "run"] == [
        "auto_wordwrap", "translate_notes", "plugin_js_ui_extraction"]


@pytest.mark.parametrize("kind", GAMES)
def test_the_card_names_the_engine_once(kind, tmp_path, config):

    info = describe_game(str(GAMES[kind](tmp_path / "My Game")), config)
    assert info["engine_label"]
    values = [value for row in info["facts"] for value in row]
    assert info["engine_label"] not in values
    assert all(len(row) == 2 for row in info["facts"])  # a name and its value: what the card draws
