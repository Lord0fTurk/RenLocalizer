"""Update state persistence, single-instance lock, and boot health/cleanup."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
import json
import logging
import os
from pathlib import Path
import shutil
import time
from collections.abc import Iterator
from typing import BinaryIO
from typing import Any, Dict, Optional

from src.utils.path_manager import get_data_path
from src.utils.updater import target as target_module

logger = logging.getLogger(__name__)

# The apply helper runs from the staged package, whose folder never carries the
# ``.portable`` marker, so it cannot work out the app's data folder itself.
_DATA_DIR_OVERRIDE: Optional[Path] = None


def set_data_dir_override(path: Optional[Path]) -> None:
    global _DATA_DIR_OVERRIDE
    _DATA_DIR_OVERRIDE = Path(path) if path else None


def _base_dir(data_dir: Optional[Path]) -> Path:
    if data_dir is not None:
        return data_dir
    return _DATA_DIR_OVERRIDE if _DATA_DIR_OVERRIDE is not None else get_data_path()


STAGING_DIR_NAME = "_update_staging"
BACKUP_DIR_NAME = "_update_backup"
_STATE_FILENAME = "update_state.json"
_LOCK_FILENAME = "update.lock"
HEALTH_TOKEN_ENV = "RENLOCALIZER_UPDATE_TRANSACTION"
_ACTIVE_STATES = {"prepared", "applying", "awaiting_health"}
_held_locks: dict[Path, BinaryIO] = {}


@dataclass
class UpdateState:
    """Persisted state across an application self-update restart."""

    status: str
    target_version: str = ""
    previous_version: str = ""
    kind: str = ""
    install_path: str = ""
    backup_dir: str = ""
    staging_dir: str = ""
    boot_attempts: int = 0  # Retained for older state files.
    transaction_id: str = ""
    error: str = ""
    updated_at: float = 0.0


def state_file_path(data_dir: Optional[Path] = None) -> Path:
    base = _base_dir(data_dir)
    return base / _STATE_FILENAME


def lock_file_path(data_dir: Optional[Path] = None) -> Path:
    base = _base_dir(data_dir)
    return base / _LOCK_FILENAME


def updater_log_path(data_dir: Optional[Path] = None) -> Path:
    base = _base_dir(data_dir)
    log_dir = base / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir / "updater.log"


def load_update_state(data_dir: Optional[Path] = None) -> Optional[UpdateState]:
    path = state_file_path(data_dir)
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return UpdateState(
            status=str(raw.get("status") or ""),
            target_version=str(raw.get("target_version") or ""),
            previous_version=str(raw.get("previous_version") or ""),
            kind=str(raw.get("kind") or ""),
            install_path=str(raw.get("install_path") or ""),
            backup_dir=str(raw.get("backup_dir") or ""),
            staging_dir=str(raw.get("staging_dir") or ""),
            boot_attempts=int(raw.get("boot_attempts") or 0),
            transaction_id=str(raw.get("transaction_id") or ""),
            error=str(raw.get("error") or ""),
            updated_at=float(raw.get("updated_at") or 0.0),
        )
    except Exception as exc:
        logger.debug("Could not read update_state.json: %s", exc)
        return None


def save_update_state(state: UpdateState, data_dir: Optional[Path] = None) -> None:
    path = state_file_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(asdict(state), indent=2), encoding="utf-8")
    os.replace(tmp, path)


def clear_update_state(data_dir: Optional[Path] = None) -> None:
    state_file_path(data_dir).unlink(missing_ok=True)


def acquire_update_lock(data_dir: Optional[Path] = None) -> bool:
    """Get a kernel-managed exclusive lock, released when the process exits."""
    path = lock_file_path(data_dir)
    path = path.parent.resolve() / path.name
    if path in _held_locks or path.is_symlink():
        return False
    stream = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        stream = path.open("a+b")
        stream.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        if stream is not None:
            stream.close()
        return False
    _held_locks[path] = stream
    return True


def release_update_lock(data_dir: Optional[Path] = None) -> None:
    """Close the lock handle and keep the lock file's identity stable."""
    path = lock_file_path(data_dir)
    stream = _held_locks.pop(path.parent.resolve() / path.name, None)
    if stream is not None:
        stream.close()


@contextmanager
def linux_runtime_lock(install: Path, *, exclusive: bool = False, timeout: float = 0) -> Iterator[None]:
    """Keep portable executables and the installation swap from overlapping."""
    import fcntl

    lock = install / ".renlocalizer-runtime.lock"
    if lock.is_symlink():
        raise OSError("Redirected runtime lock file.")
    with lock.open("a+b") as stream:
        deadline = time.monotonic() + timeout
        mode = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
        while True:
            try:
                fcntl.flock(stream.fileno(), mode | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    message = (
                        "Close the other RenLocalizer instances before updating."
                        if exclusive else "RenLocalizer is installing an update. Try again after installation."
                    )
                    raise TimeoutError(message) from None
                time.sleep(0.25)
        yield


def update_is_active(state: UpdateState | None) -> bool:
    return state is not None and state.status in _ACTIVE_STATES


def health_marker(staging: Path, transaction_id: str) -> Path:
    if len(transaction_id) != 32 or any(ch not in "0123456789abcdef" for ch in transaction_id):
        raise ValueError("Invalid update transaction ID")
    return staging / f"healthy-{transaction_id}"


def _trusted_artifact_paths(install_path: Path | None = None) -> tuple[Path, Path, Path] | None:
    """Derive mutation roots from the running application, never saved state."""
    target = target_module.resolve_update_target()
    if target.kind not in ("windows_zip", "linux_targz", "macos_dmg", "linux_appimage"):
        return None
    install = target.install_path.resolve()
    if install_path is not None and install_path.resolve() != install:
        return None
    root = install.parent if target.kind in ("macos_dmg", "linux_appimage") else install
    staging, backup = root / STAGING_DIR_NAME, root / BACKUP_DIR_NAME
    if staging.resolve() != staging or backup.resolve() != backup:
        logger.warning("Ignoring redirected updater artifact directories")
        return None
    return install, staging, backup


def _state_paths_are_trusted(state: UpdateState, paths: tuple[Path, Path, Path]) -> bool:
    """Reject persisted paths outside the exact installation artifact locations."""
    install, staging, backup = paths
    try:
        return (
            bool(state.install_path)
            and Path(state.install_path).is_absolute()
            and Path(state.install_path).resolve() == install
            and all(
                not saved or (Path(saved).is_absolute() and Path(saved).resolve() == expected)
                for saved, expected in ((state.staging_dir, staging), (state.backup_dir, backup))
            )
        )
    except (OSError, ValueError, RuntimeError):
        return False


def cleanup_update_artifacts(install_path: Optional[Path] = None, state: Optional[UpdateState] = None) -> None:
    """Remove only the running installation's canonical staging and backup roots."""
    paths = _trusted_artifact_paths(install_path)
    if paths is None or (state is not None and not _state_paths_are_trusted(state, paths)):
        logger.warning("Ignoring untrusted updater cleanup paths")
        return
    artifacts = paths[1:2] if state is not None and state.status in ("failed", "rolled_back") else paths[1:]
    for path in artifacts:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)


def check_boot_health_on_startup(data_dir: Optional[Path] = None) -> Optional[UpdateState]:
    """Read valid state without asking the running executable to replace itself."""
    state = load_update_state(data_dir)
    if state is None:
        return None
    paths = _trusted_artifact_paths()
    if paths is None or not _state_paths_are_trusted(state, paths):
        logger.warning("Ignoring update state for an untrusted installation path")
        return None
    return state


def recover_interrupted_update(state: UpdateState, data_dir: Path, running_version: str) -> bool:
    """Settle a transaction whose helper died (power loss, killed process).

    The helper holds the update lock for the whole installation, so getting the
    lock means nothing will ever finish this transaction. False while it runs.
    """
    if not acquire_update_lock(data_dir):
        return False
    try:
        # The helper may have finished between our read and taking the lock.
        state = load_update_state(data_dir) or state
        if not update_is_active(state):
            return True
        backup = Path(state.backup_dir) if state.backup_dir else None
        swapped = backup is not None and backup.is_dir() and any(
            not item.name.startswith(".lockprobe_") for item in backup.iterdir()
        )
        stranded = False
        if backup is not None and backup.is_dir() and not swapped:
            # The helper died while testing for locks: put the tested file back.
            for item in list(backup.iterdir()):
                original = Path(state.install_path) / item.name.removeprefix(".lockprobe_")
                try:
                    if original.exists():
                        raise FileExistsError(original)
                    os.replace(item, original)
                except OSError as exc:
                    logger.warning("Could not restore %s: %s", original, exc)
                    stranded = True
        if state.status == "applying" and not swapped and not stranded:
            settled = replace(state, status="cancelled", error="The update was interrupted before any file changed.")
        elif (state.status == "awaiting_health"
              and running_version.removeprefix("v") == state.target_version.removeprefix("v")):
            # Every file was replaced; the backup is removed once the window shows.
            settled = replace(state, status="health_ok")
        else:
            settled = replace(state, status="failed", error=(
                "The update was interrupted. If anything misbehaves, reinstall RenLocalizer. "
                f"The previous files are in {state.backup_dir}"
            ))
        save_update_state(settled, data_dir)
        logger.warning("Recovered an interrupted update: %s -> %s", state.status, settled.status)
        return True
    finally:
        release_update_lock(data_dir)


def mark_update_healthy(
    install_path: Optional[Path] = None,
    data_dir: Optional[Path] = None,
    *,
    running_version: str = "",
    transaction_id: str = "",
) -> Optional[Dict[str, Any]]:
    """Notify the helper only after the requested child rendered its interface."""
    state = check_boot_health_on_startup(data_dir)
    if state is None:
        return None
    if install_path is not None and Path(state.install_path).resolve() != install_path.resolve():
        return None
    if state.status == "awaiting_health" and state.transaction_id:
        if (transaction_id != state.transaction_id
                or running_version.removeprefix("v") != state.target_version.removeprefix("v")
                or not state.staging_dir):
            return None
        health_marker(Path(state.staging_dir), transaction_id).touch()
        return {"event": "updated", "version": state.target_version, "error": ""}
    if state.status == "health_ok" and running_version.removeprefix("v") == state.target_version.removeprefix("v"):
        if acquire_update_lock(data_dir):
            try:
                cleanup_update_artifacts(install_path, state)
            finally:
                release_update_lock(data_dir)
    if state.status in ("failed", "rolled_back"):
        # Report it once. A backup that still holds files keeps blocking updates.
        if acquire_update_lock(data_dir):
            try:
                if state.status == "rolled_back":
                    # The old version is back: the rejected package is only wasted space.
                    cleanup_update_artifacts(install_path, state)
                    try:
                        Path(state.backup_dir).rmdir()
                    except OSError as exc:
                        logger.debug("Kept the update backup folder: %s", exc)
                clear_update_state(data_dir)
            finally:
                release_update_lock(data_dir)
        return {"event": state.status, "version": state.target_version, "error": state.error}
    return None
