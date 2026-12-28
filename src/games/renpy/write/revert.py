# -*- coding: utf-8 -*-
"""Taking RenLocalizer's translation out of a Ren'Py game again.

Nothing is deleted: the files move to the app's data folder, in the same
folders they had under game/, so copying them back restores the translation.
Files the game or another translator put into tl/ stay where they are.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Iterator, List

from src.games.base import RevertResult, RunFailed
from src.games.removal import remove_empty, take_out
from src.games.renpy.constants import is_renlocalizer_generated_script
from src.games.renpy.extract.extraction import has_own_tl_header
from src.games.renpy.folders import game_folder

_FONTS = "renlocalizer_fonts"
_OWN_NAMES = ("strings.json", "_rl_segments.rpy", "_rl_segments.rpyc")


def _files(folder: Path) -> Iterator[Path]:
    for root, _dirs, names in os.walk(folder):
        yield from (Path(root) / name for name in names)


def _own_files(folder: Path) -> List[Path]:
    """What RenLocalizer wrote into tl/<language>."""
    found = []
    for path in _files(folder):
        name = path.name.lower()
        source = path.with_suffix(".rpy") if name.endswith(".rpyc") else path
        if (name in _OWN_NAMES or is_renlocalizer_generated_script(name)
                or (source.suffix.lower() == ".rpy" and source.is_file() and has_own_tl_header(source))):
            found.append(path)
    return found


def revert_translation(path: Path, config: Any, language: str = "") -> RevertResult:
    folder = game_folder(str(path))
    if not folder:
        raise RunFailed(config.get_ui_text("game_not_recognized", "No supported game was found in this folder."))
    game = Path(folder)
    tl = game / "tl"
    languages = [child for child in (tl.iterdir() if tl.is_dir() else ())
                 if child.is_dir() and not child.name.startswith(".") and child.name.lower() not in ("none", _FONTS)]
    chosen = [child for child in languages if not language or child.name.lower() == language.lower()]
    others = [child for child in languages if child not in chosen]

    files = [file for child in chosen for file in _own_files(child)]
    for child in chosen:
        files += _files(tl / ".diagnostics" / child.name)
    last = not any(_own_files(child) for child in others)
    start_file = f"zzz_{language.lower()}_language.rpy"
    for file in game.glob("zz*.rpy*"):
        if not is_renlocalizer_generated_script(file.name):
            continue
        # The hook, the font and the menu fix serve every translation of the game.
        if last or file.name.lower() in (start_file, start_file + "c"):
            files.append(file)
    if last:
        files += _files(tl / _FONTS)
    if not files:
        raise RunFailed(config.get_ui_text("tool_revert_none", "There is no translation by RenLocalizer in this game."))

    backup = take_out(files, game, config, game.parent, "renpy")
    for child in [*chosen, *(tl / ".diagnostics" / child.name for child in chosen), tl / _FONTS]:
        remove_empty(child)
    return RevertResult(files=len(files), backup=str(backup))
