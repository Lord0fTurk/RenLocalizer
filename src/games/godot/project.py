# -*- coding: utf-8 -*-
"""The files of a Godot game: its package, its launcher, and what we put next to them."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from src.games.godot.detect import OWN_PACKS, executables
from src.games.godot.langpack import MARKER, PACK_PREFIX, pack_code
from src.games.godot.patcher.overlay_patcher import OverlayPatcher
from src.games.godot.patcher.override_cfg import AUTOLOAD_KEY, remove_autoload
from src.games.godot.patcher.package import read_sidecar
from src.games.godot.pck.crypto import PCKKeyRequiredError
from src.games.godot.pck.reader import CustomPckSignatureError, PCKReader

FULL_COPY = "Game_Patched.pck"


def pick_game_file(folder: Path, key: str = "") -> Path:
    """The game's package: its largest .pck, or the executable that carries one."""
    legacy = {path.name.lower() for path in OverlayPatcher(folder).legacy_files()}
    packs = [path for path in folder.iterdir() if path.suffix.lower() == ".pck" and path.is_file()
             and path.name.lower() not in OWN_PACKS and path.name.lower() not in legacy]
    if packs:
        return max(packs, key=lambda path: path.stat().st_size)
    custom = None
    for path in sorted(executables(folder), key=lambda path: path.stat().st_size, reverse=True):
        try:
            PCKReader(path, key=key or None).open()
            return path
        except PCKKeyRequiredError:
            return path
        except CustomPckSignatureError as exc:
            custom = custom or exc
        except (OSError, ValueError):
            continue
    if custom is not None:
        raise custom
    raise FileNotFoundError(f"No Godot package in {folder}")


def extra_packs(folder: Path, main: Path) -> List[Path]:
    """Packs in the game's sub-folders, which the game mounts on top of its own: in the order of their names.

    Only sub-folders: a second package beside the main one is as often a backup the player made.
    """
    skip = {*OWN_PACKS, FULL_COPY.lower()}
    return sorted((path for path in folder.glob("*/*.pck") if path.is_file() and path.name.lower() not in skip
                   and not path.parent.name.lower().startswith("backup") and path.resolve() != main.resolve()),
                  key=lambda path: (path.parent.name.lower(), path.name.lower()))


def find_launcher(pack: Path) -> Optional[Path]:
    """What starts the game: the executable named like the package, else any."""
    found = executables(pack.parent) or [path for path in pack.parent.glob("*.sh") if path.is_file()]
    return min(found, key=lambda path: (path.stem.lower() != pack.stem.lower(), path.name.lower()), default=None)


def our_translations(folder: Path) -> List[Tuple[str, List[Path]]]:
    """(locale, files) of everything this app or GodotLocalizer added; "" where the locale is not written down.

    ``override.cfg`` is not listed: it may hold settings of the game (see ``override_without_us``).
    """
    found: List[Tuple[str, List[Path]]] = []
    patcher = OverlayPatcher(folder)
    overlay = [folder / name for name in (patcher.DEFAULT_PATCH_PCK, patcher.BOOTSTRAP_SCRIPT_NAME, patcher.SIDECAR_NAME)]
    overlay = [path for path in [*overlay, *patcher.legacy_files()] if path.is_file()]
    if overlay:
        found.append((str((read_sidecar(folder) or {}).get("locale", "")), overlay))
    if (folder / FULL_COPY).is_file():
        found.append(("", [folder / FULL_COPY]))
    for pack in sorted((folder / "external" / "mods").glob(f"{PACK_PREFIX}*")):
        if (pack / MARKER).is_file():
            found.append((pack.name[len(PACK_PREFIX):], [path for path in pack.rglob("*") if path.is_file()]))
    return found


def is_locale(locale: str, language: str) -> bool:
    return pack_code(locale) == pack_code(language)


def override_without_us(folder: Path) -> Optional[bytes]:
    """The game's ``override.cfg`` without our line; b"" when nothing else is in it, None when we are not in it."""
    try:
        content = (folder / OverlayPatcher.OVERRIDE_CFG_NAME).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None
    if AUTOLOAD_KEY not in content:
        return None
    cleaned = remove_autoload(content)
    return cleaned.encode("utf-8") if cleaned.strip() else b""


def pack_size(path: Path) -> Dict[str, str]:
    size = path.stat().st_size / (1024 * 1024)
    return {"name": path.suffix.lower() or path.name, "size": f"{size:.0f} MB" if size >= 1 else f"{path.stat().st_size // 1024} KB"}
