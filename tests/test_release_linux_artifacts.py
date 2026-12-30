import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_workflows_name_only_build_files_that_exist():
    """The packaging files live in build/; a wrong path would stop the release."""
    text = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / ".github" / "workflows").glob("*.yml"))
    used = set(re.findall(r"(?:-c|-r|PyInstaller|cp|convert|sips .*?\d) +([\w./-]+\.(?:txt|spec|sh|png|desktop))", text))
    made_by_the_workflow = {"renlocalizer.png"}
    assert {"build/constraints-release.txt", "build/RenLocalizer.spec", "src/gui/icons/icon.png"} <= used
    assert not [path for path in used - made_by_the_workflow if not (ROOT / path).is_file()]


@pytest.mark.skipif(sys.platform == "win32", reason="shell launchers are for Linux and macOS")
@pytest.mark.parametrize("launcher, entry", [("RenLocalizer.sh", "run.py"), ("RenLocalizerCLI.sh", "run_cli.py")])
def test_launchers_start_the_source_from_the_build_folder(tmp_path, launcher, entry):
    (tmp_path / "build" / "linux").mkdir(parents=True)
    script = shutil.copy2(ROOT / "build" / "linux" / launcher, tmp_path / "build" / "linux" / launcher)
    (tmp_path / entry).write_text("import os, sys; print('started', os.path.dirname(os.path.abspath(__file__)), sys.argv[1:])")
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(tmp_path / "venv")], check=True)
    done = subprocess.run(["bash", str(script), "--x"], capture_output=True, text=True)
    assert f"started {tmp_path} ['--x']" in done.stdout, done.stderr


def test_linux_targz_artifact_uploaded_and_released():
    workflow = yaml.safe_load(Path(".github/workflows/release.yml").read_text(encoding="utf-8"))
    build_linux_steps = workflow["jobs"]["build-linux"]["steps"]

    install_launcher_steps = [s for s in build_linux_steps if s.get("name") == "Install portable launcher script (Linux tar.gz)"]
    assert len(install_launcher_steps) == 1
    assert "cp build/linux/RenLocalizer.sh dist/RenLocalizer/RenLocalizer.sh" in install_launcher_steps[0]["run"]
    assert "chmod +x dist/RenLocalizer/RenLocalizer.sh" in install_launcher_steps[0]["run"]

    portable_smoke_steps = [s for s in build_linux_steps if s.get("name") == "Smoke test portable launcher (Linux tar.gz payload)"]
    assert len(portable_smoke_steps) == 1
    assert "./dist/RenLocalizer/RenLocalizer.sh" in portable_smoke_steps[0]["run"]

    upload_targz_steps = [s for s in build_linux_steps if s.get("name") == "Upload artifact (tar.gz)"]
    assert len(upload_targz_steps) == 1
    assert upload_targz_steps[0]["with"]["name"] == "linux-build-targz"
    assert upload_targz_steps[0]["with"]["path"] == "RenLocalizer-Linux-x64.tar.gz"

    release_steps = workflow["jobs"]["release"]["steps"]
    download_targz_steps = [s for s in release_steps if s.get("name") == "Download Linux tar.gz artifact"]
    assert len(download_targz_steps) == 1
    assert download_targz_steps[0]["with"]["name"] == "linux-build-targz"

    create_release = next(s for s in release_steps if s.get("name") == "Create Release")
    files = create_release["with"]["files"]
    assert "RenLocalizer-Linux-x64.AppImage" in files
    assert "RenLocalizer-Linux-x64.tar.gz" in files


def test_appimage_apprun_retries_glx_signal_crashes_with_software():
    """AppRun must catch SIGABRT-style exits and relaunch once in software mode.

    2.8.12 rewrote AppRun without this net; GLX abort then killed the AppImage
    before Python recovery could run. Keep parity with RenLocalizer.sh.
    """
    text = (ROOT / "build" / "linux" / "AppRun").read_text(encoding="utf-8")
    assert "RENLOCALIZER_GL_RETRY" in text
    assert "QT_QUICK_BACKEND=software" in text or 'QT_QUICK_BACKEND="software"' in text
    assert "EXIT_CODE" in text
    assert "-le 128" in text
    # First launch must capture the exit code (no exec). Retry then execs.
    assert 'EXIT_CODE=$?' in text
    assert text.index('EXIT_CODE=$?') < text.index("RENLOCALIZER_GL_RETRY=1")
    assert 'exec "$BINARY" "$@"' in text

    create_steps = yaml.safe_load(
        (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    )["jobs"]["build-linux"]["steps"]
    create_appimage = next(s for s in create_steps if s.get("name") == "Create AppImage")
    assert "cp build/linux/AppRun RenLocalizer.AppDir/AppRun" in create_appimage["run"]


def _workflow(name):
    return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))


def _upstream(jobs, name):
    needs = jobs[name].get("needs", [])
    seen = set([needs] if isinstance(needs, str) else needs)
    for parent in list(seen):
        seen |= _upstream(jobs, parent)
    return seen


def test_windows_and_linux_release_never_waits_for_a_macos_runner():
    jobs = _workflow("release.yml")["jobs"]
    for name in _upstream(jobs, "release"):
        job = jobs[name]
        assert "macos" not in str(job.get("runs-on", "")), name
        if "uses" in job:
            called = _workflow(Path(job["uses"]).name)
            assert "macos" not in str(called["jobs"]), name
    assert "macOS" not in str(jobs["release"])


def test_macos_package_is_tested_then_added_to_the_release():
    jobs = _workflow("release.yml")["jobs"]
    assert jobs["verify-macos"]["uses"] == "./.github/workflows/tests-macos.yml"
    assert {"verify", "verify-macos"} <= _upstream(jobs, "build-macos")
    assert {"release", "build-macos"} <= _upstream(jobs, "release-macos")
    assert "refs/tags/" in jobs["release-macos"]["if"]
    script = jobs["release-macos"]["steps"][-1]["run"]
    assert "sha256sum RenLocalizer-macOS-arm64.dmg >> SHA256SUMS.txt" in script
    assert "gh release upload" in script and "--clobber" in script


def test_macos_runs_only_for_a_release_or_by_hand():
    """GitHub is often out of Mac machines; an ordinary push must not turn red over that."""
    condition = _workflow("release.yml")["jobs"]["verify-macos"].get("if", "")
    assert "startsWith(github.ref, 'refs/tags/')" in condition and "github.event_name == 'workflow_dispatch'" in condition
    assert set(_workflow("tests-macos.yml")[True]) == {"workflow_dispatch", "workflow_call"}  # YAML reads "on" as True
