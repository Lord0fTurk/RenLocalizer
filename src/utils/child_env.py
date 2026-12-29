# -*- coding: utf-8 -*-
"""The environment for a game we start."""
from __future__ import annotations

import os
import sys
from pathlib import PurePosixPath
from typing import Dict, Mapping, Optional

# Path lists that build/linux/AppRun and PyInstaller point into our package.
_PATH_LISTS = ("LD_LIBRARY_PATH", "QT_PLUGIN_PATH", "QML2_IMPORT_PATH", "FONTCONFIG_PATH")
# Set by the launchers together with one of _SOFTWARE_MODE; would make a game draw without the graphics card.
_SOFTWARE_DRAWING = ("LIBGL_ALWAYS_SOFTWARE", "QT_QUICK_BACKEND")
_SOFTWARE_MODE = ("RENLOCALIZER_GL_RETRY", "RENLOCALIZER_QT_RENDER_MODE")


def game_environment(env: Optional[Mapping[str, str]] = None, platform: str = sys.platform,
                     frozen: Optional[bool] = None, executable: str = sys.executable) -> Dict[str, str]:
    """The player's own environment: our Linux package puts its libraries first, and a game must not load them."""
    clean = dict(os.environ if env is None else env)
    if not platform.startswith("linux") or not (getattr(sys, "frozen", False) if frozen is None else frozen):
        return clean
    # PyInstaller keeps what was there before it; without a kept value there was none.
    original = clean.pop("LD_LIBRARY_PATH_ORIG", "")
    clean["LD_LIBRARY_PATH"] = original
    ours = [PurePosixPath(folder) for folder in (clean.get("APPDIR"), str(PurePosixPath(executable).parent)) if folder]
    for name in _PATH_LISTS:
        entries = [entry for entry in clean.pop(name, "").split(":")
                   if entry and not any(PurePosixPath(entry).is_relative_to(folder) for folder in ours)]
        if entries:
            clean[name] = ":".join(entries)
    if any(clean.get(name) for name in _SOFTWARE_MODE):
        for name in _SOFTWARE_DRAWING:
            clean.pop(name, None)
    return clean
