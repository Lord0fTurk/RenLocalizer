# -*- coding: utf-8 -*-
"""Undo information for one runtime installation.

Extracting BepInEx over a game is dozens of separate writes. When one of them fails (the game is
running, the disk is full), the game must be left as it was, not with half of two versions.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
import zipfile
from collections.abc import Callable, Iterable
from pathlib import Path

logger = logging.getLogger(__name__)


class InstallSnapshot:
    """Copies of the files an installation will replace and the list of files it will add."""

    def __init__(self, root: Path, names: Iterable[str]) -> None:
        self._root = root
        self._store = Path(tempfile.mkdtemp(prefix="ul_install_"))
        self._replaced: list[Path] = []
        self._added: list[Path] = []
        self._added_dirs: set[Path] = set()
        try:
            for name in names:
                self._remember(root / name)
        except OSError:
            self.discard()
            raise

    @classmethod
    def for_archives(cls, root: Path, archives: Iterable[Path], extra: Iterable[str] = ()) -> InstallSnapshot:
        """Snapshot of everything the archives (and the ``extra`` files) can touch."""
        names: list[str] = list(extra)
        for archive in archives:
            with zipfile.ZipFile(archive) as zf:
                names.extend(info.filename for info in zf.infolist() if not info.is_dir())
        return cls(root, dict.fromkeys(names))

    def _remember(self, target: Path) -> None:
        relative = target.relative_to(self._root)
        if target.is_file():
            copy = self._store / relative
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, copy)
            self._replaced.append(relative)
            return
        self._added.append(relative)
        self._added_dirs.update(p for p in relative.parents if p != Path(".") and not (self._root / p).exists())

    def restore(self) -> None:
        """Put the replaced files back and delete the added ones; problems are logged, never raised."""
        for relative in self._added:
            self._attempt(lambda path=self._root / relative: path.unlink(missing_ok=True), relative)
        for relative in self._replaced:
            self._attempt(lambda name=relative: self._put_back(name), relative)
        for relative in sorted(self._added_dirs, key=lambda path: len(path.parts), reverse=True):
            folder = self._root / relative
            if folder.is_dir() and not any(folder.iterdir()):
                self._attempt(folder.rmdir, relative)
        logger.info("Undid the incomplete installation in %s", self._root)

    def _put_back(self, relative: Path) -> None:
        target, copy = self._root / relative, self._store / relative
        if not target.is_file() or target.read_bytes() != copy.read_bytes():
            shutil.copy2(copy, target)

    @staticmethod
    def _attempt(action: Callable[[], object], relative: Path) -> None:
        try:
            action()
        except OSError as exc:
            logger.error("Could not undo the change to %s: %s", relative, exc)

    def discard(self) -> None:
        """Delete the copies (the installation succeeded or was undone)."""
        shutil.rmtree(self._store, ignore_errors=True)
