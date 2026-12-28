# -*- coding: utf-8 -*-
"""Ren'Py as the app sees it."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from src.games.base import (
    Choice, GameModule, GameSession, OptionSpec, RevertResult, RunContext, ToolContext, ToolResult, ToolSpec,
)
from src.games.renpy.guard import RENPY_GUARD
from src.utils.path_manager import resolve_project_root, unwrap_mac_app


_OPTIONS = (
    OptionSpec("output_mode", "choice", ("dash_output", "Output"), default="hybrid", place="developer", choices=(
        Choice("native", ("mode_native_btn", "Native TLID"),
               ("output_mode_hint", "Fastest native mode. If interface or quest texts stay untranslated, try Hybrid first.")),
        Choice("hybrid", ("mode_hybrid_btn", "Hybrid"),
               ("desc_hybrid_mode", "Native TLID for dialogues + lightweight strings.json for Python/UI text only."),
               recommended=True),
        Choice("strings", ("mode_strings_btn", "Standard (strings.json)"),
               ("desc_strings_mode", "Full runtime hook. Handles all text types.")),
    )),
    OptionSpec("scan_engine_common", "switch", ("engine_common_title", "Translate Ren'Py engine UI (renpy/common)"),
               ("dash_engine_ui_hint", "Also translate the rest of Ren'Py's own texts (renpy/common)."),
               default=False, place="developer"),
    OptionSpec("activate_language_on_launch", "switch",
               ("activate_language_title", "Start the game in the translated language"),
               ("activate_language_desc", "Adds a small file to game/ that switches the game to the target language."),
               default=True),
    OptionSpec("delete_rpa_after_extract", "switch", ("delete_rpa_title", "Delete .rpa archives after extraction"),
               ("delete_rpa_desc", "Removes each archive once its files are extracted to game/."), default=True),
    OptionSpec("translate_character_names", "switch",
               ("translate_character_names_title", "Translate Character & Speaker Names"),
               ("translate_character_names_desc", "Extracts and translates Character('Name') definitions."), default=False),
    OptionSpec("enable_rpyc_reader", "switch", ("rpyc_reader_title", "RPYC AST Reader"),
               ("rpyc_reader_desc", "Reads compiled .rpyc files directly."), default=True, place="developer"),
)


class RenPyModule(GameModule):
    id = "renpy"
    label = "Ren'Py"
    guard = RENPY_GUARD
    keeps_record = False

    def options(self) -> Tuple[OptionSpec, ...]:
        return _OPTIONS

    # Ren'Py's options were there before the other engines: they keep their place in the settings.
    @staticmethod
    def _section(config: Any, option: OptionSpec) -> Any:
        return config.app_settings if hasattr(config.app_settings, option.id) else config.translation_settings

    def option_value(self, config: Any, option: OptionSpec) -> Any:
        return option.clean(getattr(self._section(config, option), option.id, option.default))

    def set_option(self, config: Any, option: OptionSpec, value: Any) -> None:
        setattr(self._section(config, option), option.id, value)

    def run_options(self, config: Any) -> Dict[str, Any]:
        return {
            "auto_unren": config.app_settings.unren_auto_download,
            "include_deep_scan": config.translation_settings.enable_deep_scan,
            "include_rpyc": config.translation_settings.enable_rpyc_reader,
        }

    def run_path(self, selected: Path, root: Path) -> Path:
        """The selected path itself (launcher, game/ or tl/ folder), unless the game is deeper inside."""
        selected = Path(unwrap_mac_app(str(selected)))
        folder = selected if selected.is_dir() else selected.parent
        return selected if folder == root or root in folder.parents else root

    def inspect(self, path: Path, config: Any) -> Dict[str, Any]:
        from src.games.renpy.project_info import inspect_project
        return inspect_project(
            str(path),
            rpa_extraction=bool(config.app_settings.unren_auto_download),
            rpyc_reader=bool(config.translation_settings.enable_rpyc_reader))

    def count_lines(self, path: Path, config: Any) -> Optional[int]:
        """What the parser finds: a slight overcount, technical text is dropped later."""
        from src.games.renpy.extract.parser import RenPyParser
        folder = Path(resolve_project_root(str(path))) / "game"
        if not folder.is_dir():
            return None
        results = RenPyParser().extract_combined(
            str(folder), include_rpy=True, include_rpyc=bool(config.translation_settings.enable_rpyc_reader),
            include_deep_scan=False)
        return sum(len(found) for found in results.values())

    def has_translation(self, path: Path, language: str, config: Any) -> bool:
        from src.games.renpy.write.backup import has_existing_tl_files
        if "tl" in [part.lower() for part in path.parts[-2:]]:
            return has_existing_tl_files(path)
        return bool(language) and has_existing_tl_files(Path(resolve_project_root(str(path))) / "game" / "tl" / language)

    def tools(self) -> Tuple[ToolSpec, ...]:
        from src.games.renpy.tools.toolbox import TOOLS
        return TOOLS

    def run_tool(self, action_id: str, ctx: ToolContext, language: str = "") -> ToolResult:
        from src.games.renpy.tools.toolbox import run
        return run(action_id, ctx, language)

    def revert(self, path: Path, config: Any, language: str = "") -> RevertResult:
        from src.games.renpy.write.revert import revert_translation
        return revert_translation(path, config, language)

    def editor_source(self, path: Path, config: Any) -> Any:
        from src.games.renpy.editor_source import RenPyEditorSource
        return RenPyEditorSource(self, path, config)

    def open(self, ctx: RunContext) -> GameSession:
        from src.games.renpy.session import RenPySession
        return RenPySession(ctx)


RENPY = RenPyModule()
