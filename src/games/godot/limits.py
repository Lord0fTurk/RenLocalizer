"""Length limits a game checks itself: a longer text in a data file stops it at start.

The player names them as ``field=characters`` (``label=60, text=40``). Without
that nothing here changes anything.
"""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

from src.games.godot.reading import GodotText

_PART = re.compile(r"\s*([^=\s]+)\s*=\s*(\d+)\s*")


def parse(raw: str) -> Tuple[Dict[str, int], List[str]]:
    """The limits by field name, and the parts that could not be read."""
    limits: Dict[str, int] = {}
    unread: List[str] = []
    for part in re.split(r"[,;\n]", raw or ""):
        match = _PART.fullmatch(part)
        if match:
            limits[match[1]] = int(match[2])
        elif part.strip():
            unread.append(part.strip())
    return limits, unread


def fits(text: str, limit: int) -> bool:
    return len(text) <= limit and "\n" not in text


def _field(key: str) -> str:
    """``res://a.json::nodes[2].lines[0]`` is a text of the field ``lines``."""
    return re.sub(r"(\[\d+\])+$", "", key.rsplit("::", 1)[-1]).rsplit(".", 1)[-1]


def by_text(game: GodotText, limits: Dict[str, int]) -> Dict[str, int]:
    """The limit of every text it applies to. An original that does not fit the
    limit shows that the game does not check that place."""
    found: Dict[str, int] = {}
    for text, keys in game.keys_of.items():
        here = [limits[_field(key)] for key in keys
                if game.entries[key].source_file.lower().endswith(".json") and _field(key) in limits]
        if here and fits(text, min(here)):
            found[text] = min(here)
    return found
