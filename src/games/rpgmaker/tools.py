# -*- coding: utf-8 -*-
"""The Toolbox entries of RPG Maker and WOLF games."""
from __future__ import annotations

import time

from src.games.base import RunFailed, ToolAction, ToolContext, ToolResult, ToolSpec
from src.games.rpgmaker.paths import get_data_dir
from src.pipeline.constants import RENPY_TO_API_LANG
from src.utils.path_manager import get_project_id

TOOLS = (
    ToolSpec("rpgm_coverage", ("rpgm_coverage_title", "What gets translated"),
             ("rpgm_coverage_desc", "Lists the files and plugin texts that are read, and the ones that are not."),
             "search", (ToolAction("rpgm_coverage", ("btn_rpgm_coverage", "Create report")),)),
)


def run(action: str, ctx: ToolContext, language: str = "") -> ToolResult:
    from src.games.rpgmaker.module import RPGMAKER, game_folder
    from src.games.rpgmaker.session import settings_of
    from src.games.rpgmaker.workshop import Workshop

    if action != "rpgm_coverage":
        raise RunFailed(action)
    folder = game_folder(ctx.path)
    name = language or ctx.target_language
    target = get_data_dir(ctx.config) / "reports" / f"{get_project_id(str(folder))}_{time.strftime('%Y%m%d-%H%M%S')}.json"
    settings = settings_of(RPGMAKER.run_options(ctx.config), folder, "auto", RENPY_TO_API_LANG.get(name, name))
    try:
        Workshop({**settings, "coverage_report_path": str(target)}).analyze_project_coverage(str(folder))
    except OSError as exc:
        raise RunFailed(ctx.config.get_ui_text("game_write_failed").replace("{error}", str(exc))) from exc
    return ToolResult(ctx.config.get_ui_text("rpgm_coverage_done", "The report is here: {path}").replace(
        "{path}", str(target)))
