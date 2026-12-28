# -*- coding: utf-8 -*-
"""Tests for advanced font manager: uGUI override, and presets."""

from pathlib import Path

from src.games.unity.hook_layout import AUTOTRANSLATOR_CONFIG
from src.games.unity.hook_manager.font_bootstrap import FontBootstrap


def test_inject_font_wires_ugui_override_font(tmp_path: Path) -> None:
    game_dir = tmp_path / "game"
    game_dir.mkdir()

    success = FontBootstrap.inject_font(
        game_dir,
        target_lang="tr",
        override_font="Comic Sans MS",
        tmp_override_font="Arial",
    )
    assert success is True

    ini_path = game_dir / AUTOTRANSLATOR_CONFIG
    assert ini_path.is_file()
    content = ini_path.read_text(encoding="utf-8-sig")

    assert "OverrideFont=Comic Sans MS" in content
    assert "OverrideFontTextMeshPro=Arial" in content
    assert "Endpoint=" in content
    assert "Language=tr" in content
