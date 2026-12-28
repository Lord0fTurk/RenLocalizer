# -*- coding: utf-8 -*-
"""The game's own files as they were, for the formats that are translated in place.

A second run must read the original text, not the last translation: the run
works on a copy of the game's text files with the originals put back in.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.games.rpgmaker.paths import get_data_dir
from src.utils.path_manager import get_project_id

logger = logging.getLogger(__name__)

# Never text: not worth copying.
_HEAVY_FOLDERS = {"img", "audio", "movies", "fonts", "save", "graphics", "node_modules", "locales", "swiftshader"}
_HEAVY_FILES = {".exe", ".dll", ".wolf", ".rgssad", ".rgss2a", ".rgss3a", ".pak", ".bin", ".zip", ".7z", ".rar",
                ".png", ".jpg", ".ogg", ".m4a", ".mp3", ".wav", ".mp4", ".webm"}


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


class Originals:
    def __init__(self, config: Any, project: Path, kind: str = "originals") -> None:
        self.project = project
        self.folder = get_data_dir(config) / kind / get_project_id(str(project))
        self.manifest = self.folder / "manifest.json"

    def _read(self) -> Dict[str, object]:
        try:
            data = json.loads(self.manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def language(self) -> str:
        return str(self._read().get("language") or "")

    def current(self) -> List[Tuple[Path, Path]]:
        """(file of the game, its original) for every file that still is what we wrote.

        A file the game's update or the player changed is theirs again: its old original is not used.
        """
        found: List[Tuple[Path, Path]] = []
        for relative, written in (self._read().get("files") or {}).items():
            game_file, original = self.project / relative, self.folder / "files" / relative
            if game_file.is_file() and original.is_file() and digest(game_file) == written:
                found.append((game_file, original))
        return found

    def record(self, changed: Iterable[Tuple[Path, Path]], language: str) -> None:
        """*changed*: (file of the game, copy of it from before this run)."""
        ours = {game_file for game_file, _original in self.current()}
        data = self._read()
        files: Dict[str, str] = dict(data.get("files") or {})
        count = 0
        for game_file, before in changed:
            relative = game_file.relative_to(self.project).as_posix()
            kept = self.folder / "files" / relative
            # What we wrote last time is not the original; the one kept from the first run is.
            if game_file not in ours or not kept.is_file():
                kept.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(before, kept)
            files[relative] = digest(game_file)
            count += 1
        if not count:
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        self.manifest.write_text(json.dumps({"language": language, "files": files}, ensure_ascii=False, indent=1),
                                 encoding="utf-8")

    def forget(self) -> None:
        self.manifest.unlink(missing_ok=True)

    def copy_of_game(self, target: Path) -> Dict[str, str]:
        """The game's text files with the originals in place; returns relative path -> digest of each."""
        def skip(folder: str, names: List[str]) -> List[str]:
            return [name for name in names
                    if (os.path.isdir(os.path.join(folder, name)) and name.lower() in _HEAVY_FOLDERS)
                    or os.path.splitext(name)[1].lower() in _HEAVY_FILES]

        shutil.copytree(self.project, target, ignore=skip)
        for game_file, original in self.current():
            copy = target / game_file.relative_to(self.project)
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, copy)
        return {path.relative_to(target).as_posix(): digest(path) for path in target.rglob("*") if path.is_file()}


def put_back(changed: Path, shadow: Path, project: Path, before: Dict[str, str],
             backup: Optional[object]) -> List[Tuple[Path, Path]]:
    """Copy what the run changed in the *shadow* copy into the game; (game file, its previous copy) each."""
    done: List[Tuple[Path, Path]] = []
    for path in sorted(changed.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(shadow).as_posix()
        if before.get(relative) == digest(path):
            continue
        target = project / relative
        previous = None
        if target.is_file() and backup is not None:
            previous = backup.create_backup(str(target))
            if not previous:
                raise OSError(f"Backup failed for {target.name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        staging = target.with_name(target.name + ".rl_new")
        shutil.copyfile(path, staging)
        os.replace(staging, target)
        if previous:
            done.append((target, Path(previous)))
    return done
