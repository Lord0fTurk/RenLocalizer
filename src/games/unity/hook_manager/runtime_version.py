# -*- coding: utf-8 -*-
"""Versions of the installed BepInEx and XUnity, read from their DLLs, compared with the pinned packages."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pefile

logger = logging.getLogger(__name__)

Version = tuple[int, ...]

# BepInEx 6 builds all carry the file version 6.0.0.0; which build is installed is known from the package key.
_BEPINEX_DLL = Path("BepInEx") / "core" / "BepInEx.dll"
_XUNITY_DLL = Path("BepInEx") / "plugins" / "XUnity.AutoTranslator" / "XUnity.AutoTranslator.Plugin.Core.dll"
_PACKAGE_VERSION_RE = re.compile(r"[-_](\d+(?:\.\d+){1,3})\.zip$")


def dll_version(path: Path) -> Version | None:
    """Four-part file version of a DLL; None when it is missing or has none."""
    if not path.is_file():
        return None
    try:
        with pefile.PE(str(path), fast_load=True) as image:
            image.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
            info = getattr(image, "VS_FIXEDFILEINFO", None)
            if not info:
                return None
            high, low = info[0].FileVersionMS, info[0].FileVersionLS
    except (pefile.PEFormatError, OSError) as exc:
        logger.debug("No version in %s: %s", path.name, exc)
        return None
    return high >> 16, high & 0xFFFF, low >> 16, low & 0xFFFF


def package_version(filename: str) -> Version | None:
    """Version at the end of a package name ('BepInEx_win_x64_5.4.23.5.zip'), padded to four parts."""
    match = _PACKAGE_VERSION_RE.search(filename)
    if match is None:
        return None
    parts = tuple(int(part) for part in match.group(1).split("."))
    return parts + (0,) * (4 - len(parts))


def is_outdated(root: Path, bepinex_package: str, xunity_package: str) -> bool:
    """True when BepInEx 5 or XUnity in the game is older than the packages this program installs."""
    for dll, package in ((_BEPINEX_DLL, bepinex_package), (_XUNITY_DLL, xunity_package)):
        installed, pinned = dll_version(root / dll), package_version(package)
        if installed is not None and pinned is not None and installed < pinned:
            logger.info("%s is version %s, the current package has %s", dll.name, installed, pinned)
            return True
    return False
