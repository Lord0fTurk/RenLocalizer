"""Settings most people never need wait behind the developer settings. The
interface says so, and one that was changed earlier stays in sight."""
import pytest

from test_game_backend import backend  # noqa: F401  (fixture)

HIDDEN = {
    "renpy": {"output_mode", "scan_engine_common", "enable_rpyc_reader"},
    "unity": {"harvest_assets", "harvest_code", "harvest_streaming", "harvest_localization", "harvest_memory_guard",
              "harvest_isolated", "harvest_split_data_lines", "ignore_engine_placeholders", "ignore_rules",
              "rtl_static_shaping", "bilingual_template"},
    "godot": {"gdre_path", "length_limits", "rtl_static_shaping", "bilingual_template"},
    "rpgmaker": {"translate_comments", "wordwrap_limit_standard", "wordwrap_limit_portrait", "regex_blacklist",
                 "mv_mz_patch_mode"},
}


def _shown(backend, engine):  # noqa: F811
    return {option["id"] for option in backend.game.settingsOptions(engine)}


@pytest.mark.parametrize("engine", sorted(HIDDEN))
def test_technical_engine_options_are_hidden_until_asked_for(backend, engine):  # noqa: F811
    backend.config.app_settings.developer_mode = False
    simple = _shown(backend, engine)
    backend.config.app_settings.developer_mode = True
    assert _shown(backend, engine) - simple == HIDDEN[engine]
    assert simple


def test_a_changed_technical_option_stays_visible(backend):  # noqa: F811
    backend.config.app_settings.developer_mode = False
    backend.game.setOption("renpy", "output_mode", "strings")
    backend.game.setOption("godot", "rtl_static_shaping", False)
    assert "output_mode" in _shown(backend, "renpy")
    assert _shown(backend, "godot") & HIDDEN["godot"] == {"rtl_static_shaping"}


def test_shared_advanced_settings_follow_the_same_rule(backend):  # noqa: F811
    from src.backend.settings_backend import ADVANCED_SETTINGS

    settings = backend.config.translation_settings
    backend.config.app_settings.developer_mode = False
    assert backend.shownAdvanced() == []
    settings.ai_temperature = 0.9
    settings.max_concurrent_threads = 3
    assert sorted(backend.shownAdvanced()) == ["ai_temperature", "max_concurrent_threads"]
    backend.config.app_settings.developer_mode = True
    assert sorted(backend.shownAdvanced()) == sorted(ADVANCED_SETTINGS)
    assert all(hasattr(settings, name) for name in ADVANCED_SETTINGS)


def test_the_note_about_hidden_settings_shows_until_it_is_dismissed(backend):  # noqa: F811
    assert backend.advancedNote is True
    backend.developerMode = True
    assert backend.advancedNote is False
    backend.developerMode = False
    backend.dismissAdvancedNote()
    assert backend.advancedNote is False
    assert backend.config.app_settings.advanced_note_seen is True


def test_the_window_keeps_its_last_size(backend, monkeypatch, tmp_path):  # noqa: F811
    from src.utils.config import AppSettings, ConfigManager

    # The fixture's config never writes; this one does, into its own folder
    monkeypatch.setattr(backend, "config", ConfigManager(config_file=str(tmp_path / "config.json")))

    assert (AppSettings().window_width, AppSettings().window_height) == (860, 680)
    backend.saveWindowSize(1200, 800)
    assert (backend.windowWidth, backend.windowHeight) == (1200, 800)
    backend.persistSettingsOnExit()
    next_start = ConfigManager(config_file=str(tmp_path / "config.json")).app_settings
    assert (next_start.window_width, next_start.window_height) == (1200, 800)
    # a damaged or absurd value never makes a window nobody can use
    broken = AppSettings(window_width="x", window_height=5)
    assert (broken.window_width, broken.window_height) == (860, 680)
