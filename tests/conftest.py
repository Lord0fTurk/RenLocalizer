# -*- coding: utf-8 -*-
"""
Pytest global configuration and fixtures.
Ensures deterministic, headless Qt environment execution across CI and local runners.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

# Ensure project root is always in sys.path
_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


# Nor the developer's settings, cache, glossary and run history: the data folder is
# looked up in these, by this process and by the ones it starts.
_DATA_HOME = tempfile.mkdtemp(prefix="renlocalizer-tests-")
os.environ["APPDATA"] = _DATA_HOME
os.environ["XDG_DATA_HOME"] = _DATA_HOME
if sys.platform == "darwin":
    os.environ["HOME"] = _DATA_HOME


@pytest.fixture(autouse=True)
def _no_settings_left_behind():
    """A test that saves settings must not change what the next one starts with."""
    yield
    for left in Path(_DATA_HOME).rglob("config.json"):
        left.unlink()


def pytest_unconfigure(config):
    from src.backend.closing import wait_for_threads
    wait_for_threads(5)
    shutil.rmtree(_DATA_HOME, ignore_errors=True)


# Tests must never read or write the developer's real credential store
# (Windows Credential Manager / Secret Service); see src/utils/secret_store.py.
os.environ["RENLOCALIZER_NO_KEYRING"] = "1"

# Nor ask GitHub for updates: every window a test opened did, in a thread that outlived the test.
os.environ["RENLOCALIZER_SKIP_STARTUP_UPDATE_CHECK"] = "1"

# The default target language follows the operating system. Pin it so the suite
# means the same on every machine; tests of the detection itself override it.
os.environ["RENLOCALIZER_TARGET_LANG"] = "tr"

# Nor what the older separate apps keep on the developer's computer.
os.environ["RENLOCALIZER_OLD_APPS_DIR"] = os.path.join(_PROJECT_ROOT, "tests", "no-such-folder")

# Force Qt offscreen platform plugin in headless environments if not already specified
if "QT_QPA_PLATFORM" not in os.environ and sys.platform != "win32":
    os.environ["QT_QPA_PLATFORM"] = "offscreen"

if sys.platform != "win32":
    os.environ.setdefault("QT_QUICK_BACKEND", "software")
    os.environ.setdefault("QSG_RHI_BACKEND", "software")
    os.environ.setdefault("QML_DISABLE_DISK_CACHE", "1")



# One application for the whole run. A test that made its own deleted it on return, with the
# backend it owned, while a thread of that backend could still be sending to it: a crash.
_QT_APPLICATION = None


def pytest_configure(config):
    global _QT_APPLICATION
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    _QT_APPLICATION = QApplication.instance() or QApplication(sys.argv[:1])


# The same for a check in its own process: it ends without deleting anything.
_RUN_CHECK = """
import os, runpy, sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication

class Kept(QApplication):
    apps = []
    def __init__(self, *args):
        super().__init__(*args)
        self.apps.append(self)

import PyQt6.QtWidgets
PyQt6.QtWidgets.QApplication = Kept
runpy.run_path(sys.argv[1])[sys.argv[2]](Path(sys.argv[3]))
sys.stdout.flush()
sys.stderr.flush()
os._exit(0)
"""


@pytest.fixture
def run_qml_check(request, tmp_path):
    """Run a QML event loop without inheriting Qt objects from other tests."""
    def run(check_name):
        result = subprocess.run(
            [
                sys.executable, "-c", _RUN_CHECK,
                str(request.path), check_name, str(tmp_path),
            ],
            cwd=_PROJECT_ROOT,
            env={
                **os.environ,
                "APPDATA": str(tmp_path),
                "XDG_DATA_HOME": str(tmp_path),
                "PYTHONFAULTHANDLER": "1",
            },
            capture_output=True, encoding="utf-8", errors="replace", timeout=240,  # build machines are slow
        )
        assert result.returncode == 0, (
            f"QML check {check_name} exited with {result.returncode}. "
            f"{result.stdout}{result.stderr}"
        )

    return run
