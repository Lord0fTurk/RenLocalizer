# -*- coding: utf-8 -*-
"""Which fonts the translated game uses, from the font options."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, Optional

from src.games.base import RunFailed
from src.games.unity.engine_profiler import UnityGameProfile
from src.games.unity.hook_manager.font_bootstrap import FontBootstrap
from src.games.unity.hook_manager.font_names import font_family
from src.games.unity.hook_manager.font_provisioner import FontProvisioner
from src.games.unity.hook_manager.glyph_coverage import analyze_coverage, tmp_bundle_codepoints
from src.games.unity.hook_manager.system_fonts import default_system_font, is_installed
from src.games.unity.progress import ProgressCallback, emit


def chosen_fonts(options: Dict[str, Any], config: Any, log) -> tuple[Optional[str], str]:
    """(TextMeshPro font or None for automatic, uGUI font or "" for the game's own)."""
    mode = options.get("font_mode", "auto")
    if mode == "system":
        name = str(options.get("font_name") or "").strip() or "Arial"
        return name, name
    if mode == "file":
        try:
            family = font_family(str(options.get("font_path") or ""))
        except (OSError, ValueError) as exc:
            raise RunFailed(config.get_ui_text("unity_font_unreadable").replace("{error}", str(exc))) from exc
        if is_installed(family):
            return family, family
        log("warning", config.get_ui_text("unity_font_not_installed").replace("{name}", family))
        return None, family
    return None, ""


def set_up_fonts(profile: UnityGameProfile, language: str, source_language: str, texts: Iterable[str],
                 options: Dict[str, Any], config: Any, log, report: ProgressCallback) -> None:
    """Fallback font and XUnity's settings. Raises OSError when the settings cannot be written."""
    root, texts = profile.game_path, list(texts)
    tmp_font, ugui_font = chosen_fonts(options, config, log)
    # IL2CPP games cannot load a font bundle; they get a system font instead.
    bundle: Optional[Path] = (
        None if profile.is_il2cpp else FontProvisioner.provision(root, profile.unity_version, report))
    available = tmp_bundle_codepoints(bundle) if bundle else None
    if tmp_font is None and available is not None:
        missing = analyze_coverage(texts, available).missing
        # The override replaces every font of the game, which a missing heart or arrow is not worth.
        if any(char.isalpha() for char in missing):
            tmp_font = default_system_font(language, profile.is_linux_build)
    if not FontBootstrap.inject_font(
            root, target_lang=language, source_lang=source_language, tmp_override_font=tmp_font,
            preferred_bundle=bundle, override_font=ugui_font, is_il2cpp=profile.is_il2cpp,
            linux=profile.is_linux_build):
        raise OSError("AutoTranslatorConfig.ini")
    if bundle is None or tmp_font:      # a font of the system draws every text: the bundle's gaps do not show
        return
    if available is None:
        emit(report, "font.coverage_unknown", name=bundle.name)
        return
    covered = analyze_coverage(texts, available)
    if covered.is_complete:
        emit(report, "font.coverage_ok", count=covered.required, name=bundle.name)
    else:
        emit(report, "font.coverage_missing", name=bundle.name, count=len(covered.missing),
             uses=covered.missing_uses, chars=covered.sample())
