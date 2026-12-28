# -*- coding: utf-8 -*-
"""Finding game/ from whatever the user selected."""
from __future__ import annotations

import os
from typing import Optional

from src.utils.path_manager import unwrap_mac_app


def game_folder(path: str) -> Optional[str]:
    """game/ of a project, its executable or Mac app, game/ itself, or a tl/ folder inside it."""
    if not path:
        return None
    path = unwrap_mac_app(os.path.abspath(path))
    if os.path.isfile(path):
        path = os.path.dirname(path)
    parts = os.path.normpath(path).split(os.sep)
    lowered = [part.lower() for part in parts]
    if "tl" in lowered:
        last = len(lowered) - 1 - lowered[::-1].index("tl")
        path = os.sep.join(parts[:last]) or path
    if os.path.basename(os.path.normpath(path)).lower() == "game" and os.path.isdir(path):
        return path
    candidate = os.path.join(path, "game")
    return candidate if os.path.isdir(candidate) else None
