# -*- coding: utf-8 -*-
"""The Toolbox entries of Unity games."""
from __future__ import annotations

import shutil
from pathlib import Path

from src.games.base import RunFailed, ToolAction, ToolContext, ToolResult, ToolSpec
from src.pipeline.constants import RENPY_TO_API_LANG
from src.utils.path_manager import translation_cache_file

TOOLS = (
    ToolSpec("unity_restore", ("unity_restore_title", "Previous translation"),
             ("unity_restore_desc", "Puts back the translation from before the last from-scratch run."), "rotateCcw",
             (ToolAction("unity_restore", ("btn_unity_restore", "Restore"),
                         ("unity_restore_confirm", "Replace the translation in the game with the previous one?"),
                         needs_language=True, changes_game=True),)),
    ToolSpec("unity_font", ("unity_repair_title", "Repair fonts"),
             ("unity_repair_desc", "Sets up the fonts again. For empty boxes instead of letters."), "type",
             (ToolAction("unity_font", ("btn_unity_font", "Repair fonts"), needs_language=True, changes_game=True),), symptom=("symptom_font", "Letters appear as squares or empty boxes")),
    ToolSpec("unity_export", ("unity_export_title", "Share the translation"),
             ("unity_export_desc", "Makes a patch package that players copy into their game."), "packageBox",
             (ToolAction("unity_export", ("btn_unity_export", "Create patch"), needs_language=True),)),
    ToolSpec("unity_uninstall", ("unity_uninstall_title", "Remove the mod loader"),
             ("unity_uninstall_desc", "Removes BepInEx's loader files. Other mods and their files stay."), "trash2",
             (ToolAction("unity_uninstall", ("btn_unity_uninstall", "Remove"),
                         ("unity_uninstall_confirm", "Remove the mod loader from this game?"), changes_game=True),)),
)


def run(action: str, ctx: ToolContext, language: str = "") -> ToolResult:
    from src.games.unity.module import game_root

    name = language or ctx.target_language
    try:
        return _ACTIONS[action](game_root(ctx.path), ctx, name, RENPY_TO_API_LANG.get(name, name))
    except OSError as exc:
        raise RunFailed(ctx.config.get_ui_text("game_write_failed").replace("{error}", str(exc))) from exc


def _restore(root: Path, ctx: ToolContext, name: str, code: str) -> ToolResult:
    """Swap the translation and its cache with the newest copy; doing it again swaps back."""
    from src.games.unity.patching.translation_backup import latest_backup, swap_backup
    from src.games.unity.session import CACHE_COPY

    backup = latest_backup(root, code)
    if backup is None:
        raise RunFailed(ctx.config.get_ui_text("unity_restore_none"))
    cache = Path(translation_cache_file(ctx.config, str(ctx.path), None, name, "unity"))
    old = backup.folder / CACHE_COPY
    old_cache = old.read_bytes() if old.is_file() else None
    present_cache = cache.read_bytes() if cache.is_file() else None
    swap_backup(root, code, backup, None)
    if old_cache is not None:
        newest = latest_backup(root, code)
        if present_cache is not None and newest is not None:
            (newest.folder / CACHE_COPY).write_bytes(present_cache)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(old_cache)
    return ToolResult(ctx.config.get_ui_text("unity_restore_done"))


def _fonts(root: Path, ctx: ToolContext, _name: str, code: str) -> ToolResult:
    from src.games.unity.engine_profiler import EngineProfiler
    from src.games.unity.fonts import set_up_fonts
    from src.games.unity.hook_layout import dictionary_path
    from src.games.unity.messages import reporter
    from src.games.unity.module import UNITY
    from src.games.unity.parsers.auto_translator import AutoTranslatorParser
    from src.games.unity.parsers.loc_table import resolve_source_language

    dictionary = dictionary_path(root, code)
    if not dictionary.is_file():
        raise RunFailed(ctx.config.get_ui_text("tool_revert_none"))
    texts = [text for _source, text in AutoTranslatorParser().read_dictionary(dictionary)]
    notes: list[str] = []

    def log(level: str, text: str) -> None:
        if level == "warning":
            notes.append(text)

    set_up_fonts(EngineProfiler.profile_game(root), code,
                 resolve_source_language(ctx.config.translation_settings.source_language or "auto"), texts,
                 UNITY.run_options(ctx.config), ctx.config, log,
                 reporter(ctx.config, log, lambda *a: None, lambda *a: None))
    done = ctx.config.get_ui_text("unity_font_done")
    return ToolResult(" ".join([done, *notes]), "warning" if notes else "success")


def _export(root: Path, ctx: ToolContext, _name: str, code: str) -> ToolResult:
    from src.games.unity.parsers.loc_table import resolve_source_language
    from src.games.unity.patching.patch_exporter import PatchExporter, PatchNotReadyError, archive_path

    try:
        folder = PatchExporter.export_patch(
            root, target_lang=code,
            source_lang=resolve_source_language(ctx.config.translation_settings.source_language or "auto"))
    except PatchNotReadyError as exc:
        raise RunFailed(" ".join(ctx.config.get_ui_text("unity_" + key.split(".")[-1]) for key in exc.errors)) from exc
    except shutil.Error as exc:
        raise RunFailed(str(exc)) from exc
    return ToolResult(ctx.config.get_ui_text("unity_export_done").replace("{path}", str(archive_path(folder))))


def _uninstall(root: Path, ctx: ToolContext, _name: str, _code: str) -> ToolResult:
    from src.games.unity.hook_manager.installer import HookInstaller

    if not HookInstaller.uninstall(root):
        raise RunFailed(ctx.config.get_ui_text("unity_uninstall_failed"))
    return ToolResult(ctx.config.get_ui_text("unity_uninstall_done"))


_ACTIONS = {"unity_restore": _restore, "unity_font": _fonts, "unity_export": _export, "unity_uninstall": _uninstall}
