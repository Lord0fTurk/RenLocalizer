"""A computer that lacks an engine's library: the app opens and says so."""

import importlib.util

import pytest

import src.games.registry as registry
from src.games.describe import describe_game
from src.utils.config import ConfigManager


@pytest.fixture
def without_unitypy(monkeypatch):
    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec",
                        lambda name, *a, **k: None if name == "UnityPy" else real(name, *a, **k))


def _unity_game(folder):
    data = folder / "Game_Data"
    (data / "Managed").mkdir(parents=True)
    (data / "globalgamemanagers").write_bytes(b"\0" * 64)
    (folder / "Game.exe").write_bytes(b"MZ")
    (folder / "UnityPlayer.dll").write_bytes(b"MZ")
    return folder


def test_the_engine_reports_the_missing_part(tmp_path, without_unitypy):
    (match,) = registry.detect_game(_unity_game(tmp_path))
    assert (match.game_type, match.problem) == ("unity", "game_problem_platform")


def test_the_game_is_shown_but_not_opened(tmp_path, without_unitypy, monkeypatch):
    monkeypatch.setattr(registry, "load_module", lambda kind: pytest.fail("the engine was loaded"))
    config = ConfigManager(config_file=str(tmp_path / "config.json"))
    info = describe_game(str(_unity_game(tmp_path)), config)
    assert not info["ok"]
    assert [notice["key"] for notice in info["notices"]] == ["game_problem_platform"]
    assert config.get_ui_text("game_problem_platform") != "game_problem_platform"


def test_nothing_is_reported_when_everything_is_there(tmp_path):
    (match,) = registry.detect_game(_unity_game(tmp_path))
    assert match.problem == ""
