from pathlib import Path

from src.utils.updater import apply, state
from src.utils.updater.target import UpdateTarget


def test_startup_does_not_remove_staging_without_state(tmp_path, monkeypatch):
    install = tmp_path / "install"
    staging = install / state.STAGING_DIR_NAME
    staging.mkdir(parents=True)
    target = UpdateTarget("windows_zip", "", install, install / "RenLocalizer.exe", True)
    monkeypatch.setattr(state.target_module, "resolve_update_target", lambda: target)

    assert state.mark_update_healthy(install, tmp_path / "data") is None
    assert staging.is_dir()


def test_old_build_cannot_acknowledge_launch(tmp_path, monkeypatch):
    install = tmp_path / "install"
    staging = install / state.STAGING_DIR_NAME
    backup = install / state.BACKUP_DIR_NAME
    staging.mkdir(parents=True)
    backup.mkdir()
    target = UpdateTarget("windows_zip", "", install, install / "RenLocalizer.exe", True)
    monkeypatch.setattr(state.target_module, "resolve_update_target", lambda: target)
    state.save_update_state(state.UpdateState(
        status="pending", kind=target.kind, target_version="9.9.9",
        install_path=str(install), staging_dir=str(staging), backup_dir=str(backup),
    ), install)

    assert state.mark_update_healthy(install, install) is None
    assert backup.is_dir()


def test_update_relaunch_failure_restores_old_package(tmp_path, monkeypatch):
    install = tmp_path / "install"
    payload = install / state.STAGING_DIR_NAME / "payload"
    payload.mkdir(parents=True)
    exe = install / "RenLocalizer.exe"
    exe.write_bytes(b"previous")
    (payload / exe.name).write_bytes(b"next")
    (payload / "new-launcher.bat").write_bytes(b"new")
    backup = install / state.BACKUP_DIR_NAME

    calls: list[Path] = []

    def launch(kind, install_path, executable_path, args, **kwargs):
        calls.append(executable_path)
        if len(calls) == 1:
            raise OSError("could not start the new release")

    monkeypatch.setattr(apply, "_relaunch_app", launch)
    monkeypatch.setattr(state, "get_data_path", lambda: tmp_path / "data")

    assert not apply.apply_staged_update(payload_dir=payload, install_path=install, executable_path=exe,
                                        backup_dir=backup, kind="windows_zip", target_version="9.9.9",
                                        relaunch_args=[])
    assert exe.read_bytes() == b"previous"
    assert not (install / "new-launcher.bat").exists()
    assert len(calls) == 2



def test_only_matching_build_and_transaction_can_report_health(tmp_path, monkeypatch):
    install = tmp_path / "install"
    staging = install / state.STAGING_DIR_NAME
    backup = install / state.BACKUP_DIR_NAME
    staging.mkdir(parents=True)
    backup.mkdir()
    transaction_id = "1" * 32
    target = UpdateTarget("windows_zip", "", install, install / "RenLocalizer.exe", True)
    monkeypatch.setattr(state.target_module, "resolve_update_target", lambda: target)
    state.save_update_state(state.UpdateState(
        status="awaiting_health", kind=target.kind, target_version="v9.9.9",
        install_path=str(install), staging_dir=str(staging), backup_dir=str(backup),
        transaction_id=transaction_id,
    ), install)

    assert state.mark_update_healthy(install, install, running_version="2.9.2", transaction_id=transaction_id) is None
    assert state.mark_update_healthy(install, install, running_version="9.9.9", transaction_id="0" * 32) is None
    assert not state.health_marker(staging, transaction_id).exists()
    result = state.mark_update_healthy(install, install, running_version="9.9.9", transaction_id=transaction_id)
    assert result == {"event": "updated", "version": "v9.9.9", "error": ""}
    assert state.health_marker(staging, transaction_id).is_file()
    assert backup.is_dir()


def test_lock_excludes_a_second_process_until_release(tmp_path):
    import subprocess
    import sys

    call = [
        sys.executable, "-c",
        "import sys; from pathlib import Path; from src.utils.updater.state import acquire_update_lock; "
        "sys.exit(0 if acquire_update_lock(Path(sys.argv[1])) else 3)",
        str(tmp_path),
    ]
    assert state.acquire_update_lock(tmp_path)
    try:
        assert subprocess.run(call, timeout=120, check=False).returncode == 3
    finally:
        state.release_update_lock(tmp_path)
    assert subprocess.run(call, timeout=120, check=False).returncode == 0


def test_late_cancellation_discards_staged_archive(tmp_path, monkeypatch):
    import threading
    import zipfile

    import pytest

    from src.utils.downloader import DownloadCancelled
    from src.utils.update_checker import DOWNLOAD_BASE_URL, UpdateCheckResult
    from src.utils.updater import staging

    name = "RenLocalizer-Windows-x64.zip"
    tag = "v9.9.9"
    target = UpdateTarget("windows_zip", name, tmp_path, tmp_path / "RenLocalizer.exe", True)
    result = UpdateCheckResult("2.9.2", tag, True, "", asset_name=name,
                               asset_url=f"{DOWNLOAD_BASE_URL}/{tag}/{name}", asset_size=100, sha256="a" * 64)
    cancel = threading.Event()

    def download(_url, path, **kwargs):
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("RenLocalizer/RenLocalizer.exe", b"fixture")
            archive.writestr("RenLocalizer/_internal/runtime.dll", b"fixture")

    def on_status(value):
        if value == "extracting":
            cancel.set()

    monkeypatch.setattr(staging, "download_verified", download)
    monkeypatch.setattr(staging, "check_free_disk_space", lambda *_: None)
    with pytest.raises(DownloadCancelled):
        staging.prepare_staged_update(result, target, status_cb=on_status, cancel_event=cancel)
    assert not staging.staging_root_for(target).exists()


def test_unconfirmed_process_exit_triggers_rollback(tmp_path, monkeypatch):
    from types import SimpleNamespace

    install = tmp_path / "install"
    payload = install / state.STAGING_DIR_NAME / "payload"
    payload.mkdir(parents=True)
    exe = install / "RenLocalizer.exe"
    exe.write_bytes(b"previous")
    (payload / exe.name).write_bytes(b"next")
    backup = install / state.BACKUP_DIR_NAME
    monkeypatch.setattr(apply, "_relaunch_app", lambda *args, **kwargs: SimpleNamespace(poll=lambda: 1))

    assert not apply.apply_staged_update(payload_dir=payload, install_path=install, executable_path=exe,
                                        backup_dir=backup, kind="windows_zip", target_version="9.9.9",
                                        relaunch_args=[], state_dir=install)
    assert exe.read_bytes() == b"previous"
    assert state.load_update_state(install).status == "rolled_back"
