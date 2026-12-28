# -*- coding: utf-8 -*-
"""Family name of a font file.

XUnity's ``OverrideFont`` is a *system font name* (``Font.CreateDynamicFontFromOSFont``), never a file:
a chosen .ttf/.otf only works by its family name and once the font is installed in the system.
"""

from __future__ import annotations

import struct
from pathlib import Path

FONT_SUFFIXES = frozenset({".ttf", ".otf"})
_FAMILY = 1
_WINDOWS, _ENGLISH_US = 3, 0x409


def font_family(font_path: Path | str) -> str:
    """Family name in a .ttf/.otf file. Raises FileNotFoundError or ValueError when it is not a font."""
    path = Path(font_path)
    if not path.is_file():
        raise FileNotFoundError(f"Font file not found: {path}")
    if path.suffix.lower() not in FONT_SUFFIXES:
        raise ValueError(f"Unsupported font format {path.suffix}; expected .ttf or .otf")
    try:
        name = _read_family(path.read_bytes())
    except (struct.error, UnicodeDecodeError) as exc:
        raise ValueError(f"{path.name} is damaged: {exc}") from exc
    if not name:
        raise ValueError(f"{path.name} has no family name")
    return name


def _read_family(data: bytes) -> str:
    """Search the OpenType 'name' table for the family, the English Windows entry first."""
    count = struct.unpack_from(">H", data, 4)[0]
    for index in range(count):
        tag, _, start, _ = struct.unpack_from(">4sLLL", data, 12 + 16 * index)
        if tag == b"name":
            break
    else:
        return ""
    _, records, strings = struct.unpack_from(">HHH", data, start)
    found: list[tuple[int, str]] = []
    for index in range(records):
        platform, _, language, name_id, length, offset = struct.unpack_from(">HHHHHH", data, start + 6 + 12 * index)
        if name_id != _FAMILY:
            continue
        begin = start + strings + offset
        text = data[begin:begin + length].decode("latin-1" if platform == 1 else "utf-16-be").strip("\0 ")
        rank = 0 if (platform, language) == (_WINDOWS, _ENGLISH_US) else 1 if platform == _WINDOWS else 2
        found.append((rank, text))
    return min(found, default=(0, ""), key=lambda item: item[0])[1]
