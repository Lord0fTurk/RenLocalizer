"""Recoverable backup and restore helpers for from-scratch retranslation.

Backups live under the application data directory (never inside ``game/tl/``)
so Ren'Py never scans backup scripts and collides on duplicate labels or strings.
"""

from __future__ import annotations

import filecmp
import logging
import os
from pathlib import Path
import shutil
import tempfile
import time
from typing import Optional

logger = logging.getLogger(__name__)

MAX_BACKUPS_PER_TARGET = 3
_BACKUP_EXTENSIONS = (".rpy", ".rpyc", ".json")


def has_existing_tl_files(tl_lang_dir: Path) -> bool:
    """Return True if *tl_lang_dir* contains at least one existing `.rpy` file."""
    if not tl_lang_dir or not tl_lang_dir.is_dir():
        return False
    for _, _, filenames in os.walk(tl_lang_dir):
        for name in filenames:
            if name.lower().endswith(".rpy"):
                return True
    return False


def _prune_old_backups(target_root: Path, keep: int = MAX_BACKUPS_PER_TARGET) -> None:
    """Keep at most *keep* newest timestamped backup directories under *target_root*."""
    if not target_root.is_dir():
        return
    dirs = sorted(
        (p for p in target_root.iterdir() if p.is_dir()),
        key=lambda p: p.name,
        reverse=True,
    )
    for stale in dirs[keep:]:
        shutil.rmtree(stale, ignore_errors=True)


def backup_tl_language_dir(
    tl_lang_dir: Path,
    data_dir: Path,
    project_id: str,
    target_lang: str,
) -> Optional[Path]:
    """Snapshot *tl_lang_dir* into ``data_dir/backups/<project_id>/<target_lang>/<ts>/``.

    Returns the backup directory path, or ``None`` when there is nothing to back up.
    """
    src_dir = Path(tl_lang_dir)
    if not has_existing_tl_files(src_dir):
        return None

    safe_project = "".join(c if c.isalnum() or c in "-_." else "_" for c in (project_id or "project"))
    safe_lang = "".join(c if c.isalnum() or c in "-_." else "_" for c in (target_lang or "lang"))
    target_root = Path(data_dir) / "backups" / safe_project / safe_lang
    target_root.mkdir(parents=True, exist_ok=True)

    stamp = time.strftime("%Y%m%d_%H%M%S")
    backup_dir = target_root / stamp
    suffix = 1
    while backup_dir.exists():
        backup_dir = target_root / f"{stamp}_{suffix}"
        suffix += 1

    copied = 0
    for root, _, filenames in os.walk(src_dir):
        rel_root = Path(root).relative_to(src_dir)
        for name in filenames:
            if not name.lower().endswith(_BACKUP_EXTENSIONS):
                continue
            src_file = Path(root) / name
            dest_file = backup_dir / rel_root / name
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dest_file)
            copied += 1

    if copied == 0:
        shutil.rmtree(backup_dir, ignore_errors=True)
        return None

    _prune_old_backups(target_root)
    logger.info("Backed up %d translation file(s) to %s", copied, backup_dir)
    return backup_dir


def restore_tl_backup(backup_dir: Optional[Path], tl_lang_dir: Path) -> bool:
    """Restore each saved file atomically before removing files added by the run."""
    if not backup_dir or not Path(backup_dir).is_dir():
        return False

    src_dir = Path(backup_dir)
    dest_dir = Path(tl_lang_dir)
    snapshot = {
        file.relative_to(src_dir): file for file in src_dir.rglob("*") if file.is_file()
    }
    restored = True
    filecmp.clear_cache()
    for relative_path, source in snapshot.items():
        destination = dest_dir / relative_path
        try:
            if destination.is_file() and filecmp.cmp(source, destination, shallow=False):
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            fd, temp_name = tempfile.mkstemp(dir=destination.parent, suffix=".tmp")
            os.close(fd)
            temporary = Path(temp_name)
            try:
                shutil.copy2(source, temporary)
                os.replace(temporary, destination)
            finally:
                temporary.unlink(missing_ok=True)
        except OSError as exc:
            logger.warning("Could not restore %s from %s: %s", destination, src_dir, exc)
            restored = False

    if not restored:
        return False

    for root, _, filenames in os.walk(dest_dir):
        for name in filenames:
            file = Path(root) / name
            if name.lower().endswith(_BACKUP_EXTENSIONS) and file.relative_to(dest_dir) not in snapshot:
                try:
                    file.unlink()
                except OSError as exc:
                    logger.warning("Could not remove partial translation file %s: %s", file, exc)
                    restored = False
    return restored
