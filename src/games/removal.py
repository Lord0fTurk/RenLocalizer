# -*- coding: utf-8 -*-
"""Taking files of ours out of a game again, for every engine.

Nothing is deleted: the files move to the app's data folder, in the same
folders they had in the game, so copying them back restores the translation.
"""
from __future__ import annotations

import logging
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.games.base import RunFailed
from src.utils.path_manager import project_folder_name

logger = logging.getLogger(__name__)


def take_out(files: Sequence[Path], root: Path, config: Any, project: Path, game_type: str,
             rewrite: Optional[Dict[Path, bytes]] = None) -> Path:
    """Move *files*, all below *root*, to a new backup folder and return it.

    *rewrite* are files that stay with new content; the backup gets a copy of
    the old one. All of it happens or nothing: half a translation would mix
    two languages in the game.
    """
    backup = _backup_folder(config, project, game_type)
    moved: List[Tuple[Path, Path]] = []
    changed: List[Tuple[Path, bytes]] = []
    try:
        for path, content in (rewrite or {}).items():
            old = path.read_bytes()
            _target(backup, path, root).write_bytes(old)
            changed.append((path, old))
            path.write_bytes(content)
        for source in files:
            target = _target(backup, source, root)
            shutil.move(str(source), str(target))
            moved.append((source, target))
    except OSError as exc:
        kept = False
        for path, old in changed:
            try:
                path.write_bytes(old)
            except OSError as problem:
                kept = True
                logger.error("%s could not be restored: %s", path, problem)
        for source, target in reversed(moved):
            try:
                shutil.move(str(target), str(source))
            except OSError as problem:
                kept = True
                logger.error("%s could not be put back from %s: %s", source, target, problem)
        message = config.get_ui_text(
            "tool_revert_failed", "The files could not be moved. Close the game and try again. ({error})"
        ).replace("{error}", str(exc))
        raise RunFailed(f"{message} {backup}" if kept else message) from exc
    return backup


def _target(backup: Path, source: Path, root: Path) -> Path:
    target = backup / source.relative_to(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def _backup_folder(config: Any, project: Path, game_type: str) -> Path:
    folder = (Path(config.data_dir) / "removed" / project_folder_name(str(project), None, game_type)
              / time.strftime("%Y%m%d-%H%M%S"))
    number = 1
    while folder.exists():
        number += 1
        folder = folder.with_name(f"{folder.name.split('_')[0]}_{number}")
    return folder


def remove_empty(folder: Path) -> None:
    for root, _dirs, _names in os.walk(folder, topdown=False):
        try:
            os.rmdir(root)      # only succeeds on an empty folder
        except OSError:
            logger.debug("%s is not empty, it stays", root)
