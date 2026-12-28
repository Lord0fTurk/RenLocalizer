# -*- coding: utf-8 -*-
"""The Toolbox entries of Ren'Py games."""
from __future__ import annotations

import os

from src.games.base import RunFailed, ToolAction, ToolContext, ToolResult, ToolSpec
from src.games.renpy.folders import game_folder

TOOLS = (
    ToolSpec("font", ("tool_font_title", "Font Injection & Helper"),
             ("tool_font_desc", "Replaces game fonts that cannot show the target language."), "type", (
        ToolAction("font_check", ("btn_run_font", "Check Font Compatibility")),
        ToolAction("font_inject", ("btn_font_inject", "Download & Inject Google Font"), changes_game=True)), symptom=("symptom_font", "Letters appear as squares or empty boxes")),
    ToolSpec("lint", ("tool_lint_title", "Translation Lint"),
             ("tool_lint_desc", "Validate translation files for common errors and inconsistencies."), "stethoscope", (
        ToolAction("lint", ("btn_run_lint", "Start Syntax Lint Check")),),
             symptom=("symptom_error", "The game stops with an error message")),
    ToolSpec("glossary", ("tool_glossary_title", "Glossary Extractor"),
             ("tool_glossary_desc", "Scans the game for character names and recurring terms."), "bookA", (
        ToolAction("glossary", ("btn_run_glossary", "Extract Glossary")),)),
    ToolSpec("language", ("tool_lang_activate_title", "Language Activation"),
             ("tool_lang_activate_desc", "Ren'Py does not list the languages in the tl/ folder by itself."), "flag", (
        ToolAction("language_activate", ("btn_activate_language", "Start game in this language"),
                   needs_language=True, changes_game=True),
        ToolAction("language_deactivate", ("btn_remove_language_activation", "Remove activation"), changes_game=True)),
             symptom=("symptom_language", "The game still opens in its old language")),
)


def run(action: str, ctx: ToolContext, language: str) -> ToolResult:
    folder = game_folder(str(ctx.path))
    if not folder:
        raise RunFailed(ctx.config.get_ui_text("game_not_recognized", "No supported game was found in this folder."))
    return _ACTIONS[action](folder, ctx, language)


def _font_check(folder: str, ctx: ToolContext, _language: str) -> ToolResult:
    from src.games.renpy.tools.font_helper import check_font_for_project

    target = ctx.target_language
    summary = check_font_for_project(folder, target)
    total, bad = summary.get("fonts_checked", 0), summary.get("incompatible_fonts", 0)
    suggestions = summary.get("suggestions", [])
    hint = f" Recommended: {', '.join(suggestions[:3])}" if suggestions else ""
    basis = ("the characters your translation uses" if summary.get("basis") == "translation"
             else f"a '{target}' sample (no translation yet)")
    if bad:
        details = "; ".join(f"{name}: {chars}" for name, chars in list(summary.get("missing_by_font", {}).items())[:3])
        return ToolResult(
            f"Font check against {basis}: {total} font(s) scanned — {bad} cannot show all characters "
            f"(missing → {details}).{hint} Use 'Inject' to add a matching font.", "warning")
    if total:
        return ToolResult(f"Font check against {basis}: all {summary.get('compatible_fonts', 0)} font(s) can show '{target}'.")
    return ToolResult(f"No custom fonts found in game folder. Ren'Py will use its default font.{hint}", "info")


def _font_inject(folder: str, ctx: ToolContext, _language: str) -> ToolResult:
    from src.games.renpy.tools.font_injector import inject_font

    result = inject_font(folder, ctx.target_language)
    if result.get("success"):
        return ToolResult(f"Font injected: {result.get('font', '?')}")
    return ToolResult(f"Font injection failed: {result.get('message', '?')}", "warning")


def _lint(folder: str, ctx: ToolContext, _language: str) -> ToolResult:
    from src.games.renpy.tools.renpy_lint import lint_translation_output

    sdk_path = ctx.config.app_settings.renpy_sdk_path
    tl_dir = os.path.join(folder, "tl")
    report = lint_translation_output(
        tl_dir if os.path.isdir(tl_dir) else folder, try_engine_lint=bool(sdk_path),
        game_dir=os.path.dirname(folder), sdk_path=sdk_path)
    if report is None:
        return ToolResult("Lint could not run on the selected project.", "warning")
    if report.ok:
        return ToolResult(
            f"Lint passed: {report.files_scanned} files scanned, {report.translate_blocks} translate blocks, "
            f"{report.old_new_pairs} old/new pairs. No syntax or indentation errors found.")
    return ToolResult(f"Lint findings: {report.errors} error(s), {report.warnings} warning(s)\n{report.summary()}", "warning")


def _glossary(folder: str, ctx: ToolContext, _language: str) -> ToolResult:
    """The terms go into RenLocalizer's own glossary; nothing is written into the game."""
    from src.games.renpy.tools.glossary_extractor.extractor import GlossaryExtractor

    terms = GlossaryExtractor().extract_from_directory(folder, min_occurrence=3)
    new = {term: target for term, target in terms.items() if term not in ctx.config.glossary}
    ctx.config.glossary.update(new)
    ctx.config.save_glossary()
    return ToolResult(ctx.config.get_ui_text(
        "log_glossary_extracted", "{found} terms found, {added} new ones added to the glossary (Glossary tab)."
    ).replace("{found}", str(len(terms))).replace("{added}", str(len(new))))


def _activate(folder: str, ctx: ToolContext, language: str) -> ToolResult:
    """Ren'Py does not list tl/ folders by itself; without this file (or a language
    menu in the game) a finished translation never shows up."""
    from src.games.renpy.write.saving import create_language_init_file, list_tl_languages

    if language not in list_tl_languages(folder):
        raise RunFailed(ctx.config.get_ui_text("editor_no_languages", "This game has no translation yet."))
    messages = []
    create_language_init_file(folder, language, ctx.config, lambda _level, text: messages.append(text), force=True)
    if not os.path.isfile(os.path.join(folder, f"zzz_{language}_language.rpy")):
        raise RunFailed(" ".join(messages) or "The file could not be written.")
    return ToolResult(ctx.config.get_ui_text(
        "log_lang_activated", "The game will now start in: {lang}").replace("{lang}", language))


def _deactivate(folder: str, ctx: ToolContext, _language: str) -> ToolResult:
    from src.games.renpy.write.saving import remove_language_init_files

    if remove_language_init_files(folder):
        return ToolResult(ctx.config.get_ui_text(
            "log_lang_activation_removed",
            "Language activation removed; the game starts in its own language again."))
    return ToolResult(ctx.config.get_ui_text(
        "log_lang_activation_none", "No language activation file was found in game/."), "info")


_ACTIONS = {
    "font_check": _font_check, "font_inject": _font_inject, "lint": _lint, "glossary": _glossary,
    "language_activate": _activate, "language_deactivate": _deactivate,
}
