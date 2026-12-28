# -*- coding: utf-8 -*-
"""The supported game engines: recognising a game and loading its module.

Shared code reaches an engine only through here. A module, with its libraries,
is imported when a game of its kind is opened, never before.
"""
from __future__ import annotations

from dataclasses import replace
from importlib import import_module
import importlib.util
from pathlib import Path
from typing import List

from src.games.base import GameModule
from src.games.detection import Detection, entries, subfolder, with_suffix
from src.games.godot import detect as _godot
from src.games.renpy import detect as _renpy
from src.games.rpgmaker import detect as _rpgmaker
from src.games.unity import detect as _unity
from src.utils.path_manager import unwrap_mac_app

_DETECTORS = {"renpy": _renpy.detect, "unity": _unity.detect, "godot": _godot.detect, "rpgmaker": _rpgmaker.detect}
GAME_TYPES = tuple(_DETECTORS)
LABELS = {"renpy": "Ren'Py", "unity": "Unity", "godot": "Godot", "rpgmaker": "RPG Maker / WOLF"}

# game type -> "module:instance". An engine without an entry is recognised, not translated yet.
_MODULES = {"renpy": "src.games.renpy.module:RENPY", "godot": "src.games.godot.module:GODOT",
    "unity": "src.games.unity.module:UNITY", "rpgmaker": "src.games.rpgmaker.module:RPGMAKER"}

# Libraries without which an engine cannot read its games. A platform may have no build of one.
_REQUIRES = {"unity": ("UnityPy",), "rpgmaker": ("rubymarshal", "lark", "tree_sitter", "tree_sitter_javascript")}


def _usable(match: Detection) -> Detection:
    if all(importlib.util.find_spec(name) is not None for name in _REQUIRES.get(match.game_type, ())):
        return match
    return replace(match, problem="game_problem_platform")


def detect_game(path: Path | str, override: str = "") -> List[Detection]:
    """Every engine the game at *path* fits. One: that is it. Several: ask. None: not recognised.

    *path* may be the game's folder, its executable or package, or a folder
    inside it. *override* is the engine the user picked for this game.
    """
    if not str(path) or str(path) == ".":
        return []
    selected = Path(unwrap_mac_app(str(path)))
    try:
        if not selected.exists():
            return []
        folder = selected if selected.is_dir() else selected.parent
        tl = _renpy.detect_tl_folder(folder)
    except OSError:
        return []
    if tl is not None:
        return [tl]
    found: List[Detection] = []
    for candidate in _candidates(folder):
        found = _matches(candidate)
        if found:
            break
    else:
        nested = [matches for child in entries(folder).values() if child.is_dir() and (matches := _matches(child))]
        found = nested[0] if len(nested) == 1 else []
    if override in GAME_TYPES:
        chosen = [match for match in found if match.game_type == override]
        found = chosen or [Detection(override, LABELS[override], found[0].root if found else folder)]
    return [_usable(match) for match in found]


def _matches(folder: Path) -> List[Detection]:
    found = [match for detect in _DETECTORS.values() if (match := detect(folder)) is not None]
    if not found and (embedded := _godot.detect_embedded(folder)) is not None:
        found = [embedded]
    return found


def _candidates(folder: Path) -> List[Path]:
    """The folder and the ones around it, when it looks like a part of a game."""
    folders = [folder]
    while len(folders) < 3:
        name = folder.name.lower()
        folder = folder.parent
        if name in ("www", "data", "js") or name.endswith("_data"):
            folders.insert(0, folder)  # www/ of RPG Maker MV would pass for a game of its own
        elif name == "game":
            folders.append(folder)     # Ren'Py's game/, or just what the player called the folder
        else:
            break
    return folders


def known_unsupported(path: Path | str) -> str:
    """The name of an engine we recognise but cannot translate, or ""."""
    folder = Path(path)
    folder = folder if folder.is_dir() else folder.parent
    names = entries(folder)
    if (subfolder(folder, "engine", "binaries") or any(name.endswith("-shipping.exe") for name in names)
            or any(subfolder(child, "content", "paks") for child in names.values() if child.is_dir())):
        return "Unreal Engine"
    if with_suffix(folder, "data.win"):
        return "GameMaker"
    return ""


def is_available(game_type: str) -> bool:
    return game_type in _MODULES


def load_module(game_type: str) -> GameModule:
    name, instance = _MODULES[game_type].split(":")
    return getattr(import_module(name), instance)
