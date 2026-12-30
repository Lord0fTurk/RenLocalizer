"""scripts/check_before_push.py tests exactly the files that are about to be sent."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_before_push", ROOT / "scripts" / "check_before_push.py")
check = importlib.util.module_from_spec(spec)
sys.modules["check_before_push"] = check  # dataclasses look their module up
spec.loader.exec_module(check)


def git(folder, *args):
    who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false"]
    return subprocess.run(["git", *who, *args], cwd=folder, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def base(tmp_path):
    repo = tmp_path / "base"
    repo.mkdir()
    git(repo, "init", "-q")
    for name, text in {"kept.txt": "kept\n", "changed.txt": "old\n", "gone.txt": "x\n", ".gitignore": "docs/\n"}.items():
        (repo / name).write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "first")
    (repo / "kept.txt").write_text("not committed\n", encoding="utf-8")
    return repo


def test_the_checked_files_are_the_pushed_ones_plus_the_copy_folder(tmp_path, base):
    copies = tmp_path / "copies"
    (copies / "new").mkdir(parents=True)
    (copies / "changed.txt").write_bytes(b"new\r\n")
    (copies / "new" / "file.txt").write_bytes(b"added\r\n")
    bundle = check.snapshot(tmp_path / "work", base, "HEAD", copies, ["gone.txt"])
    git(tmp_path, "clone", "-q", str(bundle), "out")
    out = tmp_path / "out"
    files = {p.relative_to(out).as_posix(): p.read_bytes() for p in out.rglob("*") if p.is_file() and ".git" not in p.parts}
    assert files == {"kept.txt": b"kept\n", "changed.txt": b"new\n", "new/file.txt": b"added\n", ".gitignore": b"docs/\n"}


def test_a_copied_file_git_ignores_is_refused(tmp_path, base):
    copies = tmp_path / "copies"
    (copies / "docs").mkdir(parents=True)
    (copies / "docs" / "note.md").write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit, match="docs/note.md"):
        check.snapshot(tmp_path / "work", base, "HEAD", copies, [])


def test_every_test_file_runs_in_exactly_one_part():
    files = [f"tests/test_{n}.py" for n in range(11)]
    parts = check.split(files, {files[0]: 50.0, files[1]: 3.0}, 4)
    assert sorted(sum(parts, [])) == sorted(files) and all(parts)
    assert parts[[files[0] in part for part in parts].index(True)] == [files[0]]


def test_a_run_without_a_report_counts_as_failed(tmp_path):
    assert not check.read_report(tmp_path / "missing.xml", 0).ok
    report = tmp_path / "r.xml"
    report.write_text('<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0">'
                      '<testcase classname="tests.test_a" name="t" time="1.5"/></testsuite></testsuites>', encoding="utf-8")
    assert check.read_report(report, 0).ok and not check.read_report(report, 134).ok
