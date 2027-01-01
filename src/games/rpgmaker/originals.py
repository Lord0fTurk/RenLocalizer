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
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

from src.games.rpgmaker.paths import get_data_dir
from src.utils.path_manager import game_place

logger = logging.getLogger(__name__)

# Never text: not worth copying.
_HEAVY_FOLDERS = {"img", "audio", "movies", "fonts", "save", "graphics", "node_modules", "locales", "swiftshader"}
_HEAVY_FILES = {".exe", ".dll", ".wolf", ".rgssad", ".rgss2a", ".rgss3a", ".pak", ".bin", ".zip", ".7z", ".rar",
                ".png", ".jpg", ".ogg", ".m4a", ".mp3", ".wav", ".mp4", ".webm"}


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _as_on_disk(project: Path, relative: Path) -> str:
    """*relative* as the folders really spell it.

    Where letter case does not matter, "data/Map001" opens "Data/Map001" too. Under two names the
    original kept by the first run was not found by the second one, and our translation replaced it.
    """
    folder, parts = project, []
    for part in relative.parts:
        names = os.listdir(folder)
        if part not in names:
            part = next((name for name in names if name.casefold() == part.casefold()), part)
        parts.append(part)
        folder = folder / part
    return "/".join(parts)


class Originals:
    def __init__(self, config: Any, project: Path, kind: str = "originals") -> None:
        self.project = project
        self.folder = get_data_dir(config) / kind / game_place(str(project))
        self.manifest = self.folder / "manifest.json"
        # Where the originals are read from: another folder when the game was moved or copied since.
        self._source = self.folder if self.manifest.is_file() else self._from_before_a_move() or self.folder

    def _from_before_a_move(self) -> Optional[Path]:
        """The originals of a game whose files are exactly what we wrote, kept under its former place."""
        for manifest in sorted(self.folder.parent.glob("*/manifest.json")):
            if any(True for _pair in self._ours_in(manifest.parent)):
                return manifest.parent
        return None

    @staticmethod
    def _manifest_of(folder: Path) -> Dict[str, object]:
        try:
            data = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _ours_in(self, folder: Path) -> Iterator[Tuple[Path, Path]]:
        for relative, written in (self._manifest_of(folder).get("files") or {}).items():
            game_file, original = self.project / relative, folder / "files" / relative
            if game_file.is_file() and original.is_file() and digest(game_file) == written:
                yield game_file, original

    def _read(self) -> Dict[str, object]:
        return self._manifest_of(self._source)

    def language(self) -> str:
        return str(self._read().get("language") or "")

    def current(self) -> List[Tuple[Path, Path]]:
        """(file of the game, its original) for every file that still is what we wrote.

        A file the game's update or the player changed is theirs again: its old original is not used.
        """
        return list(self._ours_in(self._source))

    def record(self, changed: Iterable[Tuple[Path, Path]], language: str) -> None:
        """*changed*: (file of the game, copy of it from before this run)."""
        changed = list(changed)
        if changed and self._source != self.folder:
            shutil.copytree(self._source, self.folder, dirs_exist_ok=True)
            self._source = self.folder
        # The game's files are already the new ones: what they were is told by the copies from before this run.
        data = self._read()
        files: Dict[str, str] = dict(data.get("files") or {})
        count = 0
        for game_file, before in changed:
            relative = _as_on_disk(self.project, game_file.relative_to(self.project))
            kept = self.folder / "files" / relative
            # What we wrote last time is not the original; the one kept from the first run is.
            if files.get(relative) != digest(before) or not kept.is_file():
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
