"""Tests for the shared downloader, update checker, target resolution, state, and apply logic."""
from __future__ import annotations

import hashlib
import io
import sys
import threading
from unittest.mock import MagicMock, patch
import zipfile

import pytest

from src.utils.downloader import (
    DownloadCancelled,
    DownloadError,
    download_verified,
    parse_sha256_sums,
    safe_extract,
)
from src.utils.update_checker import check_for_updates
from src.utils.updater.apply import apply_staged_update
from src.utils.updater.state import (
    acquire_update_lock,
    release_update_lock,
)
from src.utils.updater.target import (
    ASSET_LINUX_APPIMAGE,
    ASSET_LINUX_TARGZ,
    ASSET_MACOS_DMG,
    ASSET_WINDOWS_ZIP,
    resolve_update_target,
)


def _make_zip(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return buf.getvalue()


class _FakeUrlopenResponse:
    def __init__(self, payload: bytes):
        self._stream = io.BytesIO(payload)
        self.headers = {"Content-Length": str(len(payload))}

    def read(self, n: int = -1) -> bytes:
        return self._stream.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_parse_sha256_sums():
    h1 = "a" * 64
    h2 = "b" * 64
    raw = f"# comment\n{h1}  RenLocalizer-Windows-x64.zip\n{h2} *RenLocalizer-Linux-x64.AppImage\nbadline\n"
    parsed = parse_sha256_sums(raw)
    assert parsed["RenLocalizer-Windows-x64.zip"] == h1
    assert parsed["RenLocalizer-Linux-x64.AppImage"] == h2
    assert len(parsed) == 2


def test_download_verified_success_and_mismatch(tmp_path, monkeypatch):
    payload = b"hello renlocalizer update"
    expected = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(
        "src.utils.downloader.urllib.request.urlopen",
        lambda *a, **k: _FakeUrlopenResponse(payload),
    )

    dest = tmp_path / "pkg.zip"
    actual = download_verified("https://example.invalid/pkg.zip", dest, expected_sha256=expected)
    assert actual == expected
    assert dest.read_bytes() == payload

    bad_dest = tmp_path / "bad.zip"
    with pytest.raises(DownloadError, match="Checksum mismatch"):
        download_verified("https://example.invalid/pkg.zip", bad_dest, expected_sha256="0" * 64)
    assert not bad_dest.exists()


def test_download_verified_cancel(tmp_path, monkeypatch):
    payload = b"x" * 1024
    monkeypatch.setattr(
        "src.utils.downloader.urllib.request.urlopen",
        lambda *a, **k: _FakeUrlopenResponse(payload),
    )
    cancel = threading.Event()
    cancel.set()
    dest = tmp_path / "cancel.zip"
    with pytest.raises(DownloadCancelled):
        download_verified("https://example.invalid/pkg.zip", dest, cancel_event=cancel)
    assert not dest.exists()


def test_safe_extract_strips_top_dir_and_blocks_traversal(tmp_path):
    raw_zip = _make_zip(
        {
            "RenLocalizer/RenLocalizer.exe": b"exe-bytes",
            "RenLocalizer/_internal/app.dll": b"dll-bytes",
            "../outside.txt": b"evil",
        }
    )
    archive = tmp_path / "win.zip"
    archive.write_bytes(raw_zip)
    target = tmp_path / "out"
    skipped = safe_extract(archive, target, strip_top_dir=True)
    assert skipped == 1
    assert (target / "RenLocalizer.exe").read_bytes() == b"exe-bytes"
    assert (target / "_internal" / "app.dll").read_bytes() == b"dll-bytes"
    assert not (tmp_path / "outside.txt").exists()


def test_target_resolution_not_frozen(monkeypatch):
    monkeypatch.setattr("src.utils.updater.target.sys.frozen", False, raising=False)
    target = resolve_update_target()
    assert not target.can_auto_update
    assert target.reason == "not_frozen"


def test_target_resolution_windows_and_linux_and_macos(tmp_path, monkeypatch):
    monkeypatch.setattr("src.utils.updater.target.sys.frozen", True, raising=False)

    # Windows
    win_exe = tmp_path / "win" / "RenLocalizer.exe"
    win_exe.parent.mkdir()
    win_exe.write_bytes(b"old")
    monkeypatch.setattr("src.utils.updater.target.sys.executable", str(win_exe))
    monkeypatch.setattr("src.utils.updater.target.platform.system", lambda: "Windows")
    t_win = resolve_update_target()
    assert t_win.kind == "windows_zip"
    assert t_win.asset_name == ASSET_WINDOWS_ZIP
    assert t_win.can_auto_update

    # Linux AppImage
    appimg = tmp_path / "RenLocalizer.AppImage"
    appimg.write_bytes(b"img")
    monkeypatch.setattr("src.utils.updater.target.platform.system", lambda: "Linux")
    monkeypatch.setattr("src.utils.updater.target.platform.machine", lambda: "x86_64")
    monkeypatch.setenv("APPIMAGE", str(appimg))
    t_appimg = resolve_update_target()
    assert t_appimg.kind == "linux_appimage"
    assert t_appimg.asset_name == ASSET_LINUX_APPIMAGE
    assert not t_appimg.can_auto_update
    assert t_appimg.reason == "manual_install"

    # Linux tar.gz
    monkeypatch.delenv("APPIMAGE", raising=False)
    t_tgz = resolve_update_target()
    assert t_tgz.kind == "linux_targz"
    assert t_tgz.asset_name == ASSET_LINUX_TARGZ
    assert not t_tgz.can_auto_update

    linux_exe = tmp_path / "linux" / "RenLocalizer"
    linux_exe.parent.mkdir()
    linux_exe.touch(mode=0o755)
    (linux_exe.parent / "_internal").mkdir()
    (linux_exe.parent / "RenLocalizer.sh").touch(mode=0o755)
    monkeypatch.setattr("src.utils.updater.target.sys.executable", str(linux_exe))
    assert resolve_update_target().can_auto_update

    # macOS AppTranslocation
    monkeypatch.setattr("src.utils.updater.target.platform.system", lambda: "Darwin")
    monkeypatch.setattr("src.utils.updater.target.platform.machine", lambda: "arm64")
    monkeypatch.setattr(
        "src.utils.updater.target.sys.executable",
        "/private/var/folders/xx/AppTranslocation/123/d/RenLocalizer.app/Contents/MacOS/RenLocalizer",
    )
    t_mac = resolve_update_target()
    assert t_mac.kind == "macos_dmg"
    assert t_mac.asset_name == ASSET_MACOS_DMG
    assert not t_mac.can_auto_update
    assert t_mac.reason == "translocated"


@patch("requests.get")
def test_check_for_updates_parses_asset_digest(mock_get, tmp_path, monkeypatch):
    exe = tmp_path / "RenLocalizer.exe"
    exe.write_bytes(b"exe")
    monkeypatch.setattr("src.utils.updater.target.sys.frozen", True, raising=False)
    monkeypatch.setattr("src.utils.updater.target.sys.executable", str(exe))
    monkeypatch.setattr("src.utils.updater.target.platform.system", lambda: "Windows")

    digest = "c" * 64
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "tag_name": "v2.9.2",
        "html_url": "https://github.com/Lord0fTurk/RenLocalizer/releases/tag/v2.9.2",
        "assets": [
            {
                "name": ASSET_WINDOWS_ZIP,
                "browser_download_url": f"https://github.com/Lord0fTurk/RenLocalizer/releases/download/v2.9.2/{ASSET_WINDOWS_ZIP}",
                "size": 12345,
                "digest": f"sha256:{digest}",
            }
        ],
    }
    mock_get.return_value = mock_resp

    res = check_for_updates("2.9.1")
    assert res.update_available
    assert res.can_auto_update
    assert res.asset_name == ASSET_WINDOWS_ZIP
    assert res.sha256 == digest


def test_apply_preserves_portable_user_data_and_rolls_back(tmp_path, monkeypatch):
    install_dir = tmp_path / "app"
    install_dir.mkdir()
    (install_dir / "RenLocalizer.exe").write_bytes(b"old-exe")
    (install_dir / "_internal").mkdir()
    (install_dir / "_internal" / "core.py").write_bytes(b"old-core")
    # Portable user files that MUST NOT be touched
    (install_dir / ".portable").write_text("", encoding="utf-8")
    (install_dir / "config.json").write_text('{"lang": "tr"}', encoding="utf-8")
    (install_dir / "glossary.json").write_text('{"Hero": "Kahraman"}', encoding="utf-8")

    payload_dir = install_dir / "_update_staging" / "payload"
    (payload_dir / "_internal").mkdir(parents=True)
    (payload_dir / "RenLocalizer.exe").write_bytes(b"new-exe")
    (payload_dir / "_internal" / "core.py").write_bytes(b"new-core")

    backup_dir = install_dir / "_update_backup"
    data_dir = tmp_path / "data"
    monkeypatch.setattr("src.utils.updater.state.get_data_path", lambda: data_dir)
    monkeypatch.setattr("src.utils.updater.apply._relaunch_app", lambda *a, **k: MagicMock())
    monkeypatch.setattr("src.utils.updater.apply._wait_for_health", lambda *a, **k: None)

    ok = apply_staged_update(
        payload_dir=payload_dir,
        install_path=install_dir,
        executable_path=install_dir / "RenLocalizer.exe",
        backup_dir=backup_dir,
        kind="windows_zip",
        target_version="v2.9.2",
        relaunch_args=[],
    )
    assert ok
    assert (install_dir / "RenLocalizer.exe").read_bytes() == b"new-exe"
    assert (install_dir / "_internal" / "core.py").read_bytes() == b"new-core"
    assert (install_dir / "config.json").read_text(encoding="utf-8") == '{"lang": "tr"}'
    assert (install_dir / "glossary.json").read_text(encoding="utf-8") == '{"Hero": "Kahraman"}'
    assert (install_dir / ".portable").exists()

    assert not backup_dir.exists()


def test_update_lock_acquire_and_release(tmp_path):
    data_dir = tmp_path / "data"
    assert acquire_update_lock(data_dir)
    release_update_lock(data_dir)


def test_cli_check_update(monkeypatch):
    from src import cli_main

    monkeypatch.setattr("sys.argv", ["RenLocalizerCLI", "--check-update"])
    with patch("src.utils.update_checker.check_for_updates") as mock_chk:
        mock_chk.return_value = MagicMock(
            error=None,
            update_available=False,
            latest_version="v2.9.1",
            release_url="https://example.invalid",
            asset_name="",
            asset_url="",
            asset_size=0,
        )
        assert cli_main.main() == 0


@pytest.mark.skipif(sys.platform != "win32", reason="Windows refuses to rename a directory with open files")
def test_lock_wait_notices_open_files_inside_the_package(tmp_path, monkeypatch):
    from src.utils.updater import apply as apply_mod

    install = tmp_path / "app"
    (install / "_internal").mkdir(parents=True)
    exe = install / "RenLocalizer.exe"
    exe.write_bytes(b"x")
    core = install / "_internal" / "core.py"
    core.write_text("x")
    monkeypatch.setattr(apply_mod, "_LOCK_WAIT_TIMEOUT_S", 1.0)
    monkeypatch.setattr(apply_mod, "_LOCK_RETRY_INTERVAL_S", 0.1)
    backup = tmp_path / "backup"

    import logging
    log = logging.getLogger("test")
    with open(core, "r"):
        with pytest.raises(TimeoutError):
            apply_mod._wait_until_unlocked(exe, backup, log, [install / "_internal"])
    apply_mod._wait_until_unlocked(exe, backup, log, [install / "_internal"])
    assert core.read_text() == "x" and exe.exists()


def test_install_falls_back_to_copy_when_rename_is_blocked(tmp_path, monkeypatch):
    import logging
    from src.utils.updater import apply as apply_mod

    staged = tmp_path / "payload" / "_internal"
    staged.mkdir(parents=True)
    (staged / "core.py").write_text("new")
    dest = tmp_path / "install" / "_internal"
    dest.parent.mkdir()

    def blocked(*_a, **_k):
        raise PermissionError("in use")

    monkeypatch.setattr(apply_mod.os, "replace", blocked)
    apply_mod._install_item(staged, dest, logging.getLogger("test"))
    assert (dest / "core.py").read_text() == "new"
    assert (staged / "core.py").exists()  # source stays; the new app removes staging


def test_helper_uses_the_data_dir_it_is_given(tmp_path):
    from src.utils.updater import state as state_mod

    try:
        state_mod.set_data_dir_override(tmp_path / "data")
        assert state_mod.state_file_path().parent == tmp_path / "data"
    finally:
        state_mod.set_data_dir_override(None)
