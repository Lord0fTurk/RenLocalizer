# -*- coding: utf-8 -*-
"""The game part of the QML bridge: which game it is, and the options that belong to it."""
import json
import os
import sys
import time
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QApplication

import src.games.registry as registry
from src.games.describe import describe_game
from src.games.detection import Detection
from game_samples import renpy as renpy_game, unity as unity_game

LOCALES = sorted((Path(__file__).resolve().parent.parent / "locales").glob("*.json"))
MODULES = [registry.load_module(game) for game in registry.GAME_TYPES if registry.is_available(game)]


@pytest.fixture
def backend(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication(sys.argv[:1])
    from src.backend.app_backend import AppBackend

    b = AppBackend(parent=app)
    monkeypatch.setattr(b.config, "save_config", lambda *a, **k: True)
    b.config.app_settings.recent_projects = []
    b.config.app_settings.game_type_overrides = {}
    yield b


def _until(condition):
    end = time.time() + 60
    while not condition() and time.time() < end:
        QApplication.processEvents()
        time.sleep(0.01)
    assert condition()


def _select(backend, path):
    backend.setProjectPath(str(path))
    _until(lambda: backend.projectInfo.get("path") == str(path))


def _keys_of(module):
    for option in module.options():
        yield option.title[0]
        if option.hint[0]:
            yield option.hint[0]
        for choice in option.choices:
            yield choice.title[0]
            if choice.hint[0]:
                yield choice.hint[0]


@pytest.mark.parametrize("path", LOCALES, ids=lambda path: path.stem)
def test_options_of_every_game_have_locale_keys(path):
    texts = json.loads(path.read_text(encoding="utf-8-sig"))
    assert [key for module in MODULES for key in _keys_of(module) if not texts.get(key)] == []


@pytest.mark.parametrize("path", LOCALES, ids=lambda path: path.stem)
def test_every_answer_about_a_game_has_a_text(path):
    texts = json.loads(path.read_text(encoding="utf-8-sig"))
    keys = ["game_problem_godot_key", "game_problem_godot_custom", "game_problem_rgss_archive",
            "game_problem_wolf_archive", "game_not_recognized", "game_unsupported", "game_not_available",
            "game_several", "games_filter"]
    assert [key for key in keys if not texts.get(key)] == []
    assert "{engine}" in texts["game_unsupported"] and "{engine}" in texts["game_not_available"]


@pytest.mark.parametrize("module", MODULES, ids=lambda module: module.id)
def test_at_most_four_run_options(module):
    assert len([o for o in module.options() if o.place == "run"]) <= 4
    assert len({o.id for o in module.options()}) == len(module.options())


def test_the_selected_game_is_named_and_ready(backend, tmp_path):
    _select(backend, renpy_game(tmp_path / "Game A"))
    assert backend.game.info["type"] == "renpy"
    assert backend.game.info["label"] == "Ren'Py"
    assert backend.game.ready is True
    assert [o["id"] for o in backend.game.runOptions] == []        # Ren'Py asks nothing


def test_translate_is_disabled_without_a_game(backend, tmp_path):
    folder = tmp_path / "Holiday photos"
    folder.mkdir()
    started = []
    backend.translationStarted.connect(lambda: started.append(1))
    _select(backend, folder)
    assert backend.game.ready is False
    assert [n["key"] for n in backend.projectInfo["notices"]] == ["game_not_recognized"]
    backend.startTranslation()
    assert started == [] and not backend.isTranslating


def test_starting_before_the_scan_is_done_checks_the_game_itself(backend, tmp_path, monkeypatch):
    folder = tmp_path / "Holiday photos"
    folder.mkdir()
    monkeypatch.setattr(backend, "_start_pipeline_translation", lambda: pytest.fail("started without a game"))
    backend.setProjectPath(str(folder))
    backend.startTranslation()
    assert not backend.isTranslating


def test_an_unsupported_engine_is_named(backend, tmp_path):
    folder = tmp_path / "Shooter"
    (folder / "Engine" / "Binaries").mkdir(parents=True)
    _select(backend, folder)
    notice = backend.projectInfo["notices"][0]
    assert (notice["key"], notice["engine"]) == ("game_unsupported", "Unreal Engine")


def test_an_engine_without_a_module_is_recognised_but_not_started(backend, tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "_MODULES", {"renpy": registry._MODULES["renpy"]})
    _select(backend, unity_game(tmp_path / "Game U"))
    assert backend.game.info["type"] == "unity"
    assert backend.game.ready is False
    assert backend.projectInfo["notices"][0]["key"] == "game_not_available"


def _two_matches(monkeypatch, folder):
    found = [Detection("renpy", "Ren'Py", folder), Detection("unity", "Unity", folder)]
    monkeypatch.setattr(registry, "detect_game", lambda path, override="":
                        ([d for d in found if d.game_type == override] or found) if Path(path) == folder else [])


def test_two_matches_open_the_question_once(backend, tmp_path, monkeypatch):
    folder = renpy_game(tmp_path / "Game B")
    _two_matches(monkeypatch, folder)
    asked = []
    backend.game.chooseRequested.connect(lambda: asked.append(1))
    _select(backend, folder)
    assert asked == [1] and backend.game.ready is False
    assert [c["type"] for c in backend.game.choices] == ["renpy", "unity"]
    gen = backend._project_info_gen
    backend.refreshProjectInfo()
    _until(lambda: backend._project_info_shown > gen)
    assert asked == [1]


def test_the_answer_is_remembered_for_the_folder(backend, tmp_path, monkeypatch):
    folder = renpy_game(tmp_path / "Game C")
    _two_matches(monkeypatch, folder)
    _select(backend, folder)
    backend.game.chooseGame("renpy")
    _until(lambda: backend.game.ready)
    assert list(backend.config.app_settings.game_type_overrides.values()) == ["renpy"]
    asked = []
    backend.game.chooseRequested.connect(lambda: asked.append(1))
    _select(backend, tmp_path)
    _select(backend, folder)
    assert backend.game.ready and backend.game.info["type"] == "renpy" and asked == []
    backend.game.chooseGame("")
    assert backend.config.app_settings.game_type_overrides == {}


def test_an_old_scan_result_is_ignored(backend, tmp_path):
    first, second = renpy_game(tmp_path / "Game D"), tmp_path / "Holiday photos"
    second.mkdir()
    backend.setProjectPath(str(first))
    backend.setProjectPath(str(second))
    _until(lambda: backend.projectInfo.get("path") == str(second))
    for _ in range(30):
        QApplication.processEvents()
        time.sleep(0.01)
    assert backend.projectInfo["path"] == str(second) and backend.game.ready is False


def test_a_game_one_folder_deeper_is_run_from_there(backend, tmp_path):
    game = renpy_game(tmp_path / "Downloaded" / "Game E")
    _select(backend, tmp_path / "Downloaded")
    assert backend.game.ready and Path(backend.game.run_path()) == game


def test_the_launcher_stays_the_path_of_a_renpy_run(backend, tmp_path):
    game = renpy_game(tmp_path / "Game F")
    launcher = game / "Game.exe"
    launcher.write_bytes(b"MZ")
    _select(backend, launcher)
    assert backend.game.run_path() == str(launcher)


def test_options_write_the_settings_renpy_always_had(backend, tmp_path):
    _select(backend, renpy_game(tmp_path / "Game G"))
    seen = []
    backend.game.valuesChanged.connect(lambda: seen.append(1))
    backend.game.setOption("renpy", "output_mode", "hybrid")
    backend.game.setOption("renpy", "scan_engine_common", True)
    backend.game.setOption("renpy", "delete_rpa_after_extract", False)
    assert backend.config.translation_settings.output_mode == "hybrid"
    assert backend.config.translation_settings.scan_engine_common is True
    assert backend.config.app_settings.delete_rpa_after_extract is False
    assert backend.game.values["renpy"]["output_mode"] == "hybrid" and seen
    backend.game.setOption("renpy", "output_mode", "nonsense")
    backend.game.setOption("renpy", "no_such_option", 1)
    assert backend.config.translation_settings.output_mode == "hybrid"


def test_options_are_locked_while_translating(backend, tmp_path):
    _select(backend, renpy_game(tmp_path / "Game H"))
    backend.game.setOption("renpy", "output_mode", "native")
    backend._is_translating = True
    backend.game.setOption("renpy", "output_mode", "hybrid")
    backend.game.chooseGame("unity")
    assert backend.config.translation_settings.output_mode == "native"
    assert backend.config.app_settings.game_type_overrides == {}
    backend._is_translating = False


def test_expert_options_need_the_developer_mode(backend, monkeypatch):
    from src.games.base import OptionSpec
    from src.games.renpy.module import RENPY

    extra = OptionSpec("x", "switch", ("a", "A"), place="developer")
    monkeypatch.setattr(type(RENPY), "options", lambda self: (extra,))
    backend.config.app_settings.developer_mode = False
    assert backend.game.settingsOptions("renpy") == []
    backend.config.app_settings.developer_mode = True
    assert [o["id"] for o in backend.game.settingsOptions("renpy")] == ["x"]


def test_the_shared_option_list_names_no_engine():
    qml = Path(__file__).resolve().parent.parent / "src" / "gui" / "qml"
    text = (qml / "components" / "GameOptions.qml").read_text(encoding="utf-8").lower()
    assert [name for name in ("ren'py", "renpy", "unity", "godot", "rpg") if name in text] == []


def test_values_of_an_engine_are_checked_against_its_options():
    from src.games.base import Choice, OptionSpec

    mode = OptionSpec("m", "choice", ("a", "A"), default="x", choices=(Choice("x", ("a", "A")), Choice("y", ("b", "B"))))
    assert [mode.clean(v) for v in ("y", "z", None, 3)] == ["y", "x", "x", "x"]
    assert OptionSpec("s", "switch", ("a", "A"), default=True).clean("no") is True
    assert OptionSpec("n", "number", ("a", "A"), default=5).clean("12") == 12
    assert OptionSpec("n", "number", ("a", "A"), default=5).clean("many") == 5
    assert OptionSpec("t", "text", ("a", "A"), default="").clean(None) == ""


def test_the_editor_gets_the_selected_games_source(backend, tmp_path):
    folder = tmp_path / "vn"
    folder.mkdir()
    renpy_game(folder)
    backend._project_path = str(folder)
    backend._project_info = {}
    assert backend.game.editor_source().module.id == "renpy"     # before the background scan is done
    backend._project_info = describe_game(str(folder), backend.config)
    assert backend.game.editor_source().root == str(folder / "game")
    backend._project_info["matches"] = [{"type": "renpy", "label": ""}, {"type": "unity", "label": ""}]
    assert backend.game.editor_source() is None                  # not chosen yet
    backend._project_path = ""
    assert backend.game.editor_source() is None
