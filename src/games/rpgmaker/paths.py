# -*- coding: utf-8 -*-
"""Where the RPG Maker code keeps its own files."""
from __future__ import annotations

from pathlib import Path
from typing import Any


def get_data_dir(config: Any) -> Path:
    return Path(config.data_dir) / "rpgmaker"
