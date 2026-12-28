# -*- coding: utf-8 -*-
"""How to start the JavaScript reader as a process of its own."""
from __future__ import annotations

import sys
from typing import List, Optional, Tuple

from src.utils.path_manager import get_app_dir


def js_worker(mode: str) -> Tuple[List[str], Optional[str]]:
    """(command, folder to start it in). The packaged app answers itself; see run.py."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--js-ast-worker", mode], None
    # ``-m`` finds the package from the current folder, which need not be ours.
    return [sys.executable, "-m", "src.games.rpgmaker.parsers.js_ast_worker", mode], str(get_app_dir())
