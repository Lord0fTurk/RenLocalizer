# -*- coding: utf-8 -*-
"""The exported patch scripts are really run, in folders with awkward names."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from src.games.unity.patching.patch_scripts import write_scripts

SH = shutil.which("sh")
AWKWARD_NAMES = ["Plain", "[Ren] Oyun (v1)", "100% Fun! a=b ^ & 'x'", "Şık Çığ Öyküsü ğüı"]

shells = pytest.mark.parametrize("shell", [
    pytest.param("bat", marks=pytest.mark.skipif(sys.platform != "win32", reason="batch files need Windows")),
    pytest.param("sh", marks=pytest.mark.skipif(SH is None, reason="no POSIX shell available")),
])


def _setup(tmp_path: Path, name: str) -> tuple[Path, Path]:
    game = tmp_path / name
    (game / "Game_Data").mkdir(parents=True)
    (game / "winhttp.dll").write_bytes(b"original")
    patch = game / f"{name}_tr_Patch"
    core = patch / "BepInEx" / "core"
    core.mkdir(parents=True)
    (core / "BepInEx [1].dll").write_bytes(b"core")
    (core / "README.txt").write_bytes(b"part of the payload")
    (patch / "winhttp.dll").write_bytes(b"proxy")
    write_scripts(patch, "tr")
    return game, patch


def _run(patch: Path, action: str, shell: str) -> subprocess.CompletedProcess[bytes]:
    script = f"{action}_Patch.{shell}"
    # Started like a double click: the script is found by its full path, from another folder.
    if shell == "sh":
        return subprocess.run([str(SH), script], cwd=patch, capture_output=True, timeout=60, check=False)
    env = {**os.environ, "RENLOCALIZER_NO_PAUSE": "1"}
    return subprocess.run([str(patch / script)], cwd=patch.parent.parent, capture_output=True, timeout=60, env=env,
                          check=False)


@shells
@pytest.mark.parametrize("name", AWKWARD_NAMES)
def test_install_twice_then_uninstall(tmp_path: Path, name: str, shell: str) -> None:
    game, patch = _setup(tmp_path, name)
    before = sorted(p.relative_to(game) for p in game.rglob("*"))
    for _ in range(2):
        done = _run(patch, "Install", shell)
        assert done.returncode == 0 and b"[SUCCESS]" in done.stdout, done.stdout + done.stderr
    assert (game / "BepInEx" / "core" / "BepInEx [1].dll").read_bytes() == b"core"
    assert (game / "BepInEx" / "core" / "README.txt").is_file() and not (game / "Install_Patch.bat").exists()
    assert (game / "winhttp.dll").read_bytes() == b"proxy"
    done = _run(patch, "Uninstall", shell)
    assert done.returncode == 0 and b"[SUCCESS]" in done.stdout, done.stdout + done.stderr
    assert (game / "winhttp.dll").read_bytes() == b"original"
    assert sorted(p.relative_to(game) for p in game.rglob("*")) == before


@shells
def test_a_failed_copy_is_reported(tmp_path: Path, shell: str) -> None:
    game, patch = _setup(tmp_path, "Game")
    (game / "BepInEx").write_text("a file where the folder should be", encoding="utf-8")
    done = _run(patch, "Install", shell)
    assert done.returncode == 1 and b"[ERROR]" in done.stdout and b"[SUCCESS]" not in done.stdout


@pytest.mark.skipif(sys.platform != "win32", reason="Windows locks open files")
def test_a_file_the_running_game_holds_open_is_reported(tmp_path: Path) -> None:
    import msvcrt

    game, patch = _setup(tmp_path, "Game")
    with open(game / "winhttp.dll", "r+b") as handle:
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 8)
        done = _run(patch, "Install", "bat")
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 8)
    assert done.returncode == 1 and b"winhttp.dll" in done.stdout and b"[SUCCESS]" not in done.stdout
    assert (game / "winhttp.dll").read_bytes() == b"original"


@shells
def test_a_folder_that_is_not_in_a_game_is_refused(tmp_path: Path, shell: str) -> None:
    game, patch = _setup(tmp_path, "Game")
    (game / "Game_Data").rmdir()
    done = _run(patch, "Install", shell)
    assert done.returncode == 1 and b"No Unity game" in done.stdout and not (game / "BepInEx").exists()
