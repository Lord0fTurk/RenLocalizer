# -*- coding: utf-8 -*-
"""What a detector answers, and how it looks at a folder.

Detectors only read names and a few bytes. They use the standard library, so
looking at a folder never loads an engine's libraries.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class Detection:
    game_type: str              # renpy | unity | godot | rpgmaker
    label: str                  # "RPG Maker MZ"
    root: Path                  # the folder of the game
    version: str = ""           # of the engine
    problem: str = ""           # locale key: recognised, but something is needed first
    evidence: Tuple[str, ...] = ()


def entries(folder: Path) -> Dict[str, Path]:
    """Lower-case name -> path of everything directly in *folder*; {} when it cannot be read."""
    try:
        return {child.name.lower(): child for child in sorted(folder.iterdir())}
    except OSError:
        return {}


def subfolder(folder: Path, *names: str) -> Path | None:
    """``folder/a/b`` whatever the case of the names on disk."""
    for name in names:
        found = entries(folder).get(name.lower())
        if found is None or not found.is_dir():
            return None
        folder = found
    return folder


def with_suffix(folder: Path, *suffixes: str) -> List[Path]:
    return [path for name, path in entries(folder).items() if name.endswith(suffixes) and path.is_file()]


def read_start(path: Path, size: int) -> bytes:
    try:
        with open(path, "rb") as file:
            return file.read(size)
    except OSError:
        return b""
