"""Rollback preserves installed package names after a failed lock probe."""
from pathlib import Path
import logging

import pytest

from src.utils.updater import apply as apply_mod


def block_restoring_probes(monkeypatch: pytest.MonkeyPatch) -> None:
    real_replace = apply_mod.os.replace

    def blocked(src: str, dst: str) -> None:
        if Path(src).name.startswith(".lockprobe_"):
            raise PermissionError("destination still locked")
        real_replace(src, dst)

    monkeypatch.setattr(apply_mod.os, "replace", blocked)
    monkeypatch.setattr(apply_mod, "_RENAME_RETRY_S", 0.0)


def test_rollback_restores_stranded_probe_to_original_name(tmp_path: Path) -> None:
    # Given a timeout left the installed executable in the probe backup.
    install = tmp_path / "app"
    backup = install / "_update_backup"
    backup.mkdir(parents=True)
    (backup / ".lockprobe_RenLocalizer.exe").write_bytes(b"previous executable")

    # When rollback runs after the transient lock has cleared.
    restored = apply_mod.restore_from_backup(install, backup)

    # Then the executable is runnable at its original name.
    assert restored
    assert (install / "RenLocalizer.exe").read_bytes() == b"previous executable"
    assert not (install / ".lockprobe_RenLocalizer.exe").exists()


def test_failed_probe_recovery_keeps_backup_for_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given a probe entry whose original destination remains locked.
    install = tmp_path / "app"
    backup = install / "_update_backup"
    backup.mkdir(parents=True)
    stranded = backup / ".lockprobe_RenLocalizer.exe"
    stranded.write_bytes(b"previous executable")

    block_restoring_probes(monkeypatch)

    # When rollback cannot restore it.
    restored = apply_mod.restore_from_backup(install, backup)

    # Then failure is reported and the only recoverable copy survives.
    assert not restored
    assert stranded.read_bytes() == b"previous executable"


def test_probe_timeout_can_be_recovered_by_rollback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given the first probe move works but moving it back is blocked.
    install = tmp_path / "app"
    install.mkdir()
    exe = install / "RenLocalizer.exe"
    exe.write_bytes(b"previous executable")
    backup = install / "_update_backup"
    real_replace = apply_mod.os.replace
    ticks = iter(range(100))

    def blocked_restore(src: str, dst: str) -> None:
        if Path(src).name.startswith(".lockprobe_"):
            raise PermissionError("restore temporarily locked")
        real_replace(src, dst)

    monkeypatch.setattr(apply_mod.os, "replace", blocked_restore)
    monkeypatch.setattr(apply_mod.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(apply_mod.time, "sleep", lambda delay: None)
    monkeypatch.setattr(apply_mod, "_LOCK_WAIT_TIMEOUT_S", 4)

    # When probing reaches its deadline and rollback runs.
    with pytest.raises(TimeoutError):
        apply_mod._wait_until_unlocked(exe, backup, logging.getLogger(__name__))
    monkeypatch.setattr(apply_mod.os, "replace", real_replace)
    assert apply_mod.restore_from_backup(install, backup)

    # Then the installed executable has its original name and contents.
    assert exe.read_bytes() == b"previous executable"


def test_failed_rollback_does_not_relaunch_incomplete_install(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.utils.updater import state as state_mod

    # Given the existing package cannot be restored after a failed probe.
    install = tmp_path / "app"
    backup = install / "_update_backup"
    backup.mkdir(parents=True)
    payload = install / "_update_staging" / "payload"
    payload.mkdir(parents=True)
    stranded = backup / ".lockprobe_RenLocalizer.exe"
    stranded.write_bytes(b"previous executable")
    relaunched: list[str] = []

    def fail_probe(*args: Path) -> None:
        raise TimeoutError("lock probe timed out")

    def record_relaunch(*args: Path) -> None:
        relaunched.append("launched")

    monkeypatch.setattr(apply_mod, "_wait_until_unlocked", fail_probe)
    block_restoring_probes(monkeypatch)
    monkeypatch.setattr(apply_mod, "_relaunch_app", record_relaunch)
    monkeypatch.setattr(state_mod, "_DATA_DIR_OVERRIDE", tmp_path / "data")

    # When applying the update fails and rollback fails too.
    result = apply_mod.apply_staged_update(
        payload_dir=payload, install_path=install,
        executable_path=install / "RenLocalizer.exe", backup_dir=backup,
        kind="windows_zip", target_version="2.9.2", relaunch_args=[],
    )

    # Then the recovery file survives without launching the broken install.
    assert not result
    assert not relaunched
    assert stranded.read_bytes() == b"previous executable"
