# -*- coding: utf-8 -*-
"""Installing, updating and removing the runtime hook never costs the game or another loader a file."""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

import pytest

from src.games.unity.hook_layout import AUTOTRANSLATOR_CONFIG, own_proxy_files, runtime_hook_ready
from src.games.unity.hook_manager import installer as installer_module
from src.games.unity.hook_manager import runtime_version
from src.games.unity.hook_manager.font_bootstrap import FontBootstrap
from src.games.unity.hook_manager.font_names import font_family
from src.games.unity.hook_manager.installer import HookInstaller, RuntimeSetupError
from src.games.unity.hook_manager.runtime_state import read_runtime_marker
from src.games.unity.hook_manager.runtime_version import package_version

DOORSTOP = b"MZ doorstop_config.ini"
MELON = b"MZ MelonLoader.Bootstrap"


def _package(path: Path, files: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        for name, content in files.items():
            zf.writestr(name, content)
    return path


@pytest.fixture
def packages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Fake downloads; returns an empty game folder."""
    store = tmp_path / "store"
    store.mkdir()
    bepinex = _package(store / "b.zip", {
        "winhttp.dll": DOORSTOP, "doorstop_config.ini": b"[ours]", ".doorstop_version": b"4",
        "dotnet/libcoreclr.dll": b"x", "BepInEx/core/BepInEx.dll": b"new",
    })
    xunity = _package(store / "x.zip", {"BepInEx/plugins/XUnity.AutoTranslator/a.dll": b"x"})
    monkeypatch.setattr(
        installer_module, "download_cached", lambda package, **_k: xunity if "XUnity" in package.filename else bepinex
    )
    game = tmp_path / "Game"
    game.mkdir()
    return game


def _files(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_a_failed_install_leaves_the_game_as_it_was(packages: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (packages / "winhttp.dll").write_bytes(b"MZ original")
    (packages / "game.exe").write_bytes(b"x")
    before = _files(packages)

    def fail(*_a: Any, **_k: Any) -> bool:
        raise PermissionError("in use")

    monkeypatch.setattr(installer_module.FontBootstrap, "inject_font", fail)
    with pytest.raises(RuntimeSetupError):
        HookInstaller.ensure_runtime(packages)
    assert _files(packages) == before
    assert not (packages / "dotnet").exists()


def test_reinstall_still_knows_what_to_remove(packages: Path) -> None:
    for _ in range(2):
        assert HookInstaller.install(packages)
    assert "dotnet" in read_runtime_marker(packages)["owned"]
    assert HookInstaller.uninstall(packages)
    assert [p.name for p in packages.iterdir()] == ["BepInEx"]


def test_another_tools_doorstop_comes_back_on_uninstall(packages: Path) -> None:
    (packages / "winhttp.dll").write_bytes(b"MZ other tool")
    (packages / "doorstop_config.ini").write_bytes(b"[other]")
    assert HookInstaller.install(packages)
    assert (packages / "doorstop_config.ini").read_bytes() == b"[ours]"
    assert HookInstaller.uninstall(packages)
    assert (packages / "winhttp.dll").read_bytes() == b"MZ other tool"
    assert (packages / "doorstop_config.ini").read_bytes() == b"[other]"


def test_melonloader_is_reported_and_left_alone(packages: Path) -> None:
    (packages / "MelonLoader").mkdir()
    (packages / "version.dll").write_bytes(MELON)
    events: list[str] = []
    assert HookInstaller.ensure_runtime(packages, progress_callback=lambda e: events.append(e.key))
    assert "installer.foreign_loader" in events
    assert [p.name for p in own_proxy_files(packages)] == ["winhttp.dll", "doorstop_config.ini"]
    assert HookInstaller.uninstall(packages)
    assert (packages / "version.dll").read_bytes() == MELON


def test_melonloaders_proxy_does_not_count_as_our_hook(tmp_path: Path) -> None:
    (tmp_path / "version.dll").write_bytes(MELON)
    (tmp_path / "BepInEx" / "core").mkdir(parents=True)
    (tmp_path / "BepInEx" / "plugins" / "XUnity.AutoTranslator").mkdir(parents=True)
    assert not runtime_hook_ready(tmp_path) and not HookInstaller.is_installed(tmp_path)
    (tmp_path / "version.dll").write_bytes(DOORSTOP)  # BepInEx started through a renamed proxy
    assert runtime_hook_ready(tmp_path)


def test_only_older_versions_we_installed_are_updated(packages: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert HookInstaller.install(packages)
    monkeypatch.setattr(runtime_version, "dll_version", lambda _p: (5, 4, 23, 2))
    assert HookInstaller.needs_install(packages, True, False)
    monkeypatch.setattr(runtime_version, "dll_version", lambda _p: (9, 0, 0, 0))
    assert not HookInstaller.needs_install(packages, True, False)
    (packages / "BepInEx" / "UnityLocalizer.runtime.json").unlink()
    monkeypatch.setattr(runtime_version, "dll_version", lambda _p: (5, 0, 0, 0))
    assert not HookInstaller.needs_install(packages, True, False)


def test_a_failed_update_keeps_the_working_version(packages: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert HookInstaller.install(packages)
    monkeypatch.setattr(runtime_version, "dll_version", lambda _p: (5, 4, 23, 2))

    def offline(*_a: Any, **_k: Any) -> Path:
        raise ConnectionError("offline")

    monkeypatch.setattr(installer_module, "download_cached", offline)
    events: list[str] = []
    assert not HookInstaller.ensure_runtime(packages, progress_callback=lambda e: events.append(e.key))
    assert "installer.upgrade_failed" in events and runtime_hook_ready(packages)


def test_pinned_package_names_carry_their_version() -> None:
    assert package_version("BepInEx_win_x64_5.4.23.5.zip") == (5, 4, 23, 5)
    assert package_version("XUnity.AutoTranslator-BepInEx-5.6.2.zip") == (5, 6, 2, 0)
    assert package_version("BepInEx-Unity.IL2CPP-win-x64-6.0.0-pre.2.zip") is None


def test_a_game_name_cannot_break_the_linux_launcher(tmp_path: Path) -> None:
    (tmp_path / "run_bepinex.sh").write_text('#!/bin/sh\nexecutable_name=""\n', encoding="utf-8")
    HookInstaller._prepare_linux_launcher(tmp_path, 'A "b" $(c) `d`.x86_64')
    text = (tmp_path / "run_bepinex.sh").read_text(encoding="utf-8")
    assert r'executable_name="A \"b\" \$(c) \`d\`.x86_64"' in text


# --- Fonts ---


def _override(game: Path) -> str:
    text = (game / AUTOTRANSLATOR_CONFIG).read_text(encoding="utf-8-sig")
    return next(line.split("=", 1)[1] for line in text.splitlines() if line.startswith("OverrideFontTextMeshPro="))


def test_an_automatic_font_override_is_removed_again_but_not_the_users(tmp_path: Path) -> None:
    FontBootstrap.inject_font(tmp_path, tmp_override_font="Arial")
    FontBootstrap.inject_font(tmp_path)
    assert _override(tmp_path) == ""
    FontBootstrap.inject_font(tmp_path, tmp_override_font="My Pixel Font")
    FontBootstrap.inject_font(tmp_path)
    assert _override(tmp_path) == "My Pixel Font"


def test_font_family_comes_from_the_file(tmp_path: Path) -> None:
    arial = Path("C:/Windows/Fonts/arial.ttf")
    if not arial.is_file():
        pytest.skip("needs a Windows font")
    copy = tmp_path / "renamed.ttf"
    copy.write_bytes(arial.read_bytes())
    assert font_family(copy) == "Arial"


def test_a_file_that_is_no_font_is_refused(tmp_path: Path) -> None:
    fake = tmp_path / "x.ttf"
    fake.write_bytes(b"not a font at all")
    with pytest.raises(ValueError):
        font_family(fake)
    with pytest.raises(ValueError):
        font_family(__file__)
