"""Exercise the Linux update handoff with real processes in a disposable installation."""

import os
from pathlib import Path
import sys
import tarfile
import tempfile
import time
import unittest
from unittest.mock import patch

from src.utils.updater import state, staging
from src.utils.updater.apply import launch_apply_helper
from src.utils.updater.target import ASSET_LINUX_TARGZ, UpdateTarget


_LAUNCHER = """
import os
from pathlib import Path
import sys
import time

sys.executable = str(Path(sys.argv[0]).resolve())
sys.frozen = True
sys._MEIPASS = str(Path(sys.executable).parent / "_internal")

from src.utils.updater import state
from src.utils.updater.apply import run_apply_helper_cli

if "--apply-update" in sys.argv:
    raise SystemExit(run_apply_helper_cli(sys.argv[1:]))

install = Path(sys.executable).parent
with state.linux_runtime_lock(install):
    version = (install / "_internal" / "version").read_text()
    if version == "broken":
        raise SystemExit(7)
    token = os.environ.get(state.HEALTH_TOKEN_ENV, "")
    answer = state.mark_update_healthy(install, install, running_version=version, transaction_id=token)
    if answer:
        (install / "event").write_text(answer["event"])
    (install / "launched").write_text(version)
    if token:
        time.sleep(1)
"""


@unittest.skipUnless(sys.platform == "linux" and hasattr(tarfile, "data_filter"), "Linux runtime required")
class LinuxPortableUpdaterTests(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory(prefix="renlocalizer-update-")
        self.addCleanup(workspace.cleanup)
        self.workspace = Path(workspace.name)
        self.install = self.workspace / "installed"
        self._write_package(self.install, "2.9.2")
        (self.install / "config.json").write_text("user settings", encoding="utf-8")
        self.target = UpdateTarget(
            "linux_targz", ASSET_LINUX_TARGZ, self.install, self.install / "RenLocalizer", True
        )

    def _write_package(self, path: Path, version: str) -> None:
        internal = path / "_internal"
        internal.mkdir(parents=True)
        launcher = path / "RenLocalizer"
        launcher.write_text(f"#!{sys.executable}\n{_LAUNCHER}", encoding="utf-8")
        launcher.chmod(0o755)
        shell = path / "RenLocalizer.sh"
        shell.write_text("#!/bin/sh\n", encoding="utf-8")
        shell.chmod(0o755)
        (internal / "version").write_text(version, encoding="utf-8")
        (internal / "version-link").symlink_to("version")

    def _stage(self, version: str) -> Path:
        package = self.workspace / "RenLocalizer"
        self._write_package(package, version)
        archive_path = self.workspace / ASSET_LINUX_TARGZ
        with tarfile.open(archive_path, "w:gz") as archive:
            archive.add(package, arcname=package.name)
        payload = self.install / state.STAGING_DIR_NAME / "payload"
        payload.parent.mkdir()
        staging.unpack_portable_tar(archive_path, payload)
        return payload

    def _wait_for(self, status: str, launched: str) -> None:
        previous = state.load_update_state(self.install)
        signal = self.install / "launched"
        event = self.install / "event"
        results = {"health_ok", "rolled_back", "failed"}
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            current = state.load_update_state(self.install)
            # The restarted app reports a failed or rolled-back update once and then
            # clears the state file, so a poll can miss the state entirely; the
            # launcher also records what it was told.
            seen = current.status if current and current.status in results else None
            if seen is None and event.is_file() and event.read_text(encoding="utf-8") in results:
                seen = event.read_text(encoding="utf-8")
            if seen:
                self.assertEqual(seen, status, current.error if current else "")
                if signal.is_file() and signal.read_text(encoding="utf-8") == launched:
                    if state.acquire_update_lock(self.install):
                        state.release_update_lock(self.install)
                        return
            previous = current
            time.sleep(0.05)
        self.fail(f"Update did not settle: {previous}")

    def _apply(self, version: str) -> None:
        payload = self._stage(version)
        repo_path = str(Path(__file__).resolve().parents[1])
        python_path = os.environ.get("PYTHONPATH")
        extra_env = {
            "PYTHONPATH": os.pathsep.join((repo_path, python_path)) if python_path else repo_path,
            "PYTHONDONTWRITEBYTECODE": "1",
            "XDG_DATA_HOME": str(self.workspace / "xdg"),
        }
        with patch.dict(os.environ, extra_env), state.linux_runtime_lock(self.install):
            helper = launch_apply_helper(payload, self.target, target_version="2.9.3", previous_version="2.9.2", relaunch_args=[])
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                current = state.load_update_state(self.install)
                if current and current.status == "applying":
                    break
                time.sleep(0.05)
            else:
                self.fail("The helper did not start")
            self.assertEqual((self.install / "_internal" / "version").read_text(encoding="utf-8"), "2.9.2")
        self.assertEqual(helper.wait(timeout=120), 0 if version == "2.9.3" else 1)

    def test_install_preserves_links_executable_modes_and_user_data(self) -> None:
        self._apply("2.9.3")
        self._wait_for("health_ok", "2.9.3")
        version_link = self.install / "_internal" / "version-link"
        self.assertTrue(version_link.is_symlink())
        self.assertEqual(version_link.read_text(encoding="utf-8"), "2.9.3")
        self.assertTrue(os.access(self.install / "RenLocalizer.sh", os.X_OK))
        self.assertEqual((self.install / "config.json").read_text(encoding="utf-8"), "user settings")

    def test_failed_start_restores_previous_package(self) -> None:
        self._apply("broken")
        self._wait_for("rolled_back", "2.9.2")
        version_link = self.install / "_internal" / "version-link"
        self.assertTrue(version_link.is_symlink())
        self.assertEqual(version_link.read_text(encoding="utf-8"), "2.9.2")
        self.assertEqual((self.install / "config.json").read_text(encoding="utf-8"), "user settings")
