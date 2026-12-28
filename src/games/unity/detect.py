# -*- coding: utf-8 -*-
"""Is this a Unity game?"""
from __future__ import annotations

import re
from pathlib import Path

from src.games.detection import Detection, entries, read_start

# Any of these inside <Game>_Data identifies a Unity player's data.
_DATA_FILES = ("globalgamemanagers", "data.unity3d", "maindata", "resources.assets", "level0")
_RUNTIME = ("unityplayer.dll", "gameassembly.dll", "unityplayer.so", "gameassembly.so")
_VERSION_RE = re.compile(rb"((?:20\d{2}|[56]\d{3}|5)\.\d+\.\d+[abfp]\d+)")


def detect(folder: Path) -> Detection | None:
    names = entries(folder)
    runtime = next((name for name in _RUNTIME if name in names), "")
    for name, path in names.items():
        if not (name.endswith("_data") or (name == "data" and runtime)) or not path.is_dir():
            continue
        data = entries(path)
        marker = next((file for file in _DATA_FILES if file in data), "")
        if not marker:
            continue
        version = ""
        for source in ("globalgamemanagers", "data.unity3d", "maindata"):
            match = _VERSION_RE.search(read_start(data[source], 256)) if source in data else None
            if match:
                version = match.group(1).decode("ascii")
                break
        evidence = (f"{path.name}/{data[marker].name}",) + ((names[runtime].name,) if runtime else ())
        return Detection("unity", "Unity", folder, version, evidence=evidence)
    return None
