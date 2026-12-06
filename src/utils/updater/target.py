"""Platform, package kind, and install target resolution for auto-updates."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import platform
import sys
import tarfile
import tempfile
from typing import Optional

from src.utils.path_manager import is_appimage

ASSET_WINDOWS_ZIP = "RenLocalizer-Windows-x64.zip"
ASSET_LINUX_APPIMAGE = "RenLocalizer-Linux-x64.AppImage"
ASSET_LINUX_TARGZ = "RenLocalizer-Linux-x64.tar.gz"
ASSET_MACOS_DMG = "RenLocalizer-macOS-arm64.dmg"
SHA256_SUMS_NAME = "SHA256SUMS.txt"
DIRECTORY_PACKAGES = {"windows_zip": "RenLocalizer.exe", "linux_targz": "RenLocalizer"}


@dataclass(frozen=True)
class UpdateTarget:
    """Resolved update target for the running RenLocalizer instance."""

    kind: str
    asset_name: str
    install_path: Path
    executable_path: Path
    can_auto_update: bool
    reason: str = ""


def _is_dir_writable(directory: Path) -> bool:
    """Probes real write access (``os.access`` can lie under Windows UAC)."""
    if not directory.is_dir():
        return False
    try:
        fd, tmp = tempfile.mkstemp(prefix=".rl_write_", dir=str(directory))
        os.close(fd)
        Path(tmp).unlink(missing_ok=True)
        return True
    except OSError:
        return False


def _find_macos_app_bundle(exe_path: Path) -> Optional[Path]:
    """Returns ``.../RenLocalizer.app`` when *exe_path* lives inside a bundle."""
    try:
        if (
            exe_path.parent.name == "MacOS"
            and exe_path.parent.parent.name == "Contents"
            and exe_path.parent.parent.parent.suffix.lower() == ".app"
        ):
            return exe_path.parent.parent.parent
    except IndexError:
        pass
    return None


def _resolve_macos_target(exe_path: Path) -> UpdateTarget:
    machine = (platform.machine() or "").lower()
    if machine not in ("arm64", "aarch64"):
        return UpdateTarget(
            kind="unsupported",
            asset_name="",
            install_path=exe_path.parent,
            executable_path=exe_path,
            can_auto_update=False,
            reason="unsupported_arch",
        )
    if "/AppTranslocation/" in exe_path.as_posix():
        return UpdateTarget(
            kind="macos_dmg",
            asset_name=ASSET_MACOS_DMG,
            install_path=exe_path.parent,
            executable_path=exe_path,
            can_auto_update=False,
            reason="translocated",
        )
    bundle = _find_macos_app_bundle(exe_path)
    if bundle is None:
        return UpdateTarget(
            kind="unsupported",
            asset_name="",
            install_path=exe_path.parent,
            executable_path=exe_path,
            can_auto_update=False,
            reason="unsupported_bundle",
        )
    return UpdateTarget(
        kind="macos_dmg",
        asset_name=ASSET_MACOS_DMG,
        install_path=bundle,
        executable_path=exe_path,
        can_auto_update=False,
        reason="manual_install",
    )


def is_linux_portable_install(install_dir: Path) -> bool:
    return (
        not is_appimage()
        and (install_dir / "RenLocalizer").is_file()
        and (install_dir / "_internal").is_dir()
        and (install_dir / "RenLocalizer.sh").is_file()
    )


def _resolve_linux_target(exe_path: Path) -> UpdateTarget:
    machine = (platform.machine() or "").lower()
    if machine not in ("x86_64", "amd64"):
        return UpdateTarget(
            kind="unsupported",
            asset_name="",
            install_path=exe_path.parent,
            executable_path=exe_path,
            can_auto_update=False,
            reason="unsupported_arch",
        )
    if is_appimage():
        appimage_env = os.environ.get("APPIMAGE") or os.environ.get("APP_IMAGE") or ""
        if not appimage_env:
            return UpdateTarget(
                kind="linux_appimage",
                asset_name=ASSET_LINUX_APPIMAGE,
                install_path=exe_path,
                executable_path=exe_path,
                can_auto_update=False,
                reason="not_writable",
            )
        appimage_path = Path(appimage_env).resolve()
        return UpdateTarget(
            kind="linux_appimage",
            asset_name=ASSET_LINUX_APPIMAGE,
            install_path=appimage_path,
            executable_path=appimage_path,
            can_auto_update=False,
            reason="manual_install",
        )
    install_dir = exe_path.parent
    compatible = (
        exe_path.name == DIRECTORY_PACKAGES["linux_targz"]
        and is_linux_portable_install(install_dir)
        and hasattr(tarfile, "data_filter")
    )
    writable = compatible and _is_dir_writable(install_dir)
    return UpdateTarget(
        kind="linux_targz",
        asset_name=ASSET_LINUX_TARGZ,
        install_path=install_dir,
        executable_path=exe_path,
        can_auto_update=writable,
        reason="" if writable else ("not_writable" if compatible else "manual_install"),
    )


def resolve_update_target() -> UpdateTarget:
    """Determines the update package kind and target path for this process."""
    exe_path = Path(sys.executable).resolve()
    system = platform.system()

    if not getattr(sys, "frozen", False):
        default_asset = {
            "Windows": ASSET_WINDOWS_ZIP,
            "Darwin": ASSET_MACOS_DMG,
            "Linux": ASSET_LINUX_TARGZ,
        }.get(system, "")
        return UpdateTarget(
            kind="unsupported",
            asset_name=default_asset,
            install_path=exe_path.parent,
            executable_path=exe_path,
            can_auto_update=False,
            reason="not_frozen",
        )

    if system == "Windows":
        install_dir = exe_path.parent
        compatible = exe_path.name.lower() == "renlocalizer.exe"
        writable = compatible and _is_dir_writable(install_dir)
        return UpdateTarget(
            kind="windows_zip",
            asset_name=ASSET_WINDOWS_ZIP,
            install_path=install_dir,
            executable_path=exe_path,
            can_auto_update=writable,
            reason="" if writable else ("not_writable" if compatible else "manual_install"),
        )
    if system == "Linux":
        return _resolve_linux_target(exe_path)
    if system == "Darwin":
        return _resolve_macos_target(exe_path)

    return UpdateTarget(
        kind="unsupported",
        asset_name="",
        install_path=exe_path.parent,
        executable_path=exe_path,
        can_auto_update=False,
        reason="unsupported_os",
    )
