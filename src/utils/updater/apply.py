"""Safe swap, backup/rollback, helper launch, and relaunch logic."""
from __future__ import annotations

import argparse
from contextlib import nullcontext
from dataclasses import replace
import json
import logging
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
from uuid import uuid4
from typing import Dict, List, Optional

from src.utils.updater.state import (
    BACKUP_DIR_NAME,
    HEALTH_TOKEN_ENV,
    STAGING_DIR_NAME,
    UpdateState,
    acquire_update_lock,
    health_marker,
    linux_runtime_lock,
    load_update_state,
    release_update_lock,
    save_update_state,
    set_data_dir_override,
    state_file_path,
    updater_log_path,
)
from src.utils.updater.target import DIRECTORY_PACKAGES, UpdateTarget

_LOCK_WAIT_TIMEOUT_S = 25.0
_LOCK_RETRY_INTERVAL_S = 0.25
# The first start of a new version is slow on a hard disk or under an antivirus scan.
_HEALTH_TIMEOUT_S = 180.0
_RENAME_RETRY_S = 20.0
_HANDOFF_TIMEOUT_S = 15.0
_PREPARED_TIMEOUT_S = 60.0


def _detached_popen_kwargs() -> Dict[str, object]:
    if sys.platform == "win32":
        flags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200
        )
        return {"creationflags": flags, "close_fds": True}
    return {"start_new_session": True, "close_fds": True}


def _child_environment() -> dict[str, str]:
    env = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
    if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
        original = env.pop("LD_LIBRARY_PATH_ORIG", "")
        env.pop("LD_LIBRARY_PATH", None)
        if original:
            env["LD_LIBRARY_PATH"] = original
    return env


def _relaunch_app(
    kind: str,
    install_path: Path,
    executable_path: Path,
    relaunch_args: List[str],
    *,
    transaction_id: str = "",
) -> subprocess.Popen:
    env = _child_environment()
    env.pop(HEALTH_TOKEN_ENV, None)
    if transaction_id:
        env[HEALTH_TOKEN_ENV] = transaction_id
    return subprocess.Popen(
        [str(executable_path), *relaunch_args], cwd=str(install_path), env=env, **_detached_popen_kwargs()
    )


def require_update_slot(target: UpdateTarget) -> None:
    """Protect interrupted transactions and preserve the only rollback copy."""
    install = target.install_path.resolve()
    backup = install / BACKUP_DIR_NAME
    staging = install / STAGING_DIR_NAME
    if backup.resolve() != backup or staging.resolve() != staging:
        raise OSError("Updater directories must be inside the installation.")
    current = load_update_state(install)
    if current is not None and (
        current.status in ("applying", "awaiting_health")
        or (current.status == "prepared" and time.time() - current.updated_at < _PREPARED_TIMEOUT_S)
    ):
        raise OSError(f"Previous update is active or needs recovery. Backup: {backup}")
    if backup.is_dir() and any(backup.iterdir()):
        raise OSError(f"A previous update backup requires attention: {backup}")


def launch_apply_helper(
    payload_dir: Path,
    target: UpdateTarget,
    *,
    target_version: str,
    previous_version: str,
    relaunch_args: List[str],
) -> subprocess.Popen:
    """Reserve the transaction before starting the staged process."""
    install = target.install_path.resolve()
    staging = install / STAGING_DIR_NAME
    if not target.can_auto_update or target.kind not in DIRECTORY_PACKAGES or payload_dir.resolve() != staging / "payload":
        raise OSError("The update package does not match this installation.")
    require_update_slot(target)
    helper = payload_dir / target.executable_path.name
    if not helper.is_file():
        raise FileNotFoundError(f"Staged helper executable not found: {helper}")

    transaction = UpdateState(
        status="prepared",
        target_version=target_version,
        previous_version=previous_version,
        kind=target.kind,
        install_path=str(install),
        backup_dir=str(install / BACKUP_DIR_NAME),
        staging_dir=str(staging),
        updated_at=time.time(),
        transaction_id=uuid4().hex,
    )
    save_update_state(transaction, install)
    try:
        return subprocess.Popen(
            [str(helper), "--apply-update", "--update-install", str(install),
             "--update-transaction", transaction.transaction_id,
             "--update-relaunch-args", json.dumps(relaunch_args),
             "--update-data-dir", str(state_file_path().parent)],
            env=_child_environment(), **_detached_popen_kwargs(),
        )
    except OSError as exc:
        save_update_state(replace(transaction, status="cancelled", error=str(exc)), install)
        raise


def _wait_until_unlocked(
    exe_path: Path,
    backup_dir: Path,
    log: logging.Logger,
    extra_paths: Optional[List[Path]] = None,
) -> None:
    """Waits until the package can be moved out of the way (all app processes exited).

    A running ``.exe`` can still be renamed on Windows, so probing it alone
    returns at once. Renaming a directory fails while any file inside it is
    open (loaded DLLs), so every entry about to be replaced is probed too.
    """
    deadline = time.monotonic() + _LOCK_WAIT_TIMEOUT_S
    backup_dir.mkdir(parents=True, exist_ok=True)
    probes: List[Path] = []
    seen_probes: set = set()
    for p in [exe_path, *(extra_paths or [])]:
        key = str(p)
        if key not in seen_probes:
            seen_probes.add(key)
            probes.append(p)
    while time.monotonic() < deadline:
        try:
            for path in probes:
                probe_dest = backup_dir / f".lockprobe_{path.name}"
                # Recover a file left in probe_dest if a previous restore failed transiently.
                if not path.exists() and probe_dest.exists():
                    os.replace(str(probe_dest), str(path))
                if not path.exists():
                    continue
                os.replace(str(path), str(probe_dest))
                try:
                    os.replace(str(probe_dest), str(path))
                except OSError:
                    # Never leave a probed target stranded in backup_dir.
                    while time.monotonic() < deadline and probe_dest.exists():
                        time.sleep(_LOCK_RETRY_INTERVAL_S)
                        try:
                            os.replace(str(probe_dest), str(path))
                            break
                        except OSError:
                            continue
                    if probe_dest.exists():
                        raise
            return
        except OSError as exc:
            log.debug("Target still locked (%s); retrying...", exc)
            time.sleep(_LOCK_RETRY_INTERVAL_S)
    raise TimeoutError(
        "RenLocalizer processes did not close in time. Please close all open windows and try again."
    )


def _rename(source: Path, dest: Path) -> None:
    """Rename, waiting out a short lock (antivirus, a process that is still closing)."""
    deadline = time.monotonic() + _RENAME_RETRY_S
    while True:
        try:
            os.replace(str(source), str(dest))
            return
        except OSError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(_LOCK_RETRY_INTERVAL_S)


def restore_from_backup(install_path: Path, backup_dir: Path, *, additions: tuple[str, ...] = ()) -> bool:
    """Put the backed-up entries back and take out what the update introduced.

    The new entries are renamed aside, never deleted in place: a single locked
    file would leave a half-deleted package. When one cannot be moved, the ones
    already moved return, so the installation stays one complete version.
    """
    if not backup_dir.is_dir():
        return False
    saved = {item: install_path / item.name.removeprefix(".lockprobe_") for item in backup_dir.iterdir()}
    # Shorter than "payload/_internal", which fitted: a longer name would push deep
    # files over Windows' 260 characters, where the app can no longer delete them.
    aside = install_path / STAGING_DIR_NAME / "old"
    moved: List[tuple[Path, Path]] = []
    try:
        for current in dict.fromkeys([*saved.values(), *(install_path / name for name in additions)]):
            if not current.exists():
                continue
            aside.mkdir(parents=True, exist_ok=True)
            parked = aside / uuid4().hex[:8]
            _rename(current, parked)
            moved.append((parked, current))
    except OSError:
        for parked, current in reversed(moved):
            try:
                _rename(parked, current)
            except OSError:
                logging.getLogger(__name__).exception("Could not return %s to %s", parked, current)
        return False
    ok = True
    for item, dest in saved.items():
        try:
            _rename(item, dest)
        except OSError:
            ok = False
    if ok:
        shutil.rmtree(aside, ignore_errors=True)
    return ok


def _install_item(staged_item: Path, dest_item: Path, log: logging.Logger) -> None:
    """Moves a staged entry to *dest_item*; copies it when the move is blocked.

    The helper runs from the staged package, so Windows keeps its own loaded
    DLLs locked and renaming (or deleting) ``payload/_internal`` fails. Copying
    leaves the staged source behind; the updated app removes the staging folder
    on its first healthy start.
    """
    try:
        os.replace(str(staged_item), str(dest_item))
        return
    except OSError as exc:
        log.info("Rename blocked (%s); copying %s instead", exc, staged_item.name)
    if staged_item.is_dir():
        shutil.copytree(staged_item, dest_item, symlinks=True)
    else:
        shutil.copy2(str(staged_item), str(dest_item))


def _swap_directory_payload(
    payload_dir: Path,
    install_path: Path,
    backup_dir: Path,
    log: logging.Logger,
    *,
    keep_runtime: bool = False,
) -> None:
    """Replaces only package entries present in *payload_dir*, preserving user data.

    Every slow copy happens first, next to the installation. The installed files
    are then exchanged with renames only, so a power cut during the copy leaves
    the old version untouched.
    """
    backup_dir.mkdir(parents=True, exist_ok=True)
    if any(backup_dir.iterdir()):
        raise OSError(f"Existing rollback files must be preserved: {backup_dir}")

    ready_dir = payload_dir.parent / "ready"
    if ready_dir.exists():
        shutil.rmtree(ready_dir)
    ready_dir.mkdir(parents=True)
    names = sorted(item.name for item in payload_dir.iterdir())
    for name in names:
        log.info("Preparing %s", name)
        if keep_runtime and name == "_internal":
            # The Linux helper can load more modules from its staged runtime.
            shutil.copytree(payload_dir / name, ready_dir / name, symlinks=True)
        else:
            _install_item(payload_dir / name, ready_dir / name, log)

    for name in names:
        dest_item = install_path / name
        if dest_item.exists():
            log.info("Backing up %s", dest_item)
            _rename(dest_item, backup_dir / name)
        log.info("Installing %s", dest_item)
        _rename(ready_dir / name, dest_item)


def _kill_process_tree(process: subprocess.Popen) -> None:
    """Stop the app and its children: a safe-graphics relaunch runs as a child
    process and would keep the package files locked."""
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True,
                           timeout=15, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.killpg(process.pid, signal.SIGKILL)  # started with its own session
    except (OSError, subprocess.SubprocessError) as exc:
        logging.getLogger(__name__).warning("Could not stop the process tree: %s", exc)
    if process.poll() is None:
        process.kill()
    process.wait(timeout=10)


def _wait_for_health(process: subprocess.Popen, marker: Path) -> None:
    """Wait for the exact launched instance to acknowledge a usable window."""
    deadline = time.monotonic() + _HEALTH_TIMEOUT_S
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("The updated application exited before confirming startup.")
        if marker.is_file():
            return
        time.sleep(_LOCK_RETRY_INTERVAL_S)
    _kill_process_tree(process)
    raise TimeoutError("The updated application did not confirm startup in time.")


def apply_staged_update(
    *,
    payload_dir: Path,
    install_path: Path,
    executable_path: Path,
    backup_dir: Path,
    kind: str,
    target_version: str,
    relaunch_args: List[str],
    log: Optional[logging.Logger] = None,
    transaction: UpdateState | None = None,
    state_dir: Path | None = None,
) -> bool:
    """Supervise installation, startup confirmation, and recovery."""
    log = log or logging.getLogger(__name__)
    transaction = transaction or UpdateState(
        status="prepared", kind=kind, target_version=target_version, install_path=str(install_path),
        backup_dir=str(backup_dir), staging_dir=str(payload_dir.parent), transaction_id=uuid4().hex,
    )
    marker = health_marker(payload_dir.parent, transaction.transaction_id)
    additions: tuple[str, ...] = ()
    process = None
    swapping_started = False
    linux = kind == "linux_targz"
    try:
        entries = [install_path / item.name for item in payload_dir.iterdir()]
        save_update_state(replace(transaction, status="applying"), state_dir)
        guard = linux_runtime_lock(install_path, exclusive=True, timeout=_LOCK_WAIT_TIMEOUT_S) if linux else nullcontext()
        with guard:
            if not linux:
                _wait_until_unlocked(executable_path, backup_dir, log, entries)
            additions = tuple(item.name for item in entries if not item.exists())
            swapping_started = True
            _swap_directory_payload(payload_dir, install_path, backup_dir, log, keep_runtime=linux)
            save_update_state(replace(transaction, status="awaiting_health"), state_dir)
        process = _relaunch_app(
            kind, install_path, executable_path, relaunch_args, transaction_id=transaction.transaction_id
        )
        _wait_for_health(process, marker)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        log.exception("Update did not complete: %s", exc)
        if process is not None and process.poll() is None:
            log.error("Updated process still running; preserving recovery files at %s", backup_dir)
            rolled_back = False
        elif linux and not swapping_started:
            # An existing instance kept its lock. No package entry was touched.
            rolled_back = True
        else:
            try:
                recovery_guard = linux_runtime_lock(install_path, exclusive=True, timeout=10) if linux else nullcontext()
                with recovery_guard:
                    rolled_back = restore_from_backup(install_path, backup_dir, additions=additions)
            except OSError:
                log.exception("Could not obtain exclusive access for rollback")
                rolled_back = False
        error = str(exc) if rolled_back else f"{exc} Recovery backup: {backup_dir}"
        try:
            save_update_state(
                replace(transaction, status="rolled_back" if rolled_back else "failed", error=error), state_dir
            )
        except OSError:
            log.exception("Could not record update recovery result")
        if rolled_back and (not linux or swapping_started):
            try:
                _relaunch_app(kind, install_path, executable_path, relaunch_args)
            except OSError:
                log.exception("The previous version was restored but could not be restarted")
        return False

    log.info("Update to %s confirmed", target_version)
    try:
        save_update_state(replace(transaction, status="health_ok"), state_dir)
        shutil.rmtree(backup_dir)
    except OSError:
        log.warning("Could not finalize confirmed update; preserving any remaining backup", exc_info=True)
    return True


def run_apply_helper_cli(argv: List[str]) -> int:
    """Accept only a reserved transaction for this verified staged executable."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--apply-update", action="store_true")
    parser.add_argument("--update-install", required=True)
    parser.add_argument("--update-transaction", required=True)
    parser.add_argument("--update-relaunch-args", default="[]")
    parser.add_argument("--update-data-dir", default="")
    args = parser.parse_args(argv)
    if args.update_data_dir:
        set_data_dir_override(Path(args.update_data_dir))

    install = Path(args.update_install).resolve()
    staging = install / STAGING_DIR_NAME
    backup = install / BACKUP_DIR_NAME
    payload = staging / "payload"
    helper = Path(sys.executable).resolve()
    kind = {"win32": "windows_zip", "linux": "linux_targz"}.get(sys.platform)
    if kind is None:
        return 1
    executable = install / DIRECTORY_PACKAGES[kind]
    if (not getattr(sys, "frozen", False) or helper != payload / executable.name
            or staging.resolve() != staging or backup.resolve() != backup):
        return 1
    try:
        relaunch_args = json.loads(args.update_relaunch_args)
    except ValueError:
        return 1
    if not isinstance(relaunch_args, list) or not all(isinstance(arg, str) for arg in relaunch_args):
        return 1

    logging.basicConfig(filename=str(updater_log_path()), level=logging.INFO,
                        format="%(asctime)s [%(levelname)s] %(message)s")
    log = logging.getLogger("renlocalizer.updater")
    deadline = time.monotonic() + _HANDOFF_TIMEOUT_S
    while not acquire_update_lock(install):
        if time.monotonic() >= deadline:
            log.error("Timed out waiting for update handoff")
            return 1
        time.sleep(_LOCK_RETRY_INTERVAL_S)
    try:
        transaction = load_update_state(install)
        if (transaction is None or transaction.status != "prepared" or transaction.kind != kind
                or transaction.transaction_id != args.update_transaction
                or transaction.install_path != str(install) or transaction.staging_dir != str(staging)
                or transaction.backup_dir != str(backup)):
            log.error("No matching prepared update for this installation")
            return 1
        ok = apply_staged_update(payload_dir=payload, install_path=install, executable_path=executable,
                                 backup_dir=backup, kind=transaction.kind, target_version=transaction.target_version,
                                 relaunch_args=relaunch_args, log=log, transaction=transaction, state_dir=install)
        return 0 if ok else 1
    finally:
        release_update_lock(install)
