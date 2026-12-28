"""A game that stops at start because a text is too long says so in its log.

This reads that log, puts the original back at exactly the places it names and
remembers them, so that nobody has to type a limit.
"""
from __future__ import annotations

import json
import os
import re
import struct
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from src.games.base import RunFailed
from src.games.godot.limits import fits
from src.games.godot.patcher.overlay_patcher import OverlayPatcher
from src.games.godot.pck.reader import PCKReader
from src.games.godot.pck.writer import PCKWriter
from src.games.godot.reading import open_package
from src.utils.encoding import read_json_safely, save_json_safely
from src.utils.path_manager import project_folder_name

# res://data/episode.json/nodes/2074/label  E004  ERROR  ... at most 60 characters
_TOO_LONG = re.compile(r"(res://[^\n]*?\.json)/(\S+)[^\n]*?at most (\d+) char")


def _settings(reader: PCKReader) -> Dict[str, str]:
    """The text settings of ``project.binary``."""
    data = reader.read_file_bytes("res://project.binary") or b""
    found: Dict[str, str] = {}
    try:
        if data[:4] != b"ECFG":
            return found
        count, at = struct.unpack_from("<I", data, 4)[0], 8
        for _ in range(count):
            size = struct.unpack_from("<I", data, at)[0]
            key = data[at + 4:at + 4 + size].decode("utf-8", "replace").rstrip("\0")
            at += 4 + size
            size = struct.unpack_from("<I", data, at)[0]
            value, at = data[at + 4:at + 4 + size], at + 4 + size
            kind = struct.unpack_from("<I", value)[0] & 0xFF
            if kind == 4:       # String
                length = struct.unpack_from("<I", value, 4)[0]
                found[key] = value[8:8 + length].decode("utf-8", "replace")
            elif kind == 1:     # bool
                found[key] = "true" if struct.unpack_from("<I", value, 4)[0] else ""
    except struct.error:
        pass
    return found


def log_file(reader: PCKReader) -> Path:
    """Where the game writes its log (Godot's ``user://`` folder)."""
    settings = _settings(reader)
    name = settings.get("application/config/name", "") or "[unnamed project]"
    name = re.sub(r'[:*?"<>|]', "-", name).strip()
    home = Path.home()
    if sys.platform == "win32":
        base, godot = Path(os.environ.get("APPDATA") or home / "AppData/Roaming"), "Godot"
    elif sys.platform == "darwin":
        base, godot = Path(os.environ.get("HOME") or home) / "Library/Application Support", "Godot"
    else:
        base, godot = Path(os.environ.get("XDG_DATA_HOME") or home / ".local/share"), "godot"
    if settings.get("application/config/use_custom_user_dir"):
        user = base / (settings.get("application/config/custom_user_dir_name") or name)
    else:
        user = base / godot / "app_userdata" / name.replace("/", "-")
    path = settings.get("debug/file_logging/log_path") or "user://logs/godot.log"
    return user / path[len("user://"):] if path.startswith("user://") else Path(path)


def _store(config: Any, folder: Path) -> Path:
    return Path(config.data_dir) / "godot" / "limits" / f"{project_folder_name(str(folder), None, 'godot')}.json"


def learned(config: Any, folder: Path) -> Dict[str, int]:
    """Entry key -> the most characters, as earlier logs of this game said."""
    path = _store(config, folder)
    try:
        data = read_json_safely(path) if path.is_file() else {}
    except (OSError, ValueError):
        return {}
    return {key: limit for key, limit in data.items() if isinstance(limit, int)}


def _slot(data: Any, path: str) -> Tuple[Any, Any]:
    """The container and key of ``nodes/2/label``."""
    *parents, last = path.split("/")
    for part in parents:
        data = data[int(part)] if isinstance(data, list) else data[part]
    last = int(last) if isinstance(data, list) else last
    data[last]      # raises when it is not there
    return data, last


def _entry_key(res: str, path: str) -> str:
    """The key the harvester gives this place: ``file::nodes[2].label``."""
    joined = "".join(f"[{part}]" if part.isdigit() else f".{part}" for part in path.split("/"))
    return f"{res}::{joined.lstrip('.')}"


def repair(folder: Path, config: Any, key: str) -> Tuple[List[str], Path, List[str]]:
    """Keys that got their original back, the log that named them, and the original texts."""
    text = config.get_ui_text
    patch = folder / OverlayPatcher.DEFAULT_PATCH_PCK
    if not patch.is_file():
        raise RunFailed(text("godot_start_nopatch"))
    game = open_package(folder, key, text)
    log = log_file(game)
    if not log.is_file():
        raise RunFailed(text("godot_start_nolog").replace("{path}", str(log)))
    errors = {(res, path): int(limit) for res, path, limit
              in _TOO_LONG.findall(log.read_text(encoding="utf-8", errors="replace"))}
    ours = PCKReader(patch)
    ours.open()
    files = {name: ours.read_file_bytes(name) for name in ours.entries}
    changed: Dict[str, Any] = {}
    fixed: List[str] = []
    originals: List[str] = []
    known = learned(config, folder)
    for (res, path), limit in errors.items():
        original = game.read_file_bytes(res)
        if res not in files or original is None:
            continue
        try:
            data = changed.get(res) or json.loads(files[res].decode("utf-8-sig"))
            container, slot = _slot(data, path)
            source, last = _slot(json.loads(original.decode("utf-8-sig")), path)
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        known[_entry_key(res, path)] = limit
        value = container[slot]
        if isinstance(value, str) and value != source[last] and not fits(value, limit):
            container[slot] = source[last]
            changed[res] = data
            fixed.append(_entry_key(res, path))
            originals.append(str(source[last]).strip())
    if known:
        _store(config, folder).parent.mkdir(parents=True, exist_ok=True)
        save_json_safely(_store(config, folder), known)
    if fixed:
        for res, data in changed.items():
            files[res] = json.dumps(data, ensure_ascii=False, indent=4).encode("utf-8")
        version = game.engine_version
        patcher = OverlayPatcher(folder, is_godot4=version[0] >= 4, engine_version=version)
        fresh = patch.with_name(patch.name + ".new")
        writer = PCKWriter(fresh, format_version=patcher._format_version(), engine_version=version)
        for name, content in files.items():
            writer.add_bytes(name, content)
        writer.build()
        os.replace(fresh, patch)
    return fixed, log, originals
