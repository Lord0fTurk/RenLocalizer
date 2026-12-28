# -*- coding: utf-8 -*-
"""Is this an RPG Maker or WOLF RPG Editor game?"""
from __future__ import annotations

from pathlib import Path

from src.games.detection import Detection, entries, subfolder, with_suffix

_RUBY = {".rvdata2": "RPG Maker VX Ace", ".rvdata": "RPG Maker VX", ".rxdata": "RPG Maker XP"}
_ARCHIVES = {".rgss3a": "RPG Maker VX Ace", ".rgss2a": "RPG Maker VX", ".rgssad": "RPG Maker XP"}


def _found(folder: Path, label: str, evidence: str, problem: str = "") -> Detection:
    return Detection("rpgmaker", label, folder, problem=problem, evidence=(evidence,))


def detect(folder: Path) -> Detection | None:
    for js in (subfolder(folder, "js"), subfolder(folder, "www", "js")):
        names = entries(js) if js else {}
        if "rmmz_core.js" in names:
            return _found(folder, "RPG Maker MZ", "js/rmmz_core.js")
        if "rpg_core.js" in names:
            return _found(folder, "RPG Maker MV", "js/rpg_core.js")

    data = subfolder(folder, "data")
    if data:
        for suffix, label in _RUBY.items():
            files = with_suffix(data, suffix)
            if files:
                return _found(folder, label, f"{data.name}/{files[0].name}")
        basic, maps = subfolder(data, "basicdata"), subfolder(data, "mapdata")
        if basic and {"game.dat", "commonevent.dat"} & entries(basic).keys():
            return _found(folder, "WOLF RPG Editor", f"{data.name}/{basic.name}")
        if maps and with_suffix(maps, ".mps"):
            return _found(folder, "WOLF RPG Editor", f"{data.name}/{maps.name}")

    # Packed games: recognised, but their data has to be unpacked first.
    for suffix, label in _ARCHIVES.items():
        files = with_suffix(folder, suffix)
        if files:
            return _found(folder, label, files[0].name, "game_problem_rgss_archive")
    packed = with_suffix(folder, ".wolf") + (with_suffix(data, ".wolf") if data else [])
    if packed:
        return _found(folder, "WOLF RPG Editor", packed[0].name, "game_problem_wolf_archive")
    return None
