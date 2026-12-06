"""Update download, checksum verification, and staging preparation."""
from __future__ import annotations

import logging
from pathlib import Path
import shutil
import tarfile
import threading
from typing import Callable, Optional
import zipfile

from src.utils.downloader import (
    DownloadCancelled,
    DownloadError,
    download_verified,
    safe_extract,
)
from src.utils.update_checker import UpdateCheckResult, has_verified_asset
from src.utils.updater.apply import require_update_slot
from src.utils.updater.state import STAGING_DIR_NAME
from src.utils.updater.target import DIRECTORY_PACKAGES, UpdateTarget

logger = logging.getLogger(__name__)

_MIN_FREE_BYTES = 250 * 1024 * 1024  # 250 MB safety floor


def staging_root_for(target: UpdateTarget) -> Path:
    """Returns the staging directory on the same filesystem as *target*."""
    if target.kind in ("linux_appimage", "macos_dmg"):
        return target.install_path.parent / STAGING_DIR_NAME
    return target.install_path / STAGING_DIR_NAME


def check_free_disk_space(staging_root: Path, asset_size: int) -> None:
    """Raises ``DownloadError`` when free disk space is insufficient for staging + backup."""
    probe = staging_root.parent if staging_root.parent.exists() else Path.home()
    required = max(asset_size * 4, _MIN_FREE_BYTES)
    free = shutil.disk_usage(probe).free
    if free < required:
        free_mb = free // (1024 * 1024)
        req_mb = required // (1024 * 1024)
        raise DownloadError(
            f"Not enough free disk space for update ({free_mb} MB free, {req_mb} MB required)."
        )


def _check_cancelled(cancel_event: threading.Event | None) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise DownloadCancelled("Update cancelled before installation.")


def unpack_portable_tar(archive_path: Path, payload_dir: Path) -> None:
    """Strip the package root and preserve links confined to the final payload."""
    if not hasattr(tarfile, "data_filter"):
        raise DownloadError("This runtime does not support safe tar extraction.")
    payload_dir.mkdir()
    with tarfile.open(archive_path, "r:gz") as archive:
        members = []
        names: set[str] = set()
        package_root = "RenLocalizer"
        prefix = package_root + "/"
        for member in archive.getmembers():
            if member.name == package_root and member.isdir():
                continue
            relative = member.name.removeprefix(prefix)
            if (not member.name.startswith(prefix) or any(
                    part in ("", ".", "..") for part in relative.split("/")) or relative in names):
                raise DownloadError("The portable archive has an unexpected file layout.")
            names.add(relative)
            member.name = relative
            if member.islnk():
                if not member.linkname.startswith(prefix):
                    raise DownloadError("The portable archive has an unsupported hard link.")
                member.linkname = member.linkname.removeprefix(prefix)
            members.append(member)
        check_free_disk_space(payload_dir, sum(member.size for member in members) // 2)
        archive.extractall(payload_dir, members=members, filter=tarfile.data_filter)


def prepare_staged_update(
    result: UpdateCheckResult,
    target: UpdateTarget,
    *,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    status_cb: Optional[Callable[[str], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> Path:
    """Downloads, verifies, and extracts the release asset into staging."""
    if not target.can_auto_update or target.kind not in DIRECTORY_PACKAGES:
        raise DownloadError(f"Auto-update is not available ({target.reason}).")
    if result.asset_name != target.asset_name or not has_verified_asset(
        result.latest_version, result.asset_name, result.asset_url, result.asset_size, result.sha256
    ):
        raise DownloadError("Verified GitHub asset metadata is required for automatic installation.")

    _check_cancelled(cancel_event)
    require_update_slot(target)
    root = staging_root_for(target)
    if root.exists():
        shutil.rmtree(root)
    root.mkdir()
    archive_path = root / result.asset_name
    payload_dir = root / "payload"
    try:
        check_free_disk_space(root, result.asset_size)
        if status_cb:
            status_cb("verifying_meta")
            status_cb("downloading")
        download_verified(
            result.asset_url, archive_path, expected_sha256=result.sha256, expected_size=result.asset_size,
            strict_size=True, asset_name=result.asset_name, progress_cb=progress_cb,
            cancel_event=cancel_event, progress_interval_s=0.1,
        )
        _check_cancelled(cancel_event)
        if status_cb:
            status_cb("extracting")
        if target.kind == "linux_targz":
            unpack_portable_tar(archive_path, payload_dir)
            allowed = {"RenLocalizer", "RenLocalizerCLI", "RenLocalizer.sh", "_internal", "fonts"}
            executable = payload_dir / DIRECTORY_PACKAGES[target.kind]
            launch_files = [executable, payload_dir / "RenLocalizer.sh"]
            if any(not path.is_file() or not path.stat().st_mode & 0o100 for path in launch_files):
                raise DownloadError("The portable Linux launch files are incomplete.")
        else:
            with zipfile.ZipFile(archive_path) as archive:
                check_free_disk_space(root, sum(member.file_size for member in archive.infolist()) // 2)
            if safe_extract(archive_path, payload_dir, strip_top_dir=True):
                raise DownloadError("The update archive contains unsupported entries.")
            allowed = {"RenLocalizer.exe", "RenLocalizerCLI.exe", "RenLocalizer_SafeGraphics.bat", "_internal", "fonts"}
            executable = payload_dir / "RenLocalizer.exe"
        if (not executable.is_file() or not (payload_dir / "_internal").is_dir()
                or any(item.name not in allowed or item.is_symlink() for item in payload_dir.iterdir())):
            raise DownloadError("The update package has an unexpected layout.")
        _check_cancelled(cancel_event)
        archive_path.unlink()
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, tarfile.TarError):
        shutil.rmtree(root, ignore_errors=True)
        raise
    return payload_dir
