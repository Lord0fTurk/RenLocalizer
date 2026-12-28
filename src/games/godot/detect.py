# -*- coding: utf-8 -*-
"""Is this a Godot game?"""
from __future__ import annotations

import struct
from pathlib import Path

from src.games.detection import Detection, entries, read_start, with_suffix
from src.games.godot.locate import PCK_MAGIC, find_pack

# Written by us (or GodotLocalizer) next to the game.
OWN_PACKS = ("godotlocalizer_patch.pck", "game_patched.pck")
_FLAG_DIRECTORY_ENCRYPTED = 1
_MAX_EXECUTABLES = 20


def executables(folder: Path) -> list[Path]:
    found = with_suffix(folder, ".exe", ".x86_64", ".x86_32", ".arm64", ".arm32", ".bin")
    found += [path for path in entries(folder).values()
              if not path.suffix and path.is_file() and read_start(path, 4) == b"\x7fELF"]
    return found[:_MAX_EXECUTABLES]


def detect(folder: Path) -> Detection | None:
    """A game with its .pck next to it."""
    return _first(folder, [path for path in with_suffix(folder, ".pck") if path.name.lower() not in OWN_PACKS])


def detect_embedded(folder: Path) -> Detection | None:
    """A package inside the executable. Opening executables is slow (virus
    scanners read them), so this is asked only when nothing else fits."""
    return _first(folder, executables(folder))


def _first(folder: Path, files: list[Path]) -> Detection | None:
    for path in files:
        try:
            with open(path, "rb") as stream:
                start = find_pack(stream)
                if start is None:
                    continue
                stream.seek(start.offset + 4)
                pack_format, major, minor, patch, flags = struct.unpack("<5I", stream.read(20))
        except (OSError, struct.error):
            continue
        problem = ""
        if start.signature != PCK_MAGIC:
            problem = "game_problem_godot_custom"
        elif pack_format >= 2 and flags & _FLAG_DIRECTORY_ENCRYPTED:
            problem = "game_problem_godot_key"
        return Detection("godot", "Godot", folder, f"{major}.{minor}.{patch}", problem, (path.name,))
    return None
