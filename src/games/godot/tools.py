# -*- coding: utf-8 -*-
"""The Toolbox entries of Godot games."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

from src.games.base import RunFailed, ToolAction, ToolContext, ToolResult, ToolSpec

TOOLS = (
    ToolSpec("godot_start", ("godot_start_title", "The game does not start"),
             ("godot_start_desc", "Reads the game's error log and puts the original back where a translation is longer "
              "than the game allows. Start the game once first."), "stethoscope",
             (ToolAction("godot_fix_start", ("btn_godot_start", "Read the log and repair"),
                         needs_language=True, changes_game=True),),
             symptom=("symptom_error", "The game stops with an error message")),
    ToolSpec("godot_unpack", ("godot_unpack_title", "Unpack the game"),
             ("godot_unpack_desc", "Copies the files inside the game's package to a folder you choose. The game stays as it is."),
             "folderOpen", (ToolAction("godot_unpack", ("btn_godot_unpack", "Choose folder and unpack"), needs="folder"),)),
    ToolSpec("godot_font", ("godot_fontcheck_title", "Font check"),
             ("godot_fontcheck_desc", "Tells whether a font file has the letters of the target language."), "type",
             (ToolAction("godot_font_check", ("btn_godot_font", "Choose font and check"), needs="file"),), symptom=("symptom_font", "Letters appear as squares or empty boxes")),
    ToolSpec("godot_share", ("godot_share_title", "Share the translation"),
             ("godot_share_desc", "Makes a zip that adds this translation to another copy of the game, or installs such a zip."),
             "packageBox", (
        ToolAction("godot_export", ("btn_godot_export", "Create zip"), needs="folder"),
        ToolAction("godot_install", ("btn_godot_install", "Install zip"), needs="file", changes_game=True))),
    ToolSpec("godot_gdre", ("godot_gdre_title", "Read older scripts"),
             ("godot_gdre_desc", "Games made before Godot 4.3 can keep text in compiled scripts. The free GDRE Tools can read them."),
             "download", (
        ToolAction("godot_gdre", ("btn_godot_gdre", "Download GDRE Tools"),
                   ("godot_gdre_confirm", "Download GDRE Tools (free, MIT licence) from its GitHub page?")),)),
)


def run(action: str, ctx: ToolContext) -> ToolResult:
    folder = ctx.path if ctx.path.is_dir() else ctx.path.parent
    try:
        return _ACTIONS[action](folder, ctx)
    except OSError as exc:
        raise RunFailed(ctx.config.get_ui_text("game_write_failed").replace("{error}", str(exc))) from exc


def _key(ctx: ToolContext) -> str:
    return str(ctx.config.game_options("godot").get("pck_key") or "")


def _fix_start(folder: Path, ctx: ToolContext) -> ToolResult:
    from src.editor.run_record import RunRecord
    from src.games.godot.boot_errors import repair
    from src.games.godot.session import line_id
    from src.utils.path_manager import run_record_file

    record = RunRecord(Path(run_record_file(ctx.config, str(ctx.path), ctx.target_language, "godot")))
    lines = record.read()
    untouched = not record.changed_outputs()
    fixed, _log, originals = repair(folder, ctx.config, _key(ctx))
    if not fixed:
        return ToolResult(ctx.config.get_ui_text("godot_start_none"), "info")
    if lines and untouched:     # so that the editor does not take our repair for someone else's change
        ids = {line_id(text) for text in originals}
        for line in lines:
            if line["id"] in ids:
                line.update(translation=line["text"], rejected="length_limit")
        record.save(lines, record.outputs)
    return ToolResult(ctx.config.get_ui_text("godot_start_done").replace("{count}", str(len(fixed))))


def _unpack(folder: Path, ctx: ToolContext) -> ToolResult:
    from src.games.godot.reading import open_package

    reader = open_package(folder, _key(ctx), ctx.config.get_ui_text)
    name = Path(reader.file_path).stem + "_files"
    target, number = Path(ctx.picked) / name, 1
    while target.exists():
        number += 1
        target = target.with_name(f"{name}_{number}")
    count = reader.extract_all(target)
    message = ctx.config.get_ui_text("godot_unpack_done").replace("{path}", str(target))
    return ToolResult(message.replace("{count}", str(count)).replace("{total}", str(len(reader.entries))),
                      "success" if count == len(reader.entries) else "warning")


def _font_check(_folder: Path, ctx: ToolContext) -> ToolResult:
    from fontTools.ttLib import TTLibError

    from src.games.godot.font_engine.glyph_coverage import GlyphCoverageChecker
    from src.games.godot.session import glyph_message
    from src.pipeline.constants import RENPY_TO_API_LANG

    text = ctx.config.get_ui_text
    language = RENPY_TO_API_LANG.get(ctx.target_language, ctx.target_language)
    try:
        report = GlyphCoverageChecker.check_font_file(ctx.picked, language)
    except (TTLibError, KeyError) as exc:
        raise RunFailed(text("godot_font_unreadable")) from exc
    except ValueError:
        return ToolResult(text("godot_font_unknown").replace("{lang}", ctx.target_language), "info")
    if report.is_fully_covered:
        return ToolResult(text("godot_font_ok").replace("{font}", Path(ctx.picked).name))
    return ToolResult(glyph_message(text, ctx.picked, report.missing_chars), "warning")


def _export(folder: Path, ctx: ToolContext) -> ToolResult:
    from src.games.godot.patcher.package import export_package, read_sidecar
    from src.games.godot.project import pick_game_file

    try:
        name = pick_game_file(folder, _key(ctx)).stem
        locale = str((read_sidecar(folder) or {}).get("locale") or "xx")
        out = export_package(folder, Path(ctx.picked) / f"{name}_{locale}_patch.zip", name)
    except FileNotFoundError as exc:
        raise RunFailed(ctx.config.get_ui_text("tool_revert_none")) from exc
    return ToolResult(ctx.config.get_ui_text("godot_export_done").replace("{path}", str(out)))


def _install(folder: Path, ctx: ToolContext) -> ToolResult:
    from src.games.godot.patcher.package import install_package

    try:
        done = install_package(ctx.picked, folder)
    except (zipfile.BadZipFile, ValueError, KeyError, json.JSONDecodeError) as exc:
        raise RunFailed(ctx.config.get_ui_text("godot_install_bad")) from exc
    if done.warnings:
        return ToolResult(ctx.config.get_ui_text("godot_install_other"), "warning")
    return ToolResult(ctx.config.get_ui_text("godot_install_done"))


def _gdre(_folder: Path, ctx: ToolContext) -> ToolResult:
    from src.games.godot.external.gdre import managed_install_root
    from src.games.godot.external.gdre_download import GdreDownloadError, download_and_install, fetch_latest_release

    try:
        release = fetch_latest_release()
        download_and_install(release, managed_install_root())
    except GdreDownloadError as exc:
        raise RunFailed(str(exc)) from exc
    return ToolResult(ctx.config.get_ui_text("godot_gdre_done").replace("{version}", release.tag))


_ACTIONS = {"godot_fix_start": _fix_start, "godot_unpack": _unpack, "godot_font_check": _font_check, "godot_export": _export,
            "godot_install": _install, "godot_gdre": _gdre}
