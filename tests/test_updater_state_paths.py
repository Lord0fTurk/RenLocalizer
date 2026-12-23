"""Untrusted update state must never select filesystem mutation targets."""

import pytest

from src.utils.updater import apply, state, target as target_module
from src.utils.updater.target import UpdateTarget


@pytest.fixture
def installation(tmp_path, monkeypatch):
    install = tmp_path / "app"
    install.mkdir()
    target = UpdateTarget("windows_zip", "", install, install / "RenLocalizer.exe", True)
    monkeypatch.setattr(target_module, "resolve_update_target", lambda: target)
    return install


@pytest.mark.parametrize("operation", ["healthy", "rollback"])
@pytest.mark.parametrize("forged_field", ["install_path", "backup_dir", "staging_dir"])
def test_forged_state_cannot_modify_external_directory(tmp_path, installation, operation, forged_field):
    external = tmp_path / "unrelated"
    external.mkdir()
    sentinel = external / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    fields = dict(install_path=str(installation), backup_dir=str(installation / "_update_backup"),
                  staging_dir=str(installation / "_update_staging"))
    fields[forged_field] = str(external)
    state.save_update_state(state.UpdateState(status="pending", kind="windows_zip", boot_attempts=3, **fields), tmp_path)

    if operation == "healthy":
        result = state.mark_update_healthy(installation, tmp_path)
    else:
        result = state.check_boot_health_on_startup(tmp_path)

    assert sentinel.read_text(encoding="utf-8") == "keep"
    assert result is None


def test_cleanup_rejects_artifact_symlink(tmp_path, installation):
    external = tmp_path / "unrelated"
    external.mkdir()
    sentinel = external / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    staging = installation / "_update_staging"
    try:
        staging.symlink_to(external, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"Directory symlinks unavailable: {exc}")

    state.cleanup_update_artifacts(installation)

    assert sentinel.read_text(encoding="utf-8") == "keep"
    assert staging.is_symlink()


@pytest.mark.parametrize("kind", ["windows_zip", "linux_targz", "macos_dmg", "linux_appimage"])
def test_valid_platform_artifact_locations_are_cleaned(tmp_path, monkeypatch, kind):
    install = tmp_path / ("RenLocalizer.app" if kind == "macos_dmg" else "RenLocalizer")
    install.mkdir()
    target = UpdateTarget(kind, "", install, install / "RenLocalizer", True)
    monkeypatch.setattr(target_module, "resolve_update_target", lambda: target)
    root = install.parent if kind in ("macos_dmg", "linux_appimage") else install
    staging = root / "_update_staging"
    backup = root / "_update_backup"
    staging.mkdir()
    backup.mkdir()
    saved = state.UpdateState(status="health_ok", kind=kind, install_path=str(install),
                              staging_dir=str(staging), backup_dir=str(backup))
    state.save_update_state(saved, tmp_path / "data")

    state.cleanup_update_artifacts(install, saved)
    assert not staging.exists() and not backup.exists()


def test_failed_rollback_keeps_backup_across_healthy_starts(tmp_path, installation):
    backup = installation / "_update_backup"
    backup.mkdir()
    original = backup / "RenLocalizer.exe"
    original.write_bytes(b"recoverable")
    saved = state.UpdateState(status="failed", kind="windows_zip", install_path=str(installation),
                              backup_dir=str(backup))
    state.save_update_state(saved, tmp_path / "data")

    state.mark_update_healthy(installation, tmp_path / "data")
    state.mark_update_healthy(installation, tmp_path / "data")

    assert original.read_bytes() == b"recoverable"


def _interrupted(installation, status, **extra):
    saved = state.UpdateState(
        status=status, kind="windows_zip", target_version="2.9.4", install_path=str(installation),
        backup_dir=str(installation / "_update_backup"), staging_dir=str(installation / "_update_staging"),
        transaction_id="a" * 32, **extra,
    )
    state.save_update_state(saved, installation)
    return saved


@pytest.mark.parametrize("status,swapped,running,settled", [
    ("applying", False, "2.9.3", "cancelled"),
    ("applying", True, "2.9.3", "failed"),
    ("awaiting_health", True, "2.9.4", "health_ok"),
    ("awaiting_health", True, "2.9.3", "failed"),
])
def test_update_whose_helper_died_no_longer_blocks_startup(installation, status, swapped, running, settled):
    saved = _interrupted(installation, status)
    backup = installation / "_update_backup"
    backup.mkdir()
    if swapped:
        (backup / "RenLocalizer.exe").write_bytes(b"old")

    assert state.recover_interrupted_update(saved, installation, running)

    assert state.load_update_state(installation).status == settled
    assert (backup / "RenLocalizer.exe").exists() is swapped


def test_update_with_a_running_helper_is_left_alone(installation):
    saved = _interrupted(installation, "applying")
    assert state.acquire_update_lock(installation)  # what the helper holds
    try:
        assert not state.recover_interrupted_update(saved, installation, "2.9.3")
    finally:
        state.release_update_lock(installation)
    assert state.load_update_state(installation).status == "applying"


@pytest.mark.parametrize("status", ["failed", "rolled_back"])
def test_update_failure_is_reported_once(installation, status):
    _interrupted(installation, status)
    backup = installation / "_update_backup"
    backup.mkdir()
    (backup / "RenLocalizer.exe").write_bytes(b"old")

    assert state.mark_update_healthy(installation, installation)["event"] == status
    assert state.mark_update_healthy(installation, installation) is None
    with pytest.raises(OSError):  # the leftover files still protect themselves
        apply.require_update_slot(target_module.resolve_update_target())


def test_file_left_by_the_lock_check_is_put_back(installation):
    saved = _interrupted(installation, "applying")
    backup = installation / "_update_backup"
    backup.mkdir()
    (backup / ".lockprobe_glossary.json").write_bytes(b"mine")

    assert state.recover_interrupted_update(saved, installation, "2.9.3")

    assert (installation / "glossary.json").read_bytes() == b"mine"
    assert not any(backup.iterdir())
    assert state.load_update_state(installation).status == "cancelled"


def test_finished_rollback_frees_the_disk_and_allows_the_next_update(installation):
    _interrupted(installation, "rolled_back")
    for name in ("_update_backup", "_update_staging/payload/_internal"):
        (installation / name).mkdir(parents=True)
    (installation / "_update_staging/payload/_internal/m.dll").write_bytes(b"rejected")

    assert state.mark_update_healthy(installation, installation)["event"] == "rolled_back"

    assert not (installation / "_update_staging").exists()
    assert not (installation / "_update_backup").exists()
    apply.require_update_slot(target_module.resolve_update_target())
