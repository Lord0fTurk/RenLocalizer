"""Small Godot packages for the tests."""

import struct
from pathlib import Path

from src.games.godot.pck.writer import PCKWriter


def build_pck(path: Path) -> bytes:
    writer = PCKWriter(path, engine_version=(4, 3, 0))
    writer.add_bytes("res://a.txt", b"data")
    writer.build()
    return path.read_bytes()


def build_elf(pck: bytes, bits: int = 64, order: str = "<") -> bytes:
    """A minimal ELF with a 'pck' section holding the pack, as Godot 4.3+ writes for Linux exports."""
    ehsize = 64 if bits == 64 else 52
    names = b"\x00pck\x00.shstrtab\x00"
    names_at = ehsize
    pck_at = (names_at + len(names) + 15) // 16 * 16
    shoff = (pck_at + len(pck) + 15) // 16 * 16
    word = "Q" if bits == 64 else "I"
    shentsize = 64 if bits == 64 else 40

    def header(name: int, offset: int, size: int) -> bytes:
        raw = bytearray(shentsize)
        struct.pack_into(order + "I", raw, 0, name)
        at = 24 if bits == 64 else 16
        struct.pack_into(order + word + word, raw, at, offset, size)
        return bytes(raw)

    ident = b"\x7fELF" + bytes([2 if bits == 64 else 1, 1 if order == "<" else 2, 1]) + b"\x00" * 9
    if bits == 64:
        rest = bytearray(48)
        struct.pack_into(order + "Q", rest, 24, shoff)
        struct.pack_into(order + "HHH", rest, 42, shentsize, 3, 2)
    else:
        rest = bytearray(36)
        struct.pack_into(order + "I", rest, 16, shoff)
        struct.pack_into(order + "HHH", rest, 30, shentsize, 3, 2)
    blob = bytearray(ident + bytes(rest))
    blob.extend(names)
    blob.extend(b"\x00" * (pck_at - len(blob)))
    blob.extend(pck)
    blob.extend(b"\x00" * (shoff - len(blob)))
    blob.extend(header(0, 0, 0) + header(1, pck_at, len(pck)) + header(5, names_at, len(names)))
    return bytes(blob)
