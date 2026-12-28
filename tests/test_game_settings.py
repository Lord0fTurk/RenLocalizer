"""Settings, caches and run state of the different engines stay apart."""

import json
from unittest.mock import MagicMock

import pytest

import src.utils.path_manager as path_manager
from src.utils.config import ConfigManager
from src.utils.path_manager import translation_cache_file
from test_secret_store import MemoryBackend
from src.utils.secret_store import SecretStore


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setattr(path_manager, "get_data_path", lambda: tmp_path)
    return ConfigManager()


def _reload():
    return ConfigManager()


def test_renpy_cache_path_is_unchanged(config, tmp_path):
    game = tmp_path / "MyGame"
    game.mkdir()
    assert translation_cache_file(config, str(game), None, "turkish") == str(
        tmp_path / "cache" / "MyGame" / "turkish" / "translation_cache.json")


def test_other_games_use_their_own_cache_folder(config, tmp_path):
    game = tmp_path / "MyGame"
    game.mkdir()
    assert translation_cache_file(config, str(game), None, "turkish", game_type="godot") == str(
        tmp_path / "cache" / "@godot" / "MyGame" / "turkish" / "translation_cache.json")


def test_a_project_name_cannot_reach_another_engines_cache(config, tmp_path):
    game = tmp_path / "@godot"
    game.mkdir()
    assert "@godot" not in translation_cache_file(config, str(game), None, "turkish").replace(str(game), "")


def test_options_are_kept_per_engine(config):
    config.set_game_option("unity", "patch_loose_files", True)
    config.set_game_option("godot", "bilingual_mode", True)
    config.save_config()
    loaded = _reload()
    assert loaded.game_options("unity") == {"patch_loose_files": True}
    assert loaded.game_options("godot") == {"bilingual_mode": True}
    assert loaded.game_options("rpgmaker") == {}


def test_unknown_game_options_survive_a_save(config, tmp_path):
    config.save_config()
    path = tmp_path / "config.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["game_settings"] = {"unity": {"from_a_newer_version": 3}, "broken": "text"}
    path.write_text(json.dumps(data), encoding="utf-8")
    loaded = _reload()
    loaded.save_config()
    assert json.loads(path.read_text(encoding="utf-8"))["game_settings"]["unity"] == {"from_a_newer_version": 3}
    assert loaded.game_options("broken") == {}


def test_changing_a_game_option_is_autosaved(config):
    config.save_config()
    config.set_game_option("unity", "x", 1)
    assert config.save_if_changed() is True


def test_godot_key_goes_to_the_vault(config, tmp_path):
    backend = MemoryBackend()
    config.secret_store = SecretStore(backend=backend)
    config.set_game_option("godot", "pck_key", "ab" * 32)
    config.save_config()
    text = (tmp_path / "config.json").read_text(encoding="utf-8")
    assert "ab" * 32 not in text
    assert config.game_options("godot")["pck_key"] == "ab" * 32
    config.set_game_option("godot", "pck_key", "")
    config._load_secrets_from_vault()
    assert config.game_options("godot")["pck_key"] == "ab" * 32


def test_settings_snapshot_keeps_games(config):
    from src.backend.settings_backend import SettingsBackend

    config.set_game_option("unity", "x", 1)
    config.app_settings.game_type_overrides = {"c:/game": "unity"}
    SettingsBackend(config, MagicMock()).save_settings()
    assert config.game_options("unity") == {"x": 1}
    assert config.app_settings.game_type_overrides == {"c:/game": "unity"}


def test_factory_reset_covers_every_game(config, tmp_path):
    from src.backend.settings_backend import SettingsBackend

    for name in ("cache/@godot/a.json", "runs/@unity/a.json"):
        (tmp_path / name).parent.mkdir(parents=True)
        (tmp_path / name).write_text("{}", encoding="utf-8")
    config.set_game_option("unity", "x", 1)
    SettingsBackend(config, MagicMock()).factory_reset()
    assert config.game_options("unity") == {}
    assert not (tmp_path / "runs").exists() and not (tmp_path / "cache" / "@godot").exists()


def test_renpy_module_counts_and_finds_translations(tmp_path, config):
    from src.games.renpy.module import RENPY

    game = tmp_path / "MyGame" / "game"
    (game / "tl" / "turkish").mkdir(parents=True)
    (game / "script.rpy").write_text('label start:\n    "Good morning to you."\n    "How are you today?"\n', encoding="utf-8")
    assert RENPY.count_lines(tmp_path / "MyGame", config) == 2
    assert RENPY.has_translation(tmp_path / "MyGame", "turkish", None) is False
    (game / "tl" / "turkish" / "script.rpy").write_text("# x\n", encoding="utf-8")
    assert RENPY.has_translation(tmp_path / "MyGame", "turkish", None) is True
    assert RENPY.has_translation(tmp_path / "MyGame" / "game" / "tl" / "turkish", "turkish", None) is True
