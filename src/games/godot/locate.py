# -*- coding: utf-8 -*-
"""Where a Godot package starts: its own .pck, or inside an executable.

Reads headers only, never the whole file.
"""
from __future__ import annotations

import os
import struct
from typing import BinaryIO, Iterator, NamedTuple

PCK_MAGIC = b"GDPC"
_TRAILER = 12  # <pack size: 8><signature: 4> at the very end of an executable


class PackStart(NamedTuple):
    offset: int
    signature: bytes            # GDPC, or something else in a custom build
    embedded: bool


def find_pack(stream: BinaryIO) -> PackStart | None:
    """The package in *stream*; a foreign signature counts when the header around it fits."""
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    fallback = None
    for offset, embedded in _candidates(stream, size):
        stream.seek(offset)
        head = stream.read(20)
        if len(head) < 20:
            continue
        # Godot scans a few bytes into a section for the magic.
        shift = head.find(PCK_MAGIC, 0, 12) if embedded else (0 if head.startswith(PCK_MAGIC) else -1)
        if shift >= 0:
            return PackStart(offset + shift, PCK_MAGIC, embedded)
        pack_format, major = struct.unpack_from("<II", head, 4)
        if fallback is None and head[:4].isascii() and head[:4].isalnum() and 1 <= pack_format <= 4 and 2 <= major <= 5:
            fallback = PackStart(offset, head[:4], embedded)
    return fallback


def _candidates(stream: BinaryIO, size: int) -> Iterator[tuple[int, bool]]:
    stream.seek(0)
    start = stream.read(4)
    executable = start[:2] == b"MZ" or start == b"\x7fELF"
    if not executable:
        yield 0, False
        return
    # Godot 4.3+ "Embed PCK": a section named "pck".
    section = _pe_section(stream) if start[:2] == b"MZ" else _elf_section(stream)
    if section is not None:
        yield section, True
    if size > _TRAILER:
        stream.seek(size - _TRAILER)
        pack_size, = struct.unpack("<Q", stream.read(8))
        if 0 < pack_size <= size - _TRAILER:
            yield size - _TRAILER - pack_size, True


def _pe_section(stream: BinaryIO) -> int | None:
    stream.seek(0)
    dos = stream.read(64)
    if len(dos) < 64:
        return None
    pe_offset, = struct.unpack_from("<I", dos, 0x3C)
    stream.seek(pe_offset)
    coff = stream.read(24)
    if len(coff) < 24 or coff[:4] != b"PE\0\0":
        return None
    count, = struct.unpack_from("<H", coff, 6)
    optional, = struct.unpack_from("<H", coff, 20)
    stream.seek(pe_offset + 24 + optional)
    for _ in range(min(count, 96)):
        header = stream.read(40)
        if len(header) < 40:
            return None
        if header[:8].rstrip(b"\0") == b"pck":
            return struct.unpack_from("<I", header, 20)[0]
    return None


def _elf_section(stream: BinaryIO) -> int | None:
    stream.seek(0)
    head = stream.read(64)
    if len(head) < 64 or head[4] not in (1, 2) or head[5] not in (1, 2):
        return None
    order = "<" if head[5] == 1 else ">"
    wide = head[4] == 2
    table, = struct.unpack_from(order + ("Q" if wide else "I"), head, 40 if wide else 32)
    entry_size, count, names_index = struct.unpack_from(order + "HHH", head, 58 if wide else 46)
    field, field_at = (order + "QQ", 24) if wide else (order + "II", 16)
    if not table or not count or names_index >= count or entry_size < field_at + struct.calcsize(field):
        return None

    def section(index: int) -> tuple[int, int, int] | None:
        stream.seek(table + index * entry_size)
        raw = stream.read(entry_size)
        if len(raw) < entry_size:
            return None
        return struct.unpack_from(order + "I", raw)[0], *struct.unpack_from(field, raw, field_at)

    names_section = section(names_index)
    if names_section is None:
        return None
    stream.seek(names_section[1])
    names = stream.read(min(names_section[2], 1 << 16))
    for index in range(min(count, 256)):
        found = section(index)
        if found and names[found[0]:names.find(b"\0", found[0])] in (b"pck", b".pck"):
            return found[1]
    return None
