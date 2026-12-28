"""Tiny folders that look like games of each engine."""

import struct
from pathlib import Path


def touch(root: Path, *names: str, data: bytes = b"x") -> Path:
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return root


def pck(major=4, minor=3, fmt=2, flags=0, magic=b"GDPC") -> bytes:
    return magic + struct.pack("<IIII", fmt, major, minor, 1) + struct.pack("<IQ", flags, 0) + bytes(80)


def exe(sections=()) -> bytes:
    """A PE file with the given (name, content) sections."""
    head = bytearray(b"MZ" + bytes(62))
    struct.pack_into("<I", head, 0x3C, 64)
    coff = b"PE\0\0" + struct.pack("<HHIIIHH", 0x8664, len(sections), 0, 0, 0, 0, 0)
    offset = 64 + len(coff) + 40 * len(sections)
    table, body = b"", b""
    for name, content in sections:
        table += name.ljust(8, b"\0") + struct.pack("<IIII", 0, 0, len(content), offset + len(body)) + bytes(16)
        body += content
    return bytes(head) + coff + table + body


def appended(pack: bytes) -> bytes:
    """An executable with the package after it and Godot's 12-byte trailer."""
    return exe() + pack + struct.pack("<Q", len(pack)) + b"GDPC"


def renpy(root):
    return touch(root, "Game.exe", "renpy/__init__.py", "game/script.rpyc")


def renpy_archives_only(root):
    return touch(root, "game/archive.rpa")


def unity(root):
    touch(root, "Game.exe", "UnityPlayer.dll", "Game_Data/app.info")
    return touch(root, "Game_Data/globalgamemanagers", data=bytes(20) + b"2022.3.10f1\0")


def unity_bundle(root):
    touch(root, "Game.exe")
    return touch(root, "Game_Data/data.unity3d", data=b"UnityFS\0\0\0\0\x085.x.x\x002021.3.5f1\0")


def godot(root):
    touch(root, "Game.exe", data=exe())
    return touch(root, "Game.pck", data=pck())


def godot_embedded(root):
    return touch(root, "Game.exe", data=exe([(b".text", b"code"), (b"pck", pck(3, 6, 1))]))


def godot_appended(root):
    return touch(root, "Game.exe", data=appended(pck(4, 5, 3)))


def godot_encrypted(root):
    return touch(root, "Game.pck", data=pck(flags=1))


def godot_custom(root):
    return touch(root, "Game.pck", data=pck(magic=b"MINE"))


def mv(root):
    return touch(root, "Game.exe", "www/index.html", "www/js/rpg_core.js", "www/data/System.json")


def mz(root):
    return touch(root, "Game.exe", "index.html", "js/rmmz_core.js", "data/System.json")


def xp(root):
    return touch(root, "Game.exe", "Data/System.rxdata")


def vx(root):
    return touch(root, "Game.exe", "Data/System.rvdata")


def ace(root):
    return touch(root, "Game.exe", "Data/System.rvdata2")


def ace_archive(root):
    return touch(root, "Game.exe", "Game.rgss3a")


def wolf(root):
    return touch(root, "Game.exe", "Data/BasicData/Game.dat", "Data/MapData/a.mps")


def wolf_archive(root):
    return touch(root, "Game.exe", "Data.wolf")


# builder, game type, label, version, problem
SAMPLES = [
    (renpy, "renpy", "Ren'Py", "", ""),
    (renpy_archives_only, "renpy", "Ren'Py", "", ""),
    (unity, "unity", "Unity", "2022.3.10f1", ""),
    (unity_bundle, "unity", "Unity", "2021.3.5f1", ""),
    (godot, "godot", "Godot", "4.3.1", ""),
    (godot_embedded, "godot", "Godot", "3.6.1", ""),
    (godot_appended, "godot", "Godot", "4.5.1", ""),
    (godot_encrypted, "godot", "Godot", "4.3.1", "game_problem_godot_key"),
    (godot_custom, "godot", "Godot", "4.3.1", "game_problem_godot_custom"),
    (mv, "rpgmaker", "RPG Maker MV", "", ""),
    (mz, "rpgmaker", "RPG Maker MZ", "", ""),
    (xp, "rpgmaker", "RPG Maker XP", "", ""),
    (vx, "rpgmaker", "RPG Maker VX", "", ""),
    (ace, "rpgmaker", "RPG Maker VX Ace", "", ""),
    (ace_archive, "rpgmaker", "RPG Maker VX Ace", "", "game_problem_rgss_archive"),
    (wolf, "rpgmaker", "WOLF RPG Editor", "", ""),
    (wolf_archive, "rpgmaker", "WOLF RPG Editor", "", "game_problem_wolf_archive"),
]
