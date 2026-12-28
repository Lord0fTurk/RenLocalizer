# -*- coding: utf-8 -*-
"""Is this a Ren'Py game?"""
from __future__ import annotations

import os
import re
from pathlib import Path

from src.games.detection import Detection, entries, subfolder

_SCRIPTS = (".rpy", ".rpyc", ".rpa")
_VC_VERSION_RE = re.compile(r"""^version\s*=\s*['"](\d+)\.(\d+)\.(\d+)""", re.M)
_VERSION_TUPLE_RE = re.compile(r"version_tuple\s*=\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)")
# A game with this many files and no script among them is not Ren'Py.
_MAX_FILES = 20_000


def _read(path: Path) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            return file.read(200_000)
    except OSError:
        return ""


def renpy_version(project_dir: Path) -> str:
    """'8.5.2' from renpy/vc_version.py (Ren'Py 8), or version_tuple in renpy/__init__.py (Ren'Py 7)."""
    match = (_VC_VERSION_RE.search(_read(project_dir / "renpy" / "vc_version.py"))
             or _VERSION_TUPLE_RE.search(_read(project_dir / "renpy" / "__init__.py")))
    return ".".join(match.groups()) if match else ""


def _first_script(game: Path) -> str:
    seen = 0
    for root, folders, names in os.walk(game):
        folders[:] = [name for name in folders if name.lower() not in ("cache", "saves")]
        for name in names:
            if name.lower().endswith(_SCRIPTS):
                return os.path.relpath(os.path.join(root, name), game.parent)
        seen += len(names)
        if seen > _MAX_FILES:
            break
    return ""


def detect(folder: Path) -> Detection | None:
    game = subfolder(folder, "game")
    if game is None:
        return None
    engine = entries(folder).get("renpy")
    evidence = "renpy/" if engine is not None and engine.is_dir() else _first_script(game)
    if not evidence:
        return None
    return Detection("renpy", "Ren'Py", folder, renpy_version(folder), evidence=("game/", evidence))


def detect_tl_folder(folder: Path) -> Detection | None:
    """tl/ or tl/<language>, inside a game or on its own."""
    parts = [part.lower() for part in folder.parts[-2:]]
    if "tl" not in parts or not any(folder.rglob("*.rpy")):
        return None
    tl = folder if parts[-1] == "tl" else folder.parent
    project = tl.parent.parent if tl.parent.name.lower() == "game" else folder
    return detect(project) or Detection("renpy", "Ren'Py", folder, evidence=("tl/",))
