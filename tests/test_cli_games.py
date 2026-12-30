"""The CLI on every kind of game."""

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest

import src.cli_main as cli
import src.games.registry as registry
from game_samples import godot as godot_game, mz as mz_game, renpy as renpy_game, unity as unity_game
from src.games.detection import Detection


@pytest.fixture
def run(monkeypatch, capsys):
    started = []

    class FakeRunner:
        def __init__(self, config, manager):
            self.config = config

        def configure(self, module, path, **kwargs):
            started.append(SimpleNamespace(module=module, path=Path(path), config=self.config, **kwargs))

    class FakeWorker:
        def __init__(self, runner):
            pass
        start = stop = lambda self: None
        isRunning = lambda self: False
        wait = lambda self, _ms: None

    monkeypatch.setattr(cli, "GameRunner", FakeRunner)
    monkeypatch.setattr(cli, "CliHandler", lambda *a, **k: SimpleNamespace(succeeded=True, done=None))
    monkeypatch.setattr("src.pipeline.PipelineWorker", FakeWorker)
    monkeypatch.setattr(cli, "setup_engines", lambda config, *a: (config, None))
    monkeypatch.setattr(cli, "cleanup_stale_server", lambda: None)

    def go(*argv):
        started.clear()
        with mock.patch.object(sys, "argv", ["cli", *map(str, argv)]):
            code = cli.main()
        out = capsys.readouterr().out
        return SimpleNamespace(code=code, out=out, run=started[0] if started else None)
    return go


def _game(tmp_path, make, name="g"):
    folder = tmp_path / name
    folder.mkdir()
    make(folder)
    return folder


def test_cli_inspect_names_the_engine(run, tmp_path):
    result = run("inspect", _game(tmp_path, godot_game))
    assert "Godot" in result.out and result.run is None
    result = run("inspect", _game(tmp_path, renpy_game, "vn"))
    assert result.code == 0 and "Ren'Py" in result.out


def test_cli_inspect_of_no_game_fails(run, tmp_path):
    assert run("inspect", tmp_path).code == 1
    assert run("inspect", tmp_path / "missing").code == 1


def test_cli_two_matches_exits_2_and_lists_them(run, tmp_path, monkeypatch):
    both = [Detection("renpy", "Ren'Py", tmp_path), Detection("unity", "Unity", tmp_path)]
    real = registry.detect_game
    monkeypatch.setattr(registry, "detect_game", lambda path, override="": both if not override else real(path, override))
    for command in ("inspect", "translate"):
        result = run(command, tmp_path)
        assert result.code == 2 and result.run is None
        assert "Ren'Py" in result.out and "Unity" in result.out and "--game-type" in result.out


def test_cli_game_type_answers_the_question(run, tmp_path):
    result = run("translate", _game(tmp_path, renpy_game), "--game-type", "renpy")
    assert result.code == 0 and result.run.module.id == "renpy"


def test_cli_says_which_engine_is_not_ready(run, tmp_path, monkeypatch):
    monkeypatch.delitem(registry._MODULES, "rpgmaker")
    result = run("translate", _game(tmp_path, mz_game))
    assert result.code == 1 and result.run is None and "RPG Maker" in result.out


def test_cli_unknown_option_is_an_error(run, tmp_path):
    folder = _game(tmp_path, renpy_game)
    for option in ("colour=red", "output_mode=loud", "output_mode", "scan_engine_common=perhaps"):
        result = run("translate", folder, "--option", option)
        assert result.code == 2 and result.run is None, option
    assert "output_mode" in run("translate", folder, "--option", "colour=red").out


def test_cli_options_reach_the_run(run, tmp_path):
    result = run("translate", _game(tmp_path, renpy_game), "--option", "output_mode=native", "--option", "scan_engine_common=on")
    settings = result.run.config.translation_settings
    assert result.code == 0 and settings.output_mode == "native" and settings.scan_engine_common is True


def test_old_cli_flags_still_work(run, tmp_path):
    result = run(_game(tmp_path, renpy_game), "-t", "tr", "--no-extract-rpa", "--rpyc", "--no-language-init", "--deep-scan")
    assert result.code == 0 and result.run.target_language == "turkish"
    assert result.run.options == {"auto_unren": False, "include_deep_scan": True, "include_rpyc": True, "tl_mode": False}
    assert result.run.config.translation_settings.activate_language_on_launch is False


def test_a_tl_folder_is_translated_in_place(run, tmp_path):
    folder = _game(tmp_path, renpy_game) / "game" / "tl" / "turkish"
    folder.mkdir(parents=True)
    (folder / "script.rpy").write_text("translate turkish strings:\n", encoding="utf-8")
    result = run("translate", folder)
    assert result.run.options["tl_mode"] is True and result.run.path == folder


def test_renpy_flags_are_refused_for_other_engines(run, tmp_path):
    result = run("translate", _game(tmp_path, unity_game), "--rpyc")
    assert result.code == 2 and "--rpyc" in result.out and "Unity" in result.out


def test_cli_revert(run, tmp_path):
    folder = _game(tmp_path, renpy_game)
    assert run("revert", folder).code == 1                          # nothing of ours in it
    (folder / "game" / "zzz_turkish_language.rpy").write_text("# ours\n", encoding="utf-8")
    assert run("revert", folder).code == 0
    assert not (folder / "game" / "zzz_turkish_language.rpy").exists()
    assert run("revert", _game(tmp_path, unity_game, "u")).code == 1


def test_game_text_with_square_brackets_is_printed_and_the_run_ends(capsys):
    """Godot tags and folders such as "Game [v0.5]" are not Rich markup; a failed print left the CLI waiting for ever."""
    from src.pipeline.signals import Signal

    names = ("stage_changed", "progress_updated", "log_message", "finished", "show_warning")
    runner = SimpleNamespace(**{name: Signal() for name in names})
    handler = cli.CliHandler(runner)
    runner.stage_changed.emit("translating", "Stage [/i]")
    runner.progress_updated.emit(1, 2, "Wait[/b]")
    runner.log_message.emit("warning", "[b]Hello[/b] [player]")
    runner.show_warning.emit("Title [/x]", "Body [/y]")
    runner.finished.emit(SimpleNamespace(success=False, stats={}, message="D:/Game [v0.5]/[/z]"))
    out = capsys.readouterr().out
    assert handler.done.is_set()
    for text in ("Stage [/i]", "[b]Hello[/b] [player]", "Title [/x]", "Body [/y]", "D:/Game [v0.5]/[/z]"):
        assert text in out
