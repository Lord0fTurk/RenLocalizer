# -*- coding: utf-8 -*-
"""Copies of a game's translation, taken before it is translated from scratch.

They live in the app's data folder: XUnity loads every ``*.txt`` below its translation folder.
A copy also holds the cached lines the new run replaces; otherwise the next normal run would bring
the rejected translation back.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import shutil
import time
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from src.games.unity.file_ops import safe_write
from src.games.unity.paths import get_data_dir

logger = logging.getLogger(__name__)

_MANIFEST = "manifest.json"
_KEEP = 3


@dataclass(frozen=True)
class CachedLines:
    """Cache entries of one engine as they were."""

    scope: str
    source_lang: str
    target_lang: str
    lines: dict[str, str]


@dataclass(frozen=True)
class Backup:
    """One stored copy: game files (relative path -> stored name, None = did not exist) and cached lines."""

    folder: Path
    created: float
    files: dict[str, str | None] = field(default_factory=dict)
    cached: CachedLines | None = None


def _backups_dir(game_root: Path, target_lang: str) -> Path:
    """Folder of one game and language; the hash keeps games with the same folder name apart."""
    root = game_root.resolve()
    digest = hashlib.sha256(str(root).casefold().encode("utf-8", errors="surrogatepass")).hexdigest()[:10]
    name = re.sub(r"[^\w.-]+", "_", root.name)[:40] or "game"
    return get_data_dir() / "backups" / f"{name}-{digest}" / re.sub(r"[^\w-]+", "_", target_lang)


def create_backup(
    game_root: Path, target_lang: str, files: Iterable[Path], cached: CachedLines | None = None
) -> Backup:
    """Copy ``files`` of the game; raises OSError when that fails, leaving nothing half-written."""
    created = time.time()
    folder = _backups_dir(game_root, target_lang) / f"{int(created * 1000):015d}"
    folder.mkdir(parents=True)
    stored: dict[str, str | None] = {}
    try:
        for index, path in enumerate(dict.fromkeys(files)):
            relative = path.relative_to(game_root).as_posix()
            stored[relative] = f"{index}.bin" if path.is_file() else None
            if stored[relative]:
                shutil.copyfile(path, folder / f"{index}.bin")
        manifest = {"created": created, "files": stored, "cached": asdict(cached) if cached else None}
        safe_write(folder / _MANIFEST, json.dumps(manifest, ensure_ascii=False), make_backup=False)
    except (OSError, ValueError):
        shutil.rmtree(folder, ignore_errors=True)
        raise
    for old in _folders(folder.parent)[_KEEP:]:
        shutil.rmtree(old, ignore_errors=True)
    logger.info("Backed up the %s translation of %s", target_lang, game_root.name)
    return Backup(folder, created, stored, cached)


def _folders(parent: Path) -> list[Path]:
    """Complete copies, newest first."""
    return sorted((p.parent for p in parent.glob(f"*/{_MANIFEST}")), key=lambda p: p.name, reverse=True)


def latest_backup(game_root: Path, target_lang: str) -> Backup | None:
    """The newest readable copy of the game's translation."""
    for folder in _folders(_backups_dir(game_root, target_lang)):
        try:
            data = json.loads((folder / _MANIFEST).read_text(encoding="utf-8"))
            cached = CachedLines(**data["cached"]) if data["cached"] else None
            return Backup(folder, float(data["created"]), dict(data["files"]), cached)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            logger.warning("Skipping the unreadable backup %s: %s", folder, exc)
    return None


def has_backup(game_root: Path, target_lang: str) -> bool:
    """Whether a copy exists (without reading it)."""
    return bool(_folders(_backups_dir(game_root, target_lang)))


def swap_backup(game_root: Path, target_lang: str, backup: Backup, cached: CachedLines | None) -> None:
    """Put a copy back into the game and keep what was there as the new copy, so this can be undone too.

    ``cached`` are the present cache entries of the lines in the copy. Raises OSError when a file
    cannot be written; the old copy then stays the newest one.
    """
    present = create_backup(game_root, target_lang, [game_root / name for name in backup.files], cached)
    try:
        for name, stored in backup.files.items():
            target = game_root / name
            if stored is None:
                target.unlink(missing_ok=True)
            else:
                safe_write(target, (backup.folder / stored).read_bytes(), make_backup=False)
    except OSError:
        shutil.rmtree(present.folder, ignore_errors=True)
        raise
    shutil.rmtree(backup.folder, ignore_errors=True)
