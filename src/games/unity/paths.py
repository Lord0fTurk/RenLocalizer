# -*- coding: utf-8 -*-
"""Where the Unity module keeps its downloads, patch packages and backups."""
from __future__ import annotations

from pathlib import Path

from src.utils.path_manager import get_data_path


def get_data_dir() -> Path:
    return get_data_path() / "unity"


def get_patches_dir() -> Path:
    return get_data_dir() / "patches"


def resource_path(relative: str) -> Path:
    """A file shipped inside ``src/games/unity``."""
    return Path(__file__).resolve().parent / relative
