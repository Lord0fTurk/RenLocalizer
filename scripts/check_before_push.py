"""Try the files about to be pushed the way GitHub will, before they are pushed.

    python scripts/check_before_push.py --base <clone of the GitHub repo> --overlay docs/github-kopyala

GitHub tests a clean copy with other Python, PyQt6 and Linux versions than the
developer's. This builds that clean copy (the clone's last commit plus the files
in the overlay folder), then runs ruff, the whole test suite and the start-up
test on the oldest and newest versions of .github/workflows/tests.yml, on Windows
and in WSL. It never writes to the base repository. Not covered: macOS, the
versions in between, Arch Linux, the virtual screen and the packages themselves.

Everything it installs stays in ~/.cache/renlocalizer-check, on both systems.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

CACHE = Path.home() / ".cache" / "renlocalizer-check"
DURATIONS = CACHE / "durations.json"
OLD_QT = ("PyQt6==6.8.1", "PyQt6-Qt6>=6.8.0,<6.9.0", "PyQt6-sip>=13.8,<14")
# name, on Linux, Python, packages forced on top of requirements.txt, processes.
# Linux runs the suite in one process, as GitHub does: some faults need every test in the same one.
SETUPS = (
    ("linux-3.11-qt6.8", True, "3.11", OLD_QT, 1),
    ("linux-3.14", True, "3.14", (), 1),
    ("windows-3.11", False, "3.11", (), 4),
    ("windows-3.14", False, "3.14", (), 4),
)
TEST_ENV = {
    "CI": "true", "GITHUB_ACTIONS": "true", "RENLOCALIZER_NO_KEYRING": "1", "QT_QPA_PLATFORM": "offscreen",
    "QT_QUICK_BACKEND": "software", "QSG_RHI_BACKEND": "software",
}
STACK_KB = 16384  # GitHub's Linux machines; Python 3.14 takes its nesting limit from it, and WSL has half


@dataclass
class Report:
    ok: bool
    passed: int = 0
    failed: List[str] = field(default_factory=list)
    seconds: Dict[str, float] = field(default_factory=dict)  # per test file


def run(*command: str, **options) -> str:
    done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", **options)
    if done.returncode:
        raise SystemExit(f"{' '.join(command[:6])} failed:\n{(done.stdout + done.stderr)[-3000:]}")
    return done.stdout


# --- the files ----------------------------------------------------------------------------------------------------

def snapshot(work: Path, base: Path, revision: str, overlay: Optional[Path], removed: Sequence[str]) -> Path:
    """A git bundle with one commit: *revision* of *base*, the overlay's files on top, *removed* taken out."""
    repo = work / "repo"
    run("git", "clone", "-q", "--no-checkout", str(base), str(repo))

    def git(*args: str) -> str:
        return run("git", "-c", "core.autocrlf=true", "-c", "core.safecrlf=false", "-c", "user.name=check",
                   "-c", "user.email=check@example.invalid", *args, cwd=repo).strip()

    git("checkout", "-q", "--detach", revision)
    copied = [p.relative_to(overlay).as_posix() for p in sorted(overlay.rglob("*")) if p.is_file()] if overlay else []
    for name in copied:
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(overlay / name, repo / name)
    for name in removed:
        (repo / name).unlink()
    git("add", "--all")
    left_out = sorted(set(copied) - set(git("-c", "core.quotepath=false", "ls-files").splitlines()))
    if left_out:
        raise SystemExit("git ignores these files, so they would never reach GitHub: " + ", ".join(left_out))
    commit = git("commit-tree", "-m", "to check", git("write-tree"))
    git("branch", "-f", "checked", commit)
    git("symbolic-ref", "HEAD", "refs/heads/checked")
    bundle = work / "checked.bundle"
    git("bundle", "create", str(bundle), "HEAD", "checked")
    return bundle


def split(files: Sequence[str], seconds: Dict[str, float], count: int) -> List[List[str]]:
    """*files* in at most *count* parts that take about as long, by the times of earlier runs."""
    parts: List[List[str]] = [[] for _ in range(min(count, len(files)))]
    load = [0.0] * len(parts)
    for name in sorted(files, key=lambda f: (-seconds.get(f, 1.0), f)):
        lightest = load.index(min(load))
        parts[lightest].append(name)
        load[lightest] += seconds.get(name, 1.0)
    return [sorted(part) for part in parts]


def read_report(path: Path, exit_code: int) -> Report:
    """What pytest wrote. Without a report, or with a bad exit code, the run failed whatever the tests said."""
    try:
        cases = list(ET.parse(path).iter("testcase"))
    except (OSError, ET.ParseError):
        return Report(False, failed=[f"no report: the test process stopped early (exit code {exit_code})"])
    report = Report(exit_code == 0)
    for case in cases:
        name = f"{case.get('classname')}::{case.get('name')}"
        file = re.sub(r"(test_\w+).*", r"\1", case.get("classname", "")).replace(".", "/") + ".py"
        report.seconds[file] = report.seconds.get(file, 0.0) + float(case.get("time") or 0)
        kinds = {child.tag for child in case}
        if kinds & {"failure", "error"}:
            report.failed.append(name)
        elif "skipped" not in kinds:
            report.passed += 1
    report.ok = report.ok and not report.failed and report.passed > 0
    if not report.ok and not report.failed:
        report.failed.append(f"the test process ended badly (exit code {exit_code})")
    return report


# --- the two systems ----------------------------------------------------------------------------------------------

def in_wsl(path: Path) -> str:
    drive, rest = os.path.splitdrive(str(path.resolve()))
    return f"/mnt/{drive[0].lower()}{rest}".replace("\\", "/")


def bash(script: str, log: Path) -> int:
    """Run *script* in WSL. Its text goes through stdin, so nothing on the way changes quotes or paths."""
    with open(log, "wb") as out:
        return subprocess.run(["wsl.exe", "-e", "bash", "-s"], input=script.encode(), stdout=out,
                              stderr=subprocess.STDOUT).returncode


def tail(log: Path, lines: int = 25) -> str:
    return "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:])


def linux_uv(work: Path) -> None:
    """Put uv into WSL once; it brings the Python versions. The file comes from PyPI, through pip."""
    log = work / "uv.log"
    if bash('test -x "$HOME/.cache/renlocalizer-check/uv"', log) == 0:
        return
    run(sys.executable, "-m", "pip", "download", "-q", "--no-deps", "--only-binary=:all:", "--platform",
        "manylinux2014_x86_64", "-d", str(work / "uv"), "uv")
    wheel = next((work / "uv").glob("*.whl"))
    with zipfile.ZipFile(wheel) as archive:
        name = next(n for n in archive.namelist() if n.endswith("/uv"))
        (work / "uv" / "uv").write_bytes(archive.read(name))
    if bash(f'd="$HOME/.cache/renlocalizer-check"; mkdir -p "$d" && install -m 755 "{in_wsl(work)}/uv/uv" "$d/uv"', log):
        raise SystemExit("uv could not be put into WSL:\n" + tail(log))


def check_linux(name: str, python: str, forced: Sequence[str], work: Path) -> List[Report]:
    out = in_wsl(work)
    exports = "\n".join(f"export {key}={value}" for key, value in TEST_ENV.items())
    extra = " ".join(f"'{item}'" for item in forced)
    script = f"""
set -e
root="$HOME/.cache/renlocalizer-check"; uv="$root/uv"
export UV_CACHE_DIR="$root/uv-cache" UV_PYTHON_INSTALL_DIR="$root/python" UV_NO_CONFIG=1
run="$(mktemp -d /var/tmp/rl-check-XXXXXX)"; trap 'rm -rf "$run"' EXIT
git clone -q "{out}/checked.bundle" "$run/repo"; cd "$run/repo"
[ -x "$root/{name}/bin/python" ] || "$uv" venv -q --managed-python --seed --python {python} "$root/{name}"
python="$root/{name}/bin/python"
"$uv" pip install -q --python "$python" --upgrade -r requirements.txt -r requirements-dev.txt {extra}
"$python" -c 'import sys, PyQt6.QtCore as q; print("Python", sys.version.split()[0], "PyQt6", q.PYQT_VERSION_STR)'
{exports}
export HOME="$run/home" LANG=C.UTF-8 PATH="$root/{name}/bin:$PATH"; mkdir -p "$HOME"
ulimit -s {STACK_KB}
set +e
"$python" -m pytest tests/ -q --rootdir . --basetemp "$run/tmp" --junitxml "$run/report.xml"; code=$?
cp "$run/report.xml" "{out}/{name}.xml"
RENLOCALIZER_QT_SMOKE_TEST=1 "$python" run.py > "$run/start.log" 2>&1 || {{ tail -20 "$run/start.log"; exit 99; }}
exit $code
"""
    log = work / f"{name}.log"
    return [finish(name, read_report(work / f"{name}.xml", code := bash(script, log)), code, log)]


def check_windows(name: str, python: str, forced: Sequence[str], count: int, work: Path) -> List[Report]:
    uv = shutil.which("uv")
    if not uv:
        raise SystemExit("uv is needed on Windows: python -m pip install uv")
    clean = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "PYTEST", "QT_", "RENLOCALIZER"))}
    tools = {**clean, "UV_CACHE_DIR": str(CACHE / "uv-cache"), "UV_PYTHON_INSTALL_DIR": str(CACHE / "python"),
             "UV_NO_CONFIG": "1"}
    exe = CACHE / name / "Scripts" / "python.exe"
    if not exe.exists():
        run(uv, "venv", "-q", "--managed-python", "--seed", "--python", python, str(CACHE / name), env=tools)
    first = work / f"{name}-0"
    run("git", "clone", "-q", "-c", "core.autocrlf=true", str(work / "checked.bundle"), str(first))
    run(uv, "pip", "install", "-q", "--python", str(exe), "--upgrade", "-r", "requirements.txt",
        "-r", "requirements-dev.txt", *forced, env=tools, cwd=first)
    files = [p.relative_to(first).as_posix() for p in (first / "tests").rglob("test_*.py")]
    known = json.loads(DURATIONS.read_text(encoding="utf-8")) if DURATIONS.exists() else {}

    def one(index: int, part: List[str]) -> Report:
        repo = work / f"{name}-{index}"
        if index:  # its own copy: some tests write next to the program
            run("git", "clone", "-q", "-c", "core.autocrlf=true", str(work / "checked.bundle"), str(repo))
        home = work / f"{name}-{index}-home"
        home.mkdir()
        env = {**clean, **TEST_ENV, "USERPROFILE": str(home), "APPDATA": str(home / "Roaming"),
               "LOCALAPPDATA": str(home / "Local"), "PATH": f"{exe.parent}{os.pathsep}{clean.get('PATH', '')}"}
        for folder in ("Roaming", "Local"):
            (home / folder).mkdir()
        log, xml = work / f"{name}-{index}.log", work / f"{name}-{index}.xml"
        with open(log, "wb") as out:
            code = subprocess.run([str(exe), "-m", "pytest", *part, "-q", "--rootdir", ".", "--basetemp",
                                   str(work / f"{name}-{index}-tmp"), "--junitxml", str(xml)],
                                  cwd=repo, env=env, stdout=out, stderr=subprocess.STDOUT).returncode
            if index == 0 and code == 0:
                code = 99 * bool(subprocess.run([str(exe), "run.py"], cwd=repo, stdout=out, stderr=subprocess.STDOUT,
                                                env={**env, "RENLOCALIZER_QT_SMOKE_TEST": "1"}).returncode)
        return finish(f"{name} part {index + 1}", read_report(xml, code), code, log)

    parts = split(files, known, count)
    with ThreadPoolExecutor(len(parts)) as pool:
        return list(pool.map(one, range(len(parts)), parts))


def finish(name: str, report: Report, code: int, log: Path) -> Report:
    if code == 99:
        report.ok, report.failed = False, [*report.failed, "the program did not start (run.py)"]
    print(f"{'ok    ' if report.ok else 'FAILED'} {name}: {report.passed} passed", flush=True)
    for failed in report.failed[:30]:
        print(f"         {failed}", flush=True)
    if not report.ok:
        kept = CACHE / "logs"
        kept.mkdir(parents=True, exist_ok=True)
        print(f"         log: {shutil.copy2(log, kept / log.name)}", flush=True)
        if report.passed == 0:
            print(tail(log), flush=True)
    return report


# --- the command --------------------------------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Test the files about to be pushed the way GitHub will.")
    parser.add_argument("--base", type=Path, default=Path(__file__).resolve().parents[1], help="repository whose commit is on GitHub")
    parser.add_argument("--rev", default="HEAD", help="its commit (default: the last one)")
    parser.add_argument("--overlay", type=Path, help="folder with the changed files")
    parser.add_argument("--remove", nargs="*", default=[], help="files the push deletes")
    parser.add_argument("--only", choices=[setup[0] for setup in SETUPS], action="append", help="run only this one")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("this runs on Windows, with WSL")
    if args.overlay and not args.overlay.is_dir():
        parser.error(f"no such folder: {args.overlay}")

    started = time.monotonic()
    CACHE.mkdir(parents=True, exist_ok=True)
    chosen = [setup for setup in SETUPS if not args.only or setup[0] in args.only]
    with tempfile.TemporaryDirectory(prefix="rl-check-", ignore_cleanup_errors=True) as folder:
        work = Path(folder).resolve()
        snapshot(work, args.base.resolve(), args.rev, args.overlay, args.remove)
        ruff = subprocess.run([shutil.which("uv") or "uv", "tool", "run", "ruff@0.16", "check", "src", "tests", "scripts",
                               "run.py", "run_cli.py"], cwd=work / "repo", capture_output=True, text=True, encoding="utf-8")
        print("ok     ruff" if ruff.returncode == 0 else f"FAILED ruff\n{ruff.stdout}{ruff.stderr}", flush=True)
        if any(setup[1] for setup in chosen):
            linux_uv(work)

        def one(setup) -> List[Report]:
            name, linux, python, forced, count = setup
            return check_linux(name, python, forced, work) if linux else check_windows(name, python, forced, count, work)

        with ThreadPoolExecutor(len(chosen)) as pool:
            reports = [report for group in pool.map(one, chosen) for report in group]
    slowest: Dict[str, float] = {}
    for report in reports:
        for file, seconds in report.seconds.items():
            slowest[file] = max(slowest.get(file, 0.0), round(seconds, 2))
    if slowest and not args.only:
        DURATIONS.write_text(json.dumps(slowest, indent=0, sort_keys=True), encoding="utf-8")
    good = ruff.returncode == 0 and all(report.ok for report in reports)
    print(f"\n{'READY TO PUSH' if good else 'DO NOT PUSH'} ({time.monotonic() - started:.0f} s)")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
