# -*- coding: utf-8 -*-
"""Tests for opt-in scan_engine_common and strict renpy/common filtering."""

from pathlib import Path

from PyQt6.QtGui import QGuiApplication

from src.backend.app_backend import AppBackend
from src.core.pipeline.orchestrator import TranslationPipeline
from src.core.translators.manager import TranslationManager
from src.utils.config import ConfigManager, TranslationSettings


def _make_sample_project(tmp_path: Path) -> Path:
    proj = tmp_path / "SampleGame"
    game_dir = proj / "game"
    common_dir = proj / "renpy" / "common"
    game_dir.mkdir(parents=True)
    common_dir.mkdir(parents=True)

    (game_dir / "script.rpy").write_text('label start:\n    "Hello player."\n', encoding="utf-8")
    # Player-facing common file with both _() marked and unmarked strings
    (common_dir / "00layout.rpy").write_text(
        'init python:\n'
        '    _quit_msg = _("Are you sure you want to quit?")\n'
        '    _internal = "layout_debug_flag"\n',
        encoding="utf-8",
    )
    # Confirmation texts every player meets: translated even with the option off
    (common_dir / "00gui.rpy").write_text(
        'init python:\n    gui.DELETE_SAVE = _("Are you sure you want to delete this save?")\n', encoding="utf-8"
    )
    # SDK/dev files that should always be skipped even when scan_engine_common=True
    (common_dir / "00build.rpy").write_text(
        'init python:\n    _x = _("Build Distribution")\n', encoding="utf-8"
    )
    (common_dir / "00updater.rpy").write_text(
        'init python:\n    _u = _("Checking for updates")\n', encoding="utf-8"
    )
    return proj


def test_scan_engine_common_defaults_false():
    assert TranslationSettings().scan_engine_common is False


def test_app_backend_scan_engine_common_property_round_trips(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("RENLOCALIZER_SKIP_STARTUP_UPDATE_CHECK", "1")
    monkeypatch.setattr(AppBackend, "_init_system_tray", lambda self: None)
    QGuiApplication.instance() or QGuiApplication([])
    backend = AppBackend()
    backend.config.config_path = str(tmp_path / "config.json")
    backend.scanEngineCommon = False

    signals = []
    backend.scanEngineCommonChanged.connect(lambda: signals.append(backend.scanEngineCommon))

    assert backend.scanEngineCommon is False
    backend.scanEngineCommon = True
    assert backend.scanEngineCommon is True
    assert backend.config.translation_settings.scan_engine_common is True
    assert signals == [True]


def _read_tl_text(proj: Path) -> str:
    tl_dir = proj / "game" / "tl" / "turkish"
    return "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in tl_dir.rglob("*.rpy")
    )


def test_renpy_common_reduced_by_default_and_strictly_filtered_when_enabled(tmp_path: Path):
    proj_off = _make_sample_project(tmp_path / "off")

    # 1. Default (scan_engine_common=False): only the confirmation and save texts.
    cfg_off = ConfigManager(str(tmp_path / "cfg_off.json"))
    cfg_off.data_dir = str(tmp_path / "data_off")
    cfg_off.translation_settings.scan_engine_common = False
    cfg_off.translation_settings.enable_rpyc_reader = False
    cfg_off.translation_settings.enable_deep_scan = False

    pipe_off = TranslationPipeline(cfg_off, TranslationManager(cfg_off))
    pipe_off.configure(str(proj_off), "turkish", "en")
    assert pipe_off._run_translate_command(str(proj_off)) is True
    tl_text_off = _read_tl_text(proj_off)
    assert "Hello player." in tl_text_off
    assert "Are you sure you want to delete this save?" in tl_text_off
    assert "Are you sure you want to quit?" not in tl_text_off
    assert "Build Distribution" not in tl_text_off

    # 2. Enabled (scan_engine_common=True): only player-facing _() strings kept; SDK files skipped.
    proj_on = _make_sample_project(tmp_path / "on")
    cfg_on = ConfigManager(str(tmp_path / "cfg_on.json"))
    cfg_on.data_dir = str(tmp_path / "data_on")
    cfg_on.translation_settings.scan_engine_common = True
    cfg_on.translation_settings.enable_rpyc_reader = False
    cfg_on.translation_settings.enable_deep_scan = False

    pipe_on = TranslationPipeline(cfg_on, TranslationManager(cfg_on))
    pipe_on.configure(str(proj_on), "turkish", "en")
    assert pipe_on._run_translate_command(str(proj_on)) is True
    tl_text_on = _read_tl_text(proj_on)
    assert "Hello player." in tl_text_on
    assert "Are you sure you want to quit?" in tl_text_on
    assert "layout_debug_flag" not in tl_text_on
    assert "Build Distribution" not in tl_text_on
    assert "Checking for updates" not in tl_text_on
